"""Gradio controls for the local document library."""

from collections import Counter
from html import escape
from pathlib import Path

from simcse_lab.model.encoders import MAX_LENGTH
from simcse_lab.retrieval.library import LibraryError, read_document


def render_matches(item, index, ranked, pdf_url):
    cards = []
    for rank, (_, _, chunk_id) in enumerate(ranked, 1):
        chunk = index.by_chunk[chunk_id]
        if chunk["page"] is not None:
            page = chunk["page"]
            location = f"Trang {page}"
            source = f'<a href="{escape(pdf_url, quote=True)}#page={page}" target="_blank" rel="noopener">Mở trang {page}</a>'
        else:
            first, last = chunk["line_start"], chunk["line_end"]
            location = f"Dòng {first}" if first == last else f"Dòng {first}–{last}"
            source = ""
        heading = location
        if chunk["article"] is not None:
            heading = f"Điều {chunk['article']}"
            if chunk["clause"] is not None:
                heading += f" · Khoản {chunk['clause']}"
        cards.append(
            f'<article class="library-card"><h3><span class="rank-badge">{rank}</span>{heading}</h3>'
            f'<p class="library-excerpt">{escape(chunk["text"])}</p>'
            f'<p class="library-source">{escape(item["name"])} · {location} {source}</p></article>'
        )
    return "".join(cards)


def library_pdf_route(library):
    from starlette.responses import PlainTextResponse, Response
    from starlette.routing import Route

    def open_pdf(request):
        headers = {"Cache-Control": "no-store"}
        try:
            content = library.pdf_bytes(request.path_params["doc_id"])
        except LibraryError as exc:
            return PlainTextResponse(str(exc), status_code=404, headers=headers)
        return Response(content, media_type="application/pdf", headers=headers)

    return Route("/library-pdf/{doc_id}", open_pdf)


