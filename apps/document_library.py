"""Gradio controls for the local document library."""

import re
from collections import Counter
from html import escape
from pathlib import Path

from simcse_lab.model.encoders import MAX_LENGTH
from simcse_lab.regulation_excerpts import joined_window
from simcse_lab.retrieval.library import LibraryError, document_clause_excerpts, read_document

if __package__:
    from .evidence_selection import DEFAULT_CONFIG, select_evidence
else:
    from evidence_selection import DEFAULT_CONFIG, select_evidence

_SVG_EXT = (
    '<svg class="inline-ico" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>'
    '<polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>'
)
_SVG_LIST = (
    '<svg class="inline-ico" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/>'
    '<line x1="8" y1="18" x2="21" y2="18"/><line x1="3" y1="6" x2="3.01" y2="6"/>'
    '<line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/></svg>'
)
_SVG_CHEVRON = (
    '<svg class="inline-ico chevron-ico" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<polyline points="6 9 12 15 18 9"/></svg>'
)


def _location(chunk, pdf_url, last_page=None):
    if chunk["page"] is not None:
        page = chunk["page"]
        source = (f'<a href="{escape(pdf_url, quote=True)}#page={page}" target="_blank" '
                  f'rel="noopener noreferrer">Mở PDF ở trang {page}</a>')
        span = f"{page}–{last_page}" if last_page is not None and page != last_page else str(page)
        return f"Trang PDF {span}", source
    first, last = chunk["line_start"], chunk["line_end"]
    return (f"Dòng {first}" if first == last else f"Dòng {first}–{last}"), ""


def _context(chunk, index, item, pdf_url, *, prioritized=False):
    if "article_id" not in chunk:
        return ""
    siblings = [index.chunks[i] for i in index.groups[chunk["article_id"]]
                if index.chunks[i]["page"] == chunk["page"]]
    text, start, end = joined_window(chunk, siblings)
    if start == 0 and end == len(text):
        return ""
    # The join only traverses verified overlaps within the same physical page or TXT segment.
    left, right = chunk["char_start"] - start, chunk["char_end"] + len(text) - end
    covered = [row for row in siblings if left <= row["char_start"] < row["char_end"] <= right
               and row["clause"] == chunk["clause"]
               and text[row["char_start"] - left:row["char_end"] - left] == row["text"]]
    if not covered:
        return ""
    span = dict(chunk, line_start=min(row["line_start"] for row in covered),
                line_end=max(row["line_end"] for row in covered))
    location, link = _location(span, pdf_url)
    before = text[:start].rstrip("\n")
    matched = text[start:end]
    after = text[end:].lstrip("\n")
    plain_cls = " is-plain-txt" if (chunk["page"] is None and chunk["article"] is None) else ""
    parts = []
    if before:
        parts.append(
            f'<div class="extra-span"><span class="matched-span-tag is-muted">Phần liền trước trong cùng trang / đoạn</span>'
            f'<p class="library-excerpt{plain_cls}">{escape(before)}</p></div>'
        )
    match_label = "Đoạn ưu tiên trong chỉ mục" if prioritized else "Đoạn khớp truy vấn"
    parts.append(
        f'<div class="matched-span"><span class="matched-span-tag">{match_label}</span>'
        f'<p class="library-excerpt{plain_cls}">{escape(matched)}</p></div>'
    )
    if after:
        parts.append(
            f'<div class="extra-span"><span class="matched-span-tag is-muted">Phần tiếp nối trong cùng trang / đoạn</span>'
            f'<p class="library-excerpt{plain_cls}">{escape(after)}</p></div>'
        )
    cta = f'<div class="citation-cta"><span class="source-open-link">{link}{_SVG_EXT}</span></div>' if link else ""
    return (
        f'<details class="read-more library-context-drawer"><summary><span class="drawer-summary-left">'
        f'{_SVG_LIST} Đọc thêm ngữ cảnh</span>{_SVG_CHEVRON}</summary>'
        f'<div class="drawer-body"><div class="passage"><p class="passage-label">Nội dung đọc thêm</p>'
        f'<div class="verbatim-context">{"".join(parts)}</div></div>'
        f'<div class="citation-strip library-source"><div class="citation-primary">'
        f'<span class="citation-doc">{escape(item["name"])}</span>'
        f'<span class="citation-loc">{location}</span></div>{cta}</div></div></details>'
    )


def _fmt_score(value: float, digits: int = 2) -> str:
    return f"{round(float(value), digits) + 0.0:.{digits}f}".replace(".", ",")


def _is_label_only(chunk, coverage) -> bool:
    return bool(chunk["page"] is not None and coverage and re.fullmatch(
        rf"Trang\s+{chunk['page']}\s*/\s*{coverage[1]}", chunk["text"].strip(), re.IGNORECASE))


def _chunk_ref(chunk, location: str) -> str:
    if chunk.get("article") is None:
        return location
    ref = f"Điều {chunk['article']}"
    if chunk.get("clause") is not None:
        ref += f" · Khoản {chunk['clause']}"
    return f"{ref} · {location}"


def render_matches(item, index, ranked, pdf_url, *, decisions=None, method: str = "Hybrid", document=None,
                   scores=None):
    cards = []
    rails = []
    coverage = re.fullmatch(r"\d+/(\d+) trang có chữ", item.get("info", ""))
    doc_kind_label = "PDF cục bộ" if item.get("suffix") == ".pdf" else "TXT UTF-8"
    doc_info = item.get("info", "")
    doc_meta = f"{doc_kind_label} · {doc_info}" if doc_info else doc_kind_label
    clauses = {}
    if decisions and document is not None and document.id == item["id"] and document.suffix == item["suffix"]:
        selected = [index.by_chunk[chunk_id] for article_id, _, chunk_id in ranked if article_id in decisions]
        clauses = document_clause_excerpts(document, selected)
    for rank, (article_id, rank_score, chunk_id) in enumerate(ranked, 1):
        chunk = index.by_chunk[chunk_id]
        heading = item["name"]
        label_only = _is_label_only(chunk, coverage)
        raw_dec = None if label_only else (decisions or {}).get(article_id)
        decision = (raw_dec if (raw_dec is not None
                                and raw_dec.selected_chunk_id == chunk_id
                                and raw_dec.original_chunk_id != chunk_id
                                and raw_dec.original_chunk_id in index.by_chunk) else None)
        label = ("Dòng định vị trong lớp chữ PDF" if label_only else
                 "Đoạn ưu tiên trong cùng Điều" if decision is not None else "Đoạn được tìm thấy")
        chunk_location, source = _location(chunk, pdf_url)
        location = chunk_location
        excerpt = chunk["text"]
        evidence_note = ""
        if decision is not None:
            clause = clauses.get(chunk_id)
            if clause is not None:
                excerpt = clause.text
                if chunk["page"] is not None:
                    location, source = _location(dict(chunk, page=clause.first), pdf_url, clause.last)
                else:
                    location, source = _location(dict(chunk, line_start=clause.first, line_end=clause.last), pdf_url)
            else:
                evidence_note = ('<p class="scope-guidance">Chưa xác minh được toàn văn Khoản từ phần tài liệu đọc được. '
                                 'Chỉ hiển thị đoạn đã lập chỉ mục.</p>')
        ref = location
        if chunk["article"] is not None and not label_only:
            ref = _chunk_ref(chunk, location)
            heading = chunk.get("title") or heading
        kind = "PDF" if chunk["page"] is not None else "TXT"
        context_html = _context(chunk, index, item, pdf_url, prioritized=decision is not None) if not label_only else ""
        has_context = bool(context_html)
        reason_html = ""
        badge = ""
        sub_tags = []
        if decision is not None:
            orig_chunk = index.by_chunk[decision.original_chunk_id]
            orig_loc, _ = _location(orig_chunk, pdf_url)
            orig_ref = _chunk_ref(orig_chunk, orig_loc)
            orig_cos_str = _fmt_score(decision.original_cosine, 2)
            sel_cos_str = _fmt_score(decision.selected_cosine, 2)
            score_str = _fmt_score(rank_score, 3)
            shared_note = (f" Từ khóa trọng tâm trùng khớp: {', '.join(decision.shared_terms)}."
                           if decision.shared_terms else "")
            badge = f'<span class="rank-badge">{escape(decision.badge)}</span>'
            sub_tags.append(f'<span class="signal-tag">{escape(decision.badge)}</span>')
            bm25_note = (" Trong chế độ BM25, thứ hạng và chọn lọc đoạn chỉ dựa trên tín hiệu từ khóa; cosine chỉ để tham khảo."
                         if method == "BM25" else "")
            reason_html = (
                f'<details class="read-more result-reason"><summary><span class="drawer-summary-left">'
                f'{_SVG_LIST} Vì sao mở đoạn này?</span>{_SVG_CHEVRON}</summary>'
                f'<div class="drawer-body">'
                f'<div class="metrics-grid">'
                f'<div class="metric-tile"><span class="metric-label">Phương pháp</span>'
                f'<span class="metric-val">{escape(method)}</span></div>'
                f'<div class="metric-tile"><span class="metric-label">Điểm xếp hạng Điều</span>'
                f'<span class="metric-val"><span class="rank-badge">Điểm {escape(method)} {score_str}</span></span></div>'
                f'<div class="metric-tile"><span class="metric-label">Cosine gốc / ưu tiên</span>'
                f'<span class="metric-val">{escape(f"{orig_cos_str} / {sel_cos_str}")}</span></div>'
                f'</div>'
                f'<p class="tech-meta-line"><strong>Chọn lọc căn cứ thận trọng (Guarded A2 · {escape(decision.rule)}):</strong> '
                f'{escape(decision.reason)}{escape(shared_note)} '
                f'Đoạn truy xuất gốc: {escape(orig_ref)} (cosine {orig_cos_str}); '
                f'đoạn ưu tiên trong chỉ mục: {escape(_chunk_ref(chunk, chunk_location))} (cosine {sel_cos_str}).'
                f'{bm25_note}</p>'
                f'<details class="read-more original-excerpt"><summary>Xem đoạn truy xuất ban đầu</summary>'
                f'<p class="library-excerpt">{escape(orig_chunk["text"])}</p></details>'
                f'</div></details>'
            )
        elif scores is not None:
            chunk_index = next(i for i in index.groups[article_id] if index.chunks[i]["chunk_id"] == chunk_id)
            cosine = _fmt_score(scores[1][chunk_index])
            score = _fmt_score(rank_score, 3)
            subject = "dòng định vị trong PDF" if label_only else "đoạn truy xuất"
            reason_html = (
                '<details class="read-more result-reason"><summary>Vì sao có kết quả này?</summary>'
                '<div class="drawer-body">'
                f'<p>Phương pháp {escape(method)} · <span class="rank-badge">Điểm {escape(method)} {score}</span></p>'
                f'<p>Cosine của {subject}: {cosine}. Điểm này đo độ gần nghĩa trên thang từ −1 đến 1. '
                'Đối chiếu trang hoặc dòng được ghi trong nguồn trước khi sử dụng.</p>'
                '</div></details>'
            )
        if has_context:
            sub_tags.append('<span class="signal-tag">Có ngữ cảnh liền kề</span>')
        plain_cls = " is-plain-txt" if (chunk["page"] is None and chunk["article"] is None) else ""
        cta = f'<div class="citation-cta"><span class="source-open-link">{source}{_SVG_EXT}</span></div>' if source else ""
        citation_strip = (
            f'<div class="citation-strip library-source">'
            f'<div class="citation-primary">'
            f'<span class="citation-doc">{escape(item["name"])} · {escape(doc_meta)}</span>'
            f'<span class="citation-loc">{escape(ref)}</span>'
            f'</div>{cta}</div>'
        )
        drawers = f'<div class="folio-drawers">{context_html}{reason_html}</div>' if (context_html or reason_html) else ""
        active_cls = " is-active-folio" if rank == 1 else ""
        cards.append(
            f'<section class="topic library-card{active_cls}" data-rank="{rank}" '
            f'data-chunk="{escape(chunk_id, quote=True)}" aria-label="Kết quả {rank}">'
            f'<details class="topic-panel"{" open" if rank == 1 else ""}>'
            f'<summary class="topic-summary"><span class="rank" aria-label="Hạng {rank}">{rank}</span>'
            f'<span class="topic-label">{badge}<span class="reference">{kind} · {escape(ref)}</span>'
            f'<span role="heading" aria-level="2" class="topic-title">{escape(heading)}</span></span></summary>'
            f'<div class="topic-body">'
            f'<div class="folio-masthead-extra">{citation_strip}</div>'
            f'<div class="reading-toolbar"><div class="reading-status-line">'
            f'<span class="status-dot" aria-hidden="true"></span>'
            f'<span class="passage-label" tabindex="-1">{label}</span></div></div>'
            f'<div class="folio-body"><div class="passage">'
            f'{evidence_note}<p class="library-excerpt{plain_cls}">{escape(excerpt)}</p></div></div>'
            f'{drawers}</div></details></section>'
        )
        submeta = f'<div class="rail-submeta">{"".join(sub_tags)}</div>' if sub_tags else ""
        rails.append(
            f'<button type="button" class="rail-card" data-rank="{rank}" '
            f'aria-current="{"true" if rank == 1 else "false"}" tabindex="{"0" if rank == 1 else "-1"}">'
            f'<div class="rail-card-top"><div class="rail-rank-group">'
            f'<span class="rank-num">{rank:02d}</span>'
            f'<span class="rail-ref">{escape(ref)}</span></div>'
            f'<span class="viewing-label">Đang xem</span></div>'
            f'<span class="rail-title">{escape(heading)}</span>{submeta}</button>'
        )
    if not cards:
        return ""
    return (
        f'<div class="folio-workspace" data-active-rank="1">'
        f'<aside class="folio-rail" aria-label="Các đoạn tìm được trong tài liệu">'
        f'<div class="rail-header"><span>Các đoạn tìm được</span><span>{len(cards)} đoạn</span></div>'
        f'{"".join(rails)}</aside>'
        f'<div class="folio-stage">{"".join(cards)}</div></div>'
    )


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

    gr.HTML(
        '<header class="search-header">'
        '<p class="entry-eyebrow">Thư viện cục bộ</p>'
        '<h1>Tài liệu của tôi</h1>'
        '<p class="intro">Chọn tài liệu đang lưu hoặc thêm PDF có lớp chữ hay TXT UTF-8. '
        'Ứng dụng tìm các đoạn liên quan trong tài liệu đang chọn.</p></header>',
        padding=False,
    )
    empty = gr.Markdown("Thêm PDF có lớp chữ hoặc TXT UTF-8 để bắt đầu tra cứu.", visible=False, elem_id="library-empty-note")
    with gr.Column(elem_classes="library-composer"):
        with gr.Row(elem_id="library-picker"):
            selected = gr.Dropdown([], value=None, interactive=True,
                                   label="Tài liệu đang tra cứu", visible=False, elem_id="library-document")
            open_upload = gr.Button("+ Thêm tài liệu", scale=0, elem_id="library-add")
        with gr.Group(visible=False, elem_id="library-upload") as upload:
            gr.HTML(
                '<div class="upload-drawer-head"><span class="upload-drawer-title">Thêm tài liệu PDF hoặc TXT UTF-8</span>'
                '<span class="upload-drawer-sub">Xem trước để kiểm tra phần chữ đọc được. Lập chỉ mục chuẩn bị tệp để tra cứu.</span>'
                '<span class="upload-drawer-sub">Tối đa 15 MiB, 150 trang PDF và 500.000 ký tự. Xử lý cục bộ.</span></div>',
                padding=False, container=False,
            )
            file = gr.File(label="PDF hoặc TXT UTF-8", file_types=[".pdf", ".txt"], type="filepath",
                           elem_id="library-file")
            preview = gr.HTML()
            with gr.Row():
                add = gr.Button("Lập chỉ mục", variant="primary", interactive=False, elem_id="library-index")
                cancel = gr.Button("Hủy", elem_id="library-cancel")
        gr.HTML('<p id="library-import-feedback" role="status"></p>', padding=False, container=False)
        status = gr.HTML(elem_id="library-import-status", padding=False, container=False)
        with gr.Column(visible=False, elem_id="library-search") as search_area:
            with gr.Row(elem_id="library-question-row"):
                question = gr.Textbox(label="Câu hỏi về tài liệu", placeholder="Nhập câu hỏi về tài liệu đang chọn…",
                                      lines=1, max_lines=3, elem_id="library-question")
                submit = gr.Button("Tra cứu", variant="primary", scale=0, elem_id="library-submit")
            gr.HTML('<p id="library-feedback" role="status"></p>', padding=False)
            results = gr.HTML('<div id="library-response"></div>', elem_id="library-results", padding=False, container=False)
            with gr.Accordion("Quản lý tài liệu", open=False, elem_id="library-manage-accordion"):
                rebuild = gr.Button("Lập lại chỉ mục")
    token = gr.Textbox(visible=False)

    def notice(message, *, tone="info"):
        suffix = f" is-{tone}" if tone != "info" else ""
        return f'<p class="library-notice{suffix}" role="status">{escape(message)}</p>'

    def read_upload(payload):
        # Gradio still validates the upload path with preprocess=False and preserves FileData.
        path = Path(payload["path"])
        name = payload.get("orig_name") or path.name
        if Path(name).suffix.lower() != path.suffix.lower():
            raise LibraryError("Định dạng của tệp đã chọn không khớp tên tệp.")
        return read_document(path, name)

    open_upload.click(
        lambda: (gr.update(visible=True), ""), outputs=[upload, status], queue=False, api_name=False,
    ).then(fn=None, js="() => window.uniSearchLibrary.focusUpload()", api_name=False)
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
            yield (f'<p><strong>{escape(document.name)}</strong> · {escape(document.page_info)}</p>'
                   f'<p class="library-excerpt">{escape(excerpt)}</p>', gr.update(interactive=True))
        except (LibraryError, OSError) as exc:
            yield notice(str(exc) if isinstance(exc, LibraryError) else "Không mở được tệp đã chọn.", tone="error"), gr.update(interactive=False)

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
            yield (notice(message, tone="error"), gr.skip(), gr.skip(), gr.skip(), gr.skip(), gr.update(interactive=True),
                   gr.skip(), gr.update(interactive=True), gr.update(interactive=True))
            return
        message = (f"Đã thêm tài liệu · {item['info']}." if created else
                   "Tệp này đã có trong thư viện. Đã chọn bản lưu.")
        yield (notice(message, tone="success" if created else "info"), gr.update(choices=choices(), value=item["id"], visible=True),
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
        try:
            if not isinstance(query, str) or not isinstance(request, str) or len(request) != 36:
                raise LibraryError("Yêu cầu tra cứu không hợp lệ. Hãy thử lại.")
            query = query.strip()
            if not query:
                raise LibraryError("Nhập câu hỏi về tài liệu để tra cứu.")
            if len(query) > 2500 or library.encoder.count_tokens(query) > MAX_LENGTH:
                raise LibraryError("Câu hỏi quá dài. Hãy rút gọn rồi tra cứu lại.")
            item, index = library.load(doc_id)
            scores = next(index.score([query]))
            raw_ranked, _ = index.rank(scores, "hybrid", weight=weight, k=3, scale_degenerate_excerpt_scores=True)
            ranked, decisions = select_evidence(index, scores, raw_ranked, query, weight=weight, scale_degenerate=True)
            document = None
            if decisions:
                try:
                    document = read_document(library.original(doc_id), item["name"])
                except (LibraryError, OSError):
                    # A changed or unreadable source cannot support a full-clause display.
                    pass
            pdf_url = f"./library-pdf/{item['id']}"
            method = "BM25" if weight == 1 else "SimCSE-VN" if weight == 0 else "Hybrid"
            format_note = ""
            if item["suffix"] == ".pdf":
                cov = re.fullmatch(r"(\d+)/(\d+) trang có chữ", item.get("info", ""))
                mixed = cov and int(cov[1]) < int(cov[2])
                note_cls = "match-notice" if mixed else "scope-guidance"
                extra = f" ({int(cov[2]) - int(cov[1])} trang ảnh scan chưa có lớp chữ đọc được; không dùng OCR)." if mixed else "."
                format_note = f'<p class="{note_cls}" role="status">Chỉ tra cứu lớp chữ đã lập chỉ mục · {escape(item["info"])}{extra}</p>'
            selection_note = ""
            if ranked:
                top_art, _, top_cid = ranked[0]
                top_chunk = index.by_chunk[top_cid]
                coverage = re.fullmatch(r"\d+/(\d+) trang có chữ", item.get("info", ""))
                top_dec = None if _is_label_only(top_chunk, coverage) else decisions.get(top_art)
                if top_dec is not None:
                    selection_note += (
                        '<p class="match-notice info-notice" role="status">Đang mở Khoản có căn cứ trong cùng Điều. '
                        'Xem điểm và đoạn truy xuất gốc trong phần giải thích.</p>'
                    )
                if weight != 1:
                    top_idx = next(i for i in index.groups[top_art] if index.chunks[i]["chunk_id"] == top_cid)
                    ref_cos = min(float(scores[1][top_idx]), top_dec.original_cosine) if top_dec else float(scores[1][top_idx])
                    if ref_cos < DEFAULT_CONFIG.min_cos:
                        selection_note += (
                            f'<p class="match-notice" role="status">Độ tương đồng ngữ nghĩa thấp '
                            f'(cosine tham khảo {_fmt_score(ref_cos, 2)}); thư viện chưa hiệu chỉnh ngưỡng riêng '
                            f'cho mọi loại tài liệu, nên hãy đối chiếu trực tiếp văn bản gốc.</p>'
                        )
            summary = (f'<p class="sent-query"><strong>{escape(item["name"])}</strong> · {escape(query)}</p>'
                       f'<div class="result-tools"><span><strong>{len(ranked)} đoạn văn bản</strong> · {method}'
                       f'{(" · " + escape(item["info"])) if item.get("info") else ""}</span></div>')
            body = (f'{summary}{format_note}{selection_note}'
                    f'{render_matches(item, index, ranked, pdf_url, decisions=decisions, method=method, document=document, scores=scores)}'
                    if ranked else notice("Chưa có kết quả trong tài liệu đã chọn. Hãy thử từ khóa khác."))
        except (LibraryError, OSError, ValueError, RuntimeError) as exc:
            body = notice(str(exc) if isinstance(exc, LibraryError) else "Không tra cứu được. Hãy thử lại.", tone="error")
        return (f'<div class="library-response" hidden data-request="{escape(str(request), quote=True)}" '
                f'data-document="{escape(str(doc_id or ""), quote=True)}">{body}</div>')

    gr.on(triggers=[submit.click, question.submit], fn=search, inputs=[question, selected, token], outputs=results,
          trigger_mode="always_last", show_progress="hidden", api_name="search_document", show_api=False,
          preprocess=False)

    def reindex(doc_id):
        yield notice("Đang lập lại chỉ mục…")
        try:
            library.rebuild(doc_id)
            yield notice("Đã lập lại chỉ mục. Bạn có thể tra cứu lại.", tone="success")
        except (LibraryError, OSError, ValueError, RuntimeError) as exc:
            yield notice(str(exc) if isinstance(exc, LibraryError) else "Không lập lại được chỉ mục. Hãy thử lại.", tone="error")

    rebuild_event = rebuild.click(
        reindex, selected, status, trigger_mode="once", concurrency_id="document-import", api_name=False,
        js="(id) => { window.uniSearchLibrary.beginReindex(); return [id]; }",
    )
    rebuild_event.success(fn=None, js="() => window.uniSearchLibrary.endReindex(false)", api_name=False)
    rebuild_event.failure(fn=None, js="() => window.uniSearchLibrary.endReindex(true)", api_name=False)