def document_library_panel(demo, library, weight):
    import gradio as gr

    def choices():
        items = library.catalog()
        counts = Counter(item["name"].casefold() for item in items)
        options = []
        for item in items:
            label = item["name"]
            if counts[label.casefold()] > 1:
                label = f"{item['id'][:8]} · {label}"
            options.append((label, item["id"]))
        return options

    gr.HTML('<header class="search-header"><h1>Tra cứu tài liệu của tôi</h1></header>', padding=False)
    empty = gr.Markdown("Thêm PDF có lớp chữ hoặc TXT UTF-8 để bắt đầu tra cứu.", visible=False)
    with gr.Row(elem_id="library-picker"):
        selected = gr.Dropdown([], value=None, interactive=True,
                               label="Tài liệu đang tra cứu", visible=False, elem_id="library-document")
        open_upload = gr.Button("+ Thêm tài liệu", scale=0, elem_id="library-add")
    with gr.Group(visible=False, elem_id="library-upload") as upload:
        file = gr.File(label="PDF hoặc TXT UTF-8", file_types=[".pdf", ".txt"], type="filepath")
        preview = gr.HTML()
        with gr.Row():
            add = gr.Button("Lập chỉ mục", variant="primary", interactive=False, elem_id="library-index")
            cancel = gr.Button("Hủy", elem_id="library-cancel")
    gr.HTML('<p id="library-import-feedback" role="status"></p>', padding=False, container=False)
    status = gr.HTML(elem_id="library-import-status", padding=False, container=False)
    with gr.Column(visible=False, elem_id="library-search") as search_area:
        with gr.Row(elem_id="library-question-row"):
            question = gr.Textbox(label="Câu hỏi về tài liệu", placeholder="Em cần nộp đơn bảo lưu trước bao lâu?",
                                  lines=1, max_lines=3, elem_id="library-question")
            submit = gr.Button("Tra cứu", variant="primary", scale=0, elem_id="library-submit")
        gr.HTML('<p id="library-feedback" role="status"></p>', padding=False)
        results = gr.HTML(elem_id="library-results", padding=False, container=False)
        with gr.Accordion("Quản lý tài liệu", open=False):
            rebuild = gr.Button("Lập lại chỉ mục")
    token = gr.Textbox(visible=False)

    def notice(message):
        return f'<p class="library-notice" role="status">{escape(message)}</p>'

    def read_upload(payload):
        # Gradio still validates the upload path with preprocess=False and preserves FileData.
        path = Path(payload["path"])
        name = payload.get("orig_name") or path.name
        if Path(name).suffix.lower() != path.suffix.lower():
            raise LibraryError("Định dạng của tệp đã chọn không khớp tên tệp.")
        return read_document(path, name)

    open_upload.click(
        lambda: (gr.update(visible=True), ""), outputs=[upload, status], queue=False, api_name=False,
    ).then(fn=None, js="() => window.uniSearchLibrary.focus('#library-upload input[type=file]')", api_name=False)
    cancel.click(
        lambda: (gr.update(visible=False), None, "", "", gr.update(interactive=False)),
        outputs=[upload, file, preview, status, add], queue=False, api_name=False,
    ).then(fn=None, js="() => window.uniSearchLibrary.closeUpload()", api_name=False)

    def preview_file(payload):
        if not payload:
            yield "", gr.update(interactive=False)
            return
        yield notice("Đang đọc tài liệu…"), gr.update(interactive=False)
        try:
            document = read_upload(payload)
            excerpt = next(section.strip() for section in document.sections if section.strip())[:360]
            yield (f'<p><strong>{escape(document.name)}</strong> · {document.page_info}</p>'
                   f'<p class="library-excerpt">{escape(excerpt)}</p>', gr.update(interactive=True))
        except (LibraryError, OSError) as exc:
            yield notice(str(exc) if isinstance(exc, LibraryError) else "Không mở được tệp đã chọn."), gr.update(interactive=False)

    preview_event = file.change(preview_file, file, [preview, add], trigger_mode="always_last",
                                api_name=False, preprocess=False,
                                js="(file) => { window.uniSearchLibrary.clearImportFeedback(); return [file]; }")

    import_outputs = [status, selected, empty, search_area, upload, file, preview, add, cancel]

    def import_file(payload):
        yield (notice("Đang lập chỉ mục…"), *(gr.skip() for _ in import_outputs[1:]))
        try:
            if not payload:
                raise LibraryError("Hãy chọn một tệp để lập chỉ mục.")
            item, created = library.add(read_upload(payload))
        except (LibraryError, OSError, ValueError, RuntimeError) as exc:
            message = str(exc) if isinstance(exc, LibraryError) else "Không lập được chỉ mục. Hãy thử tệp khác hoặc thử lại."
            yield (notice(message), gr.skip(), gr.skip(), gr.skip(), gr.skip(), gr.update(interactive=True),
                   gr.skip(), gr.update(interactive=True), gr.update(interactive=True))
            return
        message = (f"Đã thêm tài liệu · {item['info']}." if created else "Đã chọn tài liệu trong thư viện.")
        yield (notice(message), gr.update(choices=choices(), value=item["id"], visible=True),
               gr.update(visible=False), gr.update(visible=True), gr.update(visible=False),
               gr.update(value=None, interactive=True), "",
               gr.update(interactive=False), gr.update(interactive=True))

    # The browser locks the form while sending. A retry must bypass Gradio's stale pending flag.
    import_event = add.click(
        import_file, file, import_outputs,
        trigger_mode="multiple", concurrency_id="document-import", api_name=False, preprocess=False,
        cancels=[preview_event], show_progress="hidden",
        js="(file) => { window.uniSearchLibrary.beginImport(); return [file]; }",
    )
    import_event.success(fn=None, js="() => window.uniSearchLibrary.afterImport(false)", api_name=False)
    import_event.failure(fn=None, js="() => window.uniSearchLibrary.afterImport(true)", api_name=False)

    def refresh(current):
        available = choices()
        ids = {doc_id for _, doc_id in available}
        value = current if current in ids else next(iter(available), (None, None))[1]
        return gr.update(choices=available, value=value, visible=bool(available)), gr.update(visible=not available), gr.update(visible=bool(available))

    demo.load(refresh, selected, [selected, empty, search_area], show_progress="hidden", api_name=False)
    selected.change(fn=None, inputs=selected,
                    js="(id) => { window.uniSearchLibrary.select(id); return []; }", api_name=False)
    selected.input(fn=None, js="() => { window.uniSearchLibrary.clearNotice(); return []; }", api_name=False)

    def search(query, doc_id, request):
        query = query.strip()
        try:
            if not query:
                raise LibraryError("Nhập câu hỏi về tài liệu để tra cứu.")
            if len(query) > 2500 or library.encoder.count_tokens(query) > MAX_LENGTH:
                raise LibraryError("Câu hỏi quá dài. Hãy rút gọn rồi tra cứu lại.")
            item, index = library.load(doc_id)
            scores = next(index.score([query]))
            ranked, _ = index.rank(scores, "hybrid", weight=weight, k=3, scale_degenerate_excerpt_scores=True)
            pdf_url = f"./library-pdf/{item['id']}"
            body = render_matches(item, index, ranked, pdf_url)
        except (LibraryError, OSError, ValueError, RuntimeError) as exc:
            body = notice(str(exc) if isinstance(exc, LibraryError) else "Không tra cứu được. Hãy thử lại.")
        return (f'<div class="library-response" hidden data-request="{escape(request, quote=True)}" '
                f'data-document="{escape(doc_id or "", quote=True)}">{body}</div>')

    gr.on(triggers=[submit.click, question.submit], fn=search, inputs=[question, selected, token], outputs=results,
          js="(question, id) => [question, id, window.uniSearchLibrary.start(id)]",
          trigger_mode="always_last", show_progress="hidden", api_name=False)

    def reindex(doc_id):
        yield notice("Đang lập lại chỉ mục…")
        try:
            library.rebuild(doc_id)
            yield notice("Đã lập lại chỉ mục. Bạn có thể tra cứu lại.")
        except (LibraryError, OSError, ValueError, RuntimeError) as exc:
            yield notice(str(exc) if isinstance(exc, LibraryError) else "Không lập lại được chỉ mục. Hãy thử lại.")

    rebuild.click(reindex, selected, status, trigger_mode="once", concurrency_id="document-import", api_name=False)
