"""Local regulation search for HCMUS and the optional ViRHE4QA corpus."""

from __future__ import annotations

import argparse
import csv
import inspect
import json
import re
import time
import unicodedata
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from hashlib import sha256
from html import escape
from importlib.metadata import PackageNotFoundError, version as package_version
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from simcse_lab.model.encoders import MAX_LENGTH, MODEL_ID, REVISION, SimCSEEncoder, verify_snapshot
from simcse_lab.regulation_excerpts import (
    _table, excerpt_span, load_article_sources, render_context, render_excerpt, source_window,
)
from simcse_lab.retrieval import preprocess as retrieval_preprocess
from simcse_lab.retrieval.ingest import _CLAUSE, article_chunks, clause_spans
from simcse_lab.retrieval.search import RetrievalIndex

if __package__:
    from .academic import academic_content, navigation
    from .evidence_selection import SelectionDecision, fold_vi, query_list_intent, select_evidence
    from .evidence_selection import is_heading_only as _heading_only
    from .source_context import condition_readings, explicit_readings, is_indirect_evidence, procedure_readings
else:
    from academic import academic_content, navigation
    from evidence_selection import SelectionDecision, fold_vi, query_list_intent, select_evidence
    from evidence_selection import is_heading_only as _heading_only
    from source_context import condition_readings, explicit_readings, is_indirect_evidence, procedure_readings

D1_ARCHIVE = "https://github.com/DoPhamPhucTinh/R2GQA/blob/0653933b6f28b8a05bb822997aed734f7590670e/ViRHE4QA.zip"


ALL = "Tra cứu chung"
COHORTS = ("K21", "K22", "K23", "K24", "K25", "K26 trở đi", "Trước K21", ALL)
TRACKS = ("Chính quy", "Từ xa", ALL)
EARLY_COHORT_NOTICE = ("Demo chưa có quy chế nền cho khóa tuyển trước năm 2021. "
                       "Bạn có thể chọn Tra cứu chung để tham khảo hai văn bản hiện có.")
TRANSITION = json.loads(
    (Path(__file__).resolve().parents[1] / "data/d2/hcmus-transition-links.json").read_text(encoding="utf-8")
)
AMENDMENT_DISPLAY = json.loads(
    (Path(__file__).resolve().parents[1] / "data/d2/hcmus-amendment-display.json").read_text(encoding="utf-8")
)

_SVG_BRAND = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/>'
    '<path d="M9 7h6"/><path d="M9 11h4"/></svg>'
)
_SVG_EXT = (
    '<svg class="inline-ico" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>'
    '<polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>'
)
_SVG_MOON = (
    '<svg class="theme-ico-moon" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>'
)
_SVG_SUN = (
    '<svg class="theme-ico-sun" hidden width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/>'
    '<path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/>'
    '<path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/>'
    '<path d="m19.07 4.93-1.41 1.41"/></svg>'
)
_SVG_SEARCH = (
    '<svg class="starter-ico" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>'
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
_SVG_BACK = (
    '<svg class="inline-ico" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<line x1="19" y1="12" x2="5" y2="12"/><polyline points="12 19 5 12 12 5"/></svg>'
)
_SVG_LAYERS = (
    '<svg class="inline-ico" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/>'
    '<polyline points="2 12 12 17 22 12"/></svg>'
)
_SVG_SLIDERS = (
    '<svg class="inline-ico" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/>'
    '<line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/>'
    '<line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/>'
    '<line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/>'
    '<line x1="17" y1="16" x2="23" y2="16"/></svg>'
)


def _load_d1_sources() -> dict:
    folder = Path(__file__).resolve().parents[1] / "data" / "d1"
    documents = json.loads((folder / "documents.json").read_text(encoding="utf-8"))
    with (folder / "pdf_pages.tsv").open(encoding="utf-8", newline="") as stream:
        pages = {row["article_id"]: (row["first_page"], row["last_page"])
                 for row in csv.DictReader(stream, delimiter="\t")}
    with (folder / "sources.tsv").open(encoding="utf-8", newline="") as stream:
        return {row["article_id"]: {**documents[row["document"]], **row, "pages": pages.get(row["article_id"])}
                for row in csv.DictReader(stream, delimiter="\t")}


def _group_ranked_articles(index, ranked, limit=3, *, require_signal=False):
    groups = {}
    leaders = {}
    for _, score, chunk_id in ranked:
        chunk = index.by_chunk[chunk_id]
        topic = chunk["topic_id"]
        groups.setdefault(topic, []).append((chunk, score))
        if not require_signal or score != 0:
            leaders.setdefault(topic, (chunk, score))
    ordered = [[leader, *(item for item in groups[topic] if item[0] is not leader[0])]
               for topic, leader in list(leaders.items())[:limit]]
    return ordered, leaders


def group_results(index, ranked, limit=3, *, require_signal=False):
    groups, _ = _group_ranked_articles(index, ranked, limit, require_signal=require_signal)
    return groups


def source_link(url: str, label: str) -> str:
    if not url:
        return escape(label)
    try:
        address = urlsplit(url)
    except ValueError:
        return escape(label)
    if address.scheme != "https" or not address.netloc:
        return escape(label)
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def _edition(chunk: dict) -> str:
    return {"hcmus-qcdt-2026": "Quy chế 2026", "hcmus-qcdt-2021": "Quy chế 2021"}.get(
        chunk["doc_id"], chunk["title"]
    )


def _clause_label(number, clause_id) -> str:
    label = f"Khoản {number}"
    if clause_id and ":khoan-" in clause_id and ":" in clause_id.rsplit(":khoan-", 1)[1]:
        label += f" (lần {clause_id.rsplit(':', 1)[1]})"
    return label


def _clause_short_label(number, clause_id) -> str:
    if number is None:
        return "Phần dẫn"
    label = f"K{number}"
    if clause_id and ":khoan-" in clause_id and ":" in clause_id.rsplit(":khoan-", 1)[1]:
        label += f" · lần\u00a0{clause_id.rsplit(':', 1)[1]}"
    return label


def _rail_text(text: str) -> str:
    return escape(re.sub(r"\(lần (\d+)\)", "(lần\u00a0\\1)", text))


def _plain_citation(chunk: dict) -> str:
    label = f"Điều {chunk['article']}"
    if chunk["clause"] is not None:
        label += f" · {_clause_label(chunk['clause'], chunk.get('clause_id'))}"
    return label


def _citation(chunk: dict) -> str:
    return escape(_plain_citation(chunk))


def _scope_line(scope, question) -> str:
    return f'<p class="sent-query"><strong>{escape(scope)}</strong> · {escape(question)}</p>'


def _result_reason(text: str, technical: str = "") -> str:
    return (f'<details class="read-more result-reason"><summary><span class="drawer-summary-left">'
            f'{_SVG_SLIDERS} Vì sao có kết quả này?</span>{_SVG_CHEVRON}</summary>'
            f'<div class="drawer-body"><p>{escape(text)}</p>{technical}</div></details>')


def _a2_notice(opened: bool) -> str:
    if opened:
        return "Đang mở Khoản có căn cứ trong cùng Điều. Xem điểm và đoạn truy xuất gốc trong phần giải thích."
    return "Đã chọn Khoản có căn cứ trong cùng Điều. Mở thẻ để đối chiếu với đoạn truy xuất gốc."


def _chunk_identifiers(original_id: str, displayed_id: str) -> str:
    def row(label, value):
        return (f'<p><strong>{label}</strong><code>{escape(value)}</code>'
                f'<button type="button" class="copy-chunk-id" aria-label="Sao chép {label.lower()}">'
                'Sao chép</button></p>')

    if original_id == displayed_id:
        details = row("Mã đoạn", original_id)
    else:
        details = row("Mã đoạn truy xuất", original_id) + row("Mã đoạn đang đọc", displayed_id)
    return f'<details class="result-identifiers"><summary>Mã đoạn kỹ thuật</summary>{details}</details>'


def _display_score(score: float, places: int) -> str:
    return f"{round(score, places) + 0.0:.{places}f}".replace(".", ",")


def _rank_method(weight: float | None) -> str:
    if weight == 1:
        return "BM25"
    return "SimCSE-VN" if weight is None or weight == 0 else "Hybrid"


def _rank_badge(label: str, score: float | None = None) -> str:
    if score is not None:
        label = f"Điểm {label} {_display_score(score, 3)}"
    return f'<span class="rank-badge">{escape(label)}</span>'


def _score_reason(cosine: float, *, heading: bool = False, keywords: bool = False, technical: str = "",
                  subject: str | None = None, extra: str = "") -> str:
    value = _display_score(cosine, 2)
    target = subject or ("tiêu đề Điều" if heading else "đoạn trích")
    text = (f"Cosine của {target}: {value}. "
            f"Trên thang từ −1 đến 1, điểm càng cao thì {target} càng gần nghĩa với câu hỏi.")
    if extra:
        text += " " + extra
    if keywords:
        text += " Trong chế độ từ khóa, thứ tự kết quả dựa trên điểm BM25."
    return _result_reason(text, technical)


def _graduation_reason(chunk: dict, cohort: str | None) -> str:
    reason = (f"Khoản {chunk['clause']} Điều {chunk['article']} của {_edition(chunk)} "
              "liệt kê các điều kiện xét và công nhận tốt nghiệp.")
    if cohort and cohort != ALL:
        context = f"Bạn đã chọn {cohort}. "
        if cohort != "K26 trở đi" and chunk["doc_id"] == "hcmus-qcdt-2026":
            context += "Bản 2026 được mở để đối chiếu với quy chế 2021 theo Điều 27. "
        reason = context + reason
    return reason


def _amendments(chunk: dict) -> str:
    amendments = []
    for change in chunk.get("sua_doi", []):
        link = source_link(change["source_url"], f'Xem QĐ {change["so_hieu"]}')
        amendments.append(f'<aside class="amendment">{escape(change["noi_dung"])} {link}</aside>')
    return "".join(amendments)


def _amendment_tables(chunk, *, point=None, expand=False):
    tables = []
    for change in chunk.get("sua_doi", []):
        decision = change["so_hieu"]
        record = AMENDMENT_DISPLAY.get(decision)
        if (record is None or record["source_url"] != change["source_url"]
                or chunk["clause"] != record["target_clause"]
                or point not in (None, record["target_point"])):
            continue
        title = f"QĐ {decision} · PDF {record['pages']}"
        body = (f'<p>{escape(record["scope"])}</p>'
                f'{_table(record["headers"], record["rows"], title)}'
                f'<p>{source_link(record["source_url"], f"Mở bản ký QĐ {decision}")}</p>')
        tables.append(body if expand else
                      f'<details class="read-more" data-evidence-kind="amendment">'
                      f'<summary>Xem bảng theo {escape(title)}</summary>{body}</details>')
    return "".join(tables)


def _source_line(chunk: dict, pages=None) -> str:
    url = chunk.get("source_url", "")
    location = "Chưa xác định được vị trí trong PDF"
    action_label = f'Mở PDF gốc · QĐ {chunk["so_hieu"]}'
    if pages:
        first, last = pages
        url = f"{url}#page={first}" if url else url
        location = f"Trang PDF {first}" if first == last else f"Trang PDF {first}–{last}"
        action_label = f'Mở PDF trang {first} · QĐ {chunk["so_hieu"]}'
    issued = date.fromisoformat(chunk["ngay_ban_hanh"])
    cta = (f'<div class="citation-cta"><span class="source-open-link">{source_link(url, action_label)}'
           f'{_SVG_EXT}</span></div>') if url else ""
    provenance = (
        '<span class="citation-provenance-note">Bản ChatGPT chép từ scan, nhóm đã hiệu đính. '
        'Đối chiếu PDF khi trích dẫn.</span>'
        if not chunk.get("nguyen_van") else ""
    )
    return (
        f'<div class="citation-strip source-line">'
        f'<div class="citation-primary">'
        f'<span class="citation-doc">{escape(chunk["title"])} · QĐ {escape(chunk["so_hieu"])} · {issued:%d/%m/%Y}</span>'
        f'<span class="citation-loc">{_citation(chunk)} · {location}</span>'
        f'{provenance}'
        f'</div>{cta}</div>'
    )


def _source_tech_note(chunk: dict) -> str:
    if chunk.get("nguyen_van"):
        return '<p class="tech-source-note"><strong>Chi tiết nguồn dữ liệu:</strong> Chữ trích từ PDF gốc (đối chiếu SHA-256).</p>'
    return ('<p class="tech-source-note"><strong>Chi tiết nguồn dữ liệu:</strong> Bản ChatGPT chép từ scan, '
            'nhóm đã hiệu đính (đối chiếu SHA-256 trong data/d2/documents.yaml); chưa suy đoán số trang PDF.</p>')


def _transition_notice(chunk, cohort, *, question=None):
    if cohort not in COHORTS[:5] or chunk["doc_id"] != "hcmus-qcdt-2021":
        return ""
    article = str(chunk["article"])
    query = f" {fold_vi(question or '')} "
    items = [item for item in TRANSITION["items"] if article in item["articles"]
             and (chunk["clause"] in item["articles"][article]
                  or (question is None and chunk["clause"] is None)
                  or any(f" {topic} " in query for topic in fold_vi(item["title"]).split(" va ")))]
    if not items:
        return ""
    locations = []
    for item in items:
        first, last = item["pages"]
        pages = str(first) if first == last else f"{first}–{last}"
        locations.append(f'Mục {item["number"]} · {item["title"]} · PDF {pages}')
    link = source_link(TRANSITION["pdf"], f'Xem CV {TRANSITION["source"]}')
    return (f'<aside class="amendment" data-evidence-kind="transition">{link} áp dụng cho K2025 về trước. '
            f'{escape(". ".join(locations))}. Bên dưới là văn bản gốc năm 2021. '
            'Đọc hướng dẫn để xác định quy định áp dụng cho khóa đã chọn.</aside>')


def _render_reading(reading, index, sources, cohort):
    base = index.chunks[index.groups[reading.article_id][0]]
    target = dict(base, clause=reading.number, clause_id=reading.clause_id)
    source = sources[reading.article_id]
    title = f"Điều {target['article']}"
    if reading.number is not None:
        title = f"{_clause_label(reading.number, reading.clause_id)} {title}"
    if reading.point:
        title = f"Điểm {reading.point} {title}"
    pages = source.pages(reading.start, reading.end)
    passage = render_context(source.text[reading.start:reading.end], target)
    notice = _transition_notice(target, cohort) + _amendments(target)
    amendment = _amendment_tables(target, point=reading.point, expand=True)
    if amendment:
        passage = (f'{amendment}<details class="read-more"><summary>Bảng gốc năm 2021 (đã sửa đổi)</summary>'
                   f'{passage}</details>')
    content = f'<div class="passage"><h4>{escape(title)}</h4>{notice}{passage}{_source_line(target, pages)}</div>'
    return title, content


def _reference_details(readings, index, sources, cohort):
    details = []
    for item in readings:
        title, content = _render_reading(item, index, sources, cohort)
        details.append(
            '<details class="read-more" data-evidence-kind="reference">'
            f'<summary>Căn cứ dẫn chiếu · {escape(title)}</summary>{content}</details>'
        )
    return "".join(details)


def _indirect_caution(question, chunk, sources, *, intent):
    if not is_indirect_evidence(question, chunk, sources, intent=intent):
        return ""
    return ('<p class="scope-guidance" data-evidence-kind="indirect"><strong>Căn cứ gián tiếp.</strong> '
            'Đoạn này nêu các điều kiện được áp dụng. Cần đối chiếu thêm trước khi kết luận '
            'về trường hợp không được áp dụng.</p>')


def _supporting_readings(index, group, sources, question, cohort):
    if not sources or index is None:
        return "", ""
    primary, _ = group[0]
    source = sources.get(primary["article_id"])
    selected = source_window(primary, source) if source is not None else None
    if selected is None:
        return "", ""
    transition = _transition_notice(primary, cohort, question=question)
    intent = query_list_intent(question)
    caution = _indirect_caution(question, primary, sources, intent=intent)
    cited = [item for item in explicit_readings(primary, sources) if item.article_id in index.groups]
    blocks = []
    steps = procedure_readings(question, group, sources)
    if steps:
        blocks.append(("procedure", "Các bước theo văn bản", steps))
    chapters = [primary, *(index.chunks[index.groups[item.article_id][0]] for item in cited)]
    prerequisites = list(dict.fromkeys(
        item for chapter in chapters
        for item in condition_readings(question, chapter, sources.get(chapter["article_id"]), intent=intent)
        if (item.article_id, item.clause_id) != (primary["article_id"], selected[0])
    ))
    if prerequisites:
        blocks.append(("conditions", "Điều kiện và hồ sơ theo văn bản", prerequisites))
    bodies = []
    for kind, label, readings in blocks:
        body = "".join(_render_reading(item, index, sources, cohort)[1] for item in readings)
        if kind == "procedure":
            body += ('<p>Nếu các trích đoạn chưa nêu đủ thành phần hồ sơ hoặc lịch nộp, '
                     'xem thông báo của Trường cho đợt áp dụng, nếu có.</p>')
        bodies.append(f'<aside class="passage" data-evidence-kind="{kind}"><h3>{label}</h3>{body}</aside>')
    if selected[0] == "hcmus-qcdt-2021:dieu-17:khoan-3":
        # The verified clause specifies the semester of submission at point f.
        catalog = source_link("https://hcmus.edu.vn/phong-dao-tao/", "thông báo của Phòng Đào tạo")
        bodies.append(
            '<p class="scope-guidance" data-evidence-kind="dossier-limit">Khoản này nêu thời điểm nộp hồ sơ. '
            f'Để xác định thành phần hồ sơ và nơi nộp cho đợt xét tốt nghiệp, hãy xem {catalog}.</p>'
        )
    return transition + caution, "".join(bodies) + _reference_details(cited, index, sources, cohort)


def _article_context(chunk, source, selected, *, prioritized=False, retrieved_clause=None,
                     toc_id="", index=None, sources=None, cohort=None, question="") -> tuple[str, str, str, str]:
    """Return (toolbar_btn_html, quickbar_html, toc_drawer_html, panels_html)."""
    if not source or selected is None:
        fallback = ('<p class="source-line fallback-source-note">Chưa đối chiếu được toàn văn Điều này với chỉ mục. '
                    'Hãy đọc tiếp trong văn bản gốc.</p>')
        return "", "", "", fallback
    article = chunk["article"]
    lead, *numbered = source.clauses.items()
    if not numbered:
        start, end, _ = lead[1]
        body = render_context(source.text[start:end], chunk)
        if not body:
            return "", "", "", ""
        key = escape(f'{chunk["article_id"]}:full', quote=True)
        return_label = "Về đoạn ưu tiên" if prioritized else "Về đoạn được tìm thấy"
        pages = source.pages(start, end)
        pages_text = (f"Trang PDF {pages[0]}" if pages[0] == pages[1] else f"Trang PDF {pages[0]}–{pages[1]}") if pages else "Chưa rõ trang PDF"
        btn = (f'<button type="button" class="toc-toggle-btn" data-clause="{key}" '
               f'data-clause-label="Toàn Điều {escape(str(article), quote=True)}" '
               f'data-clause-pages="{escape(pages_text, quote=True)}" aria-expanded="false">'
               f'{_SVG_LIST} Đọc toàn Điều {_SVG_CHEVRON}</button>')
        panel = (
            f'<div hidden class="clause-panel passage" data-clause-body="{key}">'
            f'<h3 class="reading-heading-anchor" tabindex="-1">Điều {escape(str(article))} · Toàn Điều</h3>'
            f'{_amendments(chunk)}{body}'
            f'{_source_line(chunk, pages)}'
            f'<button type="button" class="return-to-excerpt">{_SVG_BACK} {return_label}</button></div>'
        )
        return btn, "", "", panel

    controls, chips, panels = [], [], []
    return_label = "Về đoạn ưu tiên" if prioritized else "Về đoạn được tìm thấy"
    intent = query_list_intent(question)
    for clause_id, (start, end, number) in (lead, *numbered):
        text = source.text[start:end]
        citation = dict(chunk, clause_id=clause_id, clause=number, text=text, char_start=start, char_end=end)
        body = render_context(text, citation)
        if not body and number is None:
            continue
        label = _clause_label(number, clause_id) if number is not None else "Phần dẫn"
        short_label = _clause_short_label(number, clause_id)
        intro = re.sub(r"^\s*(?:Khoản\s+)?\d+[.)]\s*", "", text, count=1)
        intro = re.sub(r"<!--[\s\S]*?-->|\f[ \t]*\d+", " ", intro)
        if number is None:
            intro = intro.lstrip().partition("\n")[2]
        intro = " ".join(intro.replace("**", "").split())
        if len(intro) > 84:
            intro = intro[:84].rsplit(" ", 1)[0] + "…"
        is_selected = clause_id == selected[0]
        is_retrieved = prioritized and retrieved_clause is not None and clause_id == retrieved_clause
        selected_label = ""
        if is_selected:
            selected_label = " · Có đoạn được ưu tiên" if prioritized else " · Có đoạn được tìm thấy"
        elif is_retrieved:
            selected_label = " · Có đoạn được tìm thấy"
        key = escape(clause_id or f'{chunk["article_id"]}:lead', quote=True)
        pages = source.pages(start, end)
        pages_text = (f"Trang PDF {pages[0]}" if pages[0] == pages[1] else f"Trang PDF {pages[0]}–{pages[1]}") if pages else "Chưa rõ trang PDF"
        hit_attr = ' data-primary="true"' if is_selected else (' data-retrieved="true"' if is_retrieved else "")
        controls.append(
            f'<li><button type="button" class="clause-item-btn" data-clause="{key}" '
            f'data-clause-label="{escape(label, quote=True)}" '
            f'data-clause-pages="{escape(pages_text, quote=True)}"{hit_attr} '
            f'aria-expanded="false" aria-current="{"true" if is_selected else "false"}">'
            f'<strong class="clause-item-name">{escape(label + selected_label)}</strong>'
            f'<span class="clause-item-preview">{escape(intro)}</span></button></li>'
        )
        marker = '<span class="quick-chip-marker" aria-hidden="true"></span>' if (is_selected or is_retrieved) else ""
        chips.append(
            f'<button type="button" class="quick-chip" data-clause="{key}" '
            f'data-clause-label="{escape(label, quote=True)}" '
            f'data-clause-pages="{escape(pages_text, quote=True)}"{hit_attr} '
            f'aria-current="{"true" if is_selected else "false"}" title="{escape(label, quote=True)}">'
            f'{marker}{escape(short_label)}</button>'
        )
        guidance = _transition_notice(citation, cohort)
        references = ""
        if index is not None and sources:
            guidance += _indirect_caution(question, citation, sources, intent=intent)
            cited = [item for item in explicit_readings(citation, sources) if item.article_id in index.groups]
            references = _reference_details(cited, index, sources, cohort)
        panels.append(
            f'<div hidden class="clause-panel passage" data-clause-body="{key}">'
            f'<h3 class="reading-heading-anchor" tabindex="-1">Điều {escape(str(article))} · {escape(label)}</h3>'
            f'{guidance}{_amendments(citation)}{_amendment_tables(citation)}{body}{references}'
            f'{_source_line(citation, pages)}'
            f'<button type="button" class="return-to-excerpt">{_SVG_BACK} {return_label}</button></div>'
        )

    id_attr = f' id="{escape(toc_id, quote=True)}"' if toc_id else ""
    ctrl_attr = f' aria-controls="{escape(toc_id, quote=True)}"' if toc_id else ""
    count = len(controls)
    btn = (
        f'<button type="button" class="toc-toggle-btn" data-action="toggle-toc" '
        f'aria-expanded="false"{ctrl_attr}>'
        f'{_SVG_LIST} Xem các Khoản của Điều {escape(str(article))} ({count}) {_SVG_CHEVRON}</button>'
    )
    quickbar = (
        f'<div class="clause-quickbar" hidden role="navigation" '
        f'aria-label="Chuyển nhanh các Khoản của Điều {escape(str(article), quote=True)}">'
        f'<span class="clause-quickbar-label">Chuyển nhanh:</span>{"".join(chips)}</div>'
    )
    drawer = (
        f'<div class="clause-toc"{id_attr} hidden role="region" '
        f'aria-label="Mục lục các Khoản của Điều {escape(str(article), quote=True)}">'
        f'<ul class="clause-list">{"".join(controls)}</ul></div>'
    )
    return btn, quickbar, drawer, "".join(panels)


def _edition_body(chunk: dict, index, *, expand_excerpt: bool = False, sources=None, related=False,
                  include_toc: bool = True, retrieved_chunk=None, toc_id: str = "",
                  selection_label: str = "", raw_excerpt: bool = False, preface="", related_readings="",
                  cohort=None, question="") -> str:
    siblings = [index.chunks[i] for i in index.groups[chunk["article_id"]]] if index is not None else []
    source = (sources or {}).get(chunk["article_id"])
    selected = source_window(chunk, source) if source is not None else None
    heading_only = _heading_only(chunk)
    page_span = None
    coverage = ""
    if selection_label and selected is not None:
        _, start, end = selected
        excerpt = render_context(source.text[start:end], chunk)
        page_span = start, end
    elif raw_excerpt or selection_label:
        excerpt = render_context(chunk["text"], chunk)
        if selected is not None:
            page_span = chunk["char_start"], chunk["char_end"]
        if selection_label:
            coverage = ('<p class="scope-guidance">Chưa xác minh được toàn văn Khoản. '
                        'Chỉ hiển thị đoạn đã lập chỉ mục.</p>')
    else:
        excerpt = ("<p class=\"heading-note-inline\">Khớp tiêu đề Điều.</p>" if heading_only else
                   render_excerpt(chunk, siblings, expand=expand_excerpt, source=source))
        if selected is not None:
            page_span = ((chunk["char_start"], chunk["char_end"]) if heading_only
                         else (excerpt_span(chunk, source) or (chunk["char_start"], chunk["char_end"])))
    if not excerpt:
        excerpt = ("<p class=\"heading-note-inline\">Khớp tiêu đề Điều.</p>" if chunk["clause"] is None else
                   f'<p class="source-layout">{escape(chunk["text"])}</p>')
    excerpt = coverage + excerpt
    is_preferred = bool(selection_label) or expand_excerpt
    label = "Nội dung đọc thêm" if related else (
        escape(selection_label) if selection_label else (
            "Đoạn ưu tiên theo điều kiện tốt nghiệp" if expand_excerpt else "Đoạn được tìm thấy"))
    return_label = "Về đoạn ưu tiên" if is_preferred else "Về đoạn được tìm thấy"
    pages = source.pages(*page_span) if page_span is not None else None
    retrieved_clause = None
    if include_toc and is_preferred and retrieved_chunk is not None and source is not None:
        retrieved_window = source_window(retrieved_chunk, source)
        if retrieved_window is not None:
            retrieved_clause = retrieved_window[0]
    toc_btn = quickbar = toc_drawer = clause_panels = ""
    if include_toc:
        toc_btn, quickbar, toc_drawer, clause_panels = _article_context(
            chunk, source, selected, prioritized=is_preferred,
            retrieved_clause=retrieved_clause, toc_id=toc_id,
            index=index, sources=sources, cohort=cohort, question=question,
        )
    amended_excerpt = _amendment_tables(chunk) if include_toc and selected is not None else ""
    citation_html = _source_line(chunk, pages)
    if related or not include_toc:
        rel_toolbar = (
            '<div class="reading-toolbar"><div class="reading-status-line">'
            '<span class="status-dot" aria-hidden="true"></span>'
            f'<span class="passage-label" tabindex="-1" data-primary-label="{escape(label, quote=True)}">{label}</span>'
            f'<span class="reading-status-coord" hidden></span>'
            f'<button type="button" class="btn-return return-to-excerpt" hidden>{_SVG_BACK} {return_label}</button>'
            f'</div>{toc_btn}</div>'
        ) if toc_btn else ""
        rel_label = "" if toc_btn else f'<p class="passage-label" tabindex="-1">{label}</p>'
        return (
            f'<div class="folio-masthead-extra">{citation_html}</div>'
            f'{rel_toolbar}{quickbar}{toc_drawer}'
            f'<div class="folio-body"><div class="primary-passage">{preface}{_amendments(chunk)}'
            f'<div class="passage">{rel_label}{amended_excerpt}{excerpt}</div></div>'
            f'{clause_panels}</div>'
        )
    return (
        f'<div class="folio-masthead-extra">{citation_html}</div>'
        f'<div class="reading-toolbar">'
        f'<div class="reading-status-line">'
        f'<span class="status-dot" aria-hidden="true"></span>'
        f'<span class="passage-label" tabindex="-1" data-primary-label="{escape(label, quote=True)}">{label}</span>'
        f'<span class="reading-status-coord" hidden></span>'
        f'<button type="button" class="btn-return return-to-excerpt" hidden>{_SVG_BACK} {return_label}</button>'
        f'</div>{toc_btn}</div>'
        f'{quickbar}{toc_drawer}'
        f'<div class="folio-body">'
        f'<div class="primary-passage">{preface}{_amendments(chunk)}'
        f'<div class="passage">{amended_excerpt}{excerpt}</div>'
        f'{related_readings}</div>'
        f'{clause_panels}</div>'
    )


def render_groups(groups, index=None, *, expand_first: bool = True, question: str = "",
                  keyword_matches: bool = False, full_excerpts=(), scores=None, cohort: str | None = None,
                  rank_leaders=None, rank_method: str = "", sources=None, raw_rank=None,
                  warning: str = "", prioritized=(), warning_tone: str = "warning",
                  below_threshold: bool = False, id_prefix: str = "",
                  selection_decisions: dict[str, SelectionDecision] | None = None) -> str:
    cards = []
    rail_items = []
    editions = {}
    method_slug = id_prefix or ("bm25" if keyword_matches else (re.sub(r"[^a-z0-9]+", "", rank_method.lower()) or "primary"))
    for number, chunks in enumerate(groups, 1):
        primary, _ = chunks[0]
        editions.setdefault(primary["doc_id"], primary)
        badge = badge_text = reason = ""
        direct = primary["chunk_id"] in full_excerpts
        raw_dec = None if (direct or index is None) else (selection_decisions or {}).get(primary["article_id"])
        decision = (raw_dec if (raw_dec is not None
                                and raw_dec.selected_chunk_id == primary["chunk_id"]
                                and raw_dec.original_chunk_id != primary["chunk_id"]
                                and raw_dec.original_chunk_id in index.by_chunk) else None)
        selection_label = "Đoạn ưu tiên trong cùng Điều" if decision is not None else ""
        retrieved_chunk = None
        if rank_leaders is not None:
            leader, rank_score = rank_leaders[primary["topic_id"]]
            raw_position, original_id = (raw_rank or {}).get(leader["article_id"], (number, leader["chunk_id"]))
            original = index.by_chunk[original_id]
            dec_orig = index.by_chunk[decision.original_chunk_id] if decision is not None else None
            if direct and original_id != primary["chunk_id"]:
                retrieved_chunk = original
            elif dec_orig is not None:
                retrieved_chunk = dec_orig
            if primary["chunk_id"] in prioritized:
                badge_text = "Chọn theo khóa" if cohort and cohort != ALL else "Chọn theo điều kiện tốt nghiệp"
                badge = _rank_badge(badge_text)
            elif decision is not None:
                badge_text = decision.badge
                badge = _rank_badge(badge_text)
            cos_source = dec_orig if dec_orig is not None else original
            orig_cos = _display_score(_chunk_cosine(index, scores, cos_source), 2) if scores is not None else "—"
            pri_cos = (_display_score(_chunk_cosine(index, scores, primary), 2)
                       if (scores is not None and retrieved_chunk is not None) else "")
            cos_tile_label = "Cosine gốc / ưu tiên" if pri_cos else "Cosine đoạn khớp"
            cos_tile_val = f"{orig_cos} / {pri_cos}" if pri_cos else orig_cos
            metrics_grid = (
                f'<div class="metrics-grid">'
                f'<div class="metric-tile"><span class="metric-label">Phương pháp</span>'
                f'<span class="metric-val">{escape(rank_method)}</span></div>'
                f'<div class="metric-tile"><span class="metric-label">Hạng Điều trước xử lý</span>'
                f'<span class="metric-val">Hạng {raw_position}</span></div>'
                f'<div class="metric-tile"><span class="metric-label">Điểm xếp hạng Điều</span>'
                f'<span class="metric-val">{_rank_badge(rank_method, rank_score)}</span></div>'
                f'<div class="metric-tile"><span class="metric-label">{cos_tile_label}</span>'
                f'<span class="metric-val">{escape(cos_tile_val)}</span></div>'
                f'</div>'
            )
            technical = (
                f'{metrics_grid}'
                f'<p class="tech-meta-line">Phương pháp {escape(rank_method)} · Hạng Điều trước xử lý {raw_position} · '
                f'{_citation(original)} của {escape(_edition(original))}.</p>'
            )
            if rank_method == "Hybrid":
                technical += ("<p class=\"tech-meta-line\">Điểm xếp hạng Điều kết hợp cực đại BM25 và SimCSE-VN trong Điều. "
                              "Hai cực đại có thể đến từ hai đoạn khác nhau. Điểm của đoạn tính trên hai tín hiệu của cùng đoạn.</p>")
            if direct:
                threshold_note = (" Thẻ ưu tiên đầu vẫn được mở dù dưới ngưỡng cảnh báo."
                                  if number == 1 and below_threshold else "")
                technical += (f'<p class="tech-meta-line">{escape(_graduation_reason(primary, cohort))} '
                              f'Đoạn gốc theo {escape(rank_method)}: {_citation(original)}.{threshold_note}</p>')
                if retrieved_chunk is not None:
                    technical += ('<details class="read-more original-excerpt"><summary>Xem đoạn truy xuất ban đầu</summary>'
                                  f'{_edition_body(original, index, sources=sources, include_toc=False)}</details>')
            elif decision is not None and dec_orig is not None:
                shared_note = (f" Từ khóa trọng tâm trùng khớp: {', '.join(decision.shared_terms)}."
                               if decision.shared_terms else "")
                technical += (
                    f'<p class="tech-meta-line"><strong>Chọn lọc căn cứ thận trọng (Guarded A2 · {escape(decision.rule)}):</strong> '
                    f'{escape(decision.reason)}{escape(shared_note)} '
                    f'Đoạn gốc theo {escape(rank_method)}: {_citation(dec_orig)} của {escape(_edition(dec_orig))} '
                    f'(cosine {_display_score(decision.original_cosine, 2)}); '
                    f'đoạn ưu tiên trong chỉ mục: {_citation(primary)} của {escape(_edition(primary))} '
                    f'(cosine {_display_score(decision.selected_cosine, 2)}).</p>'
                    '<details class="read-more original-excerpt"><summary>Xem đoạn truy xuất ban đầu</summary>'
                    f'{_edition_body(dec_orig, index, sources=sources, include_toc=False, raw_excerpt=True)}</details>'
                )
            technical += _source_tech_note(primary) + _chunk_identifiers(original_id, primary["chunk_id"])
            if scores is not None:
                if retrieved_chunk is not None:
                    orig_ref = _plain_citation(cos_source)
                    pri_ref = _plain_citation(primary)
                    orig_subject = (f"tiêu đề Điều truy xuất ban đầu ({orig_ref})" if _heading_only(cos_source)
                                    else f"đoạn truy xuất ban đầu ({orig_ref})")
                    guard_note = (" Ngưỡng cảnh báo xét thận trọng trên giá trị nhỏ hơn giữa đoạn gốc và đoạn ưu tiên."
                                  if decision is not None else "")
                    extra = (f"Cosine của đoạn ưu tiên trong chỉ mục ({pri_ref}): "
                             f"{_display_score(_chunk_cosine(index, scores, primary), 2)}.{guard_note}"
                             if decision is not None else
                             f"Cosine của đoạn ưu tiên dùng để xét cảnh báo ({pri_ref}): "
                             f"{_display_score(_chunk_cosine(index, scores, primary), 2)}.")
                    reason = _score_reason(_chunk_cosine(index, scores, cos_source), keywords=keyword_matches,
                                           technical=technical, subject=orig_subject, extra=extra)
                else:
                    reason = _score_reason(_chunk_cosine(index, scores, original), keywords=keyword_matches,
                                           technical=technical, heading=_heading_only(original))
            else:
                reason = _result_reason("", technical)
        elif decision is not None:
            dec_orig = index.by_chunk[decision.original_chunk_id]
            retrieved_chunk = dec_orig
            badge_text = decision.badge
            badge = _rank_badge(badge_text)
            shared_note = (f" Từ khóa trọng tâm trùng khớp: {', '.join(decision.shared_terms)}."
                           if decision.shared_terms else "")
            orig_cos_note = (f" (cosine {_display_score(decision.original_cosine, 2)})"
                             if scores is not None else "")
            sel_cos_note = (f" (cosine {_display_score(decision.selected_cosine, 2)})"
                            if scores is not None else "")
            dec_tech = (
                f'<p class="tech-meta-line"><strong>Chọn lọc căn cứ thận trọng (Guarded A2 · {escape(decision.rule)}):</strong> '
                f'{escape(decision.reason)}{escape(shared_note)} '
                f'Đoạn gốc: {_citation(dec_orig)} của {escape(_edition(dec_orig))} '
                f'<code>{escape(dec_orig["chunk_id"])}</code>{orig_cos_note}; '
                f'đoạn ưu tiên trong chỉ mục: {_citation(primary)} của {escape(_edition(primary))} '
                f'<code>{escape(primary["chunk_id"])}</code>{sel_cos_note}.</p>'
                '<details class="read-more original-excerpt"><summary>Xem đoạn truy xuất ban đầu</summary>'
                f'{_edition_body(dec_orig, index, sources=sources, include_toc=False, raw_excerpt=True)}</details>'
                f'{_source_tech_note(primary)}'
            )
            if scores is not None:
                reason = _score_reason(_chunk_cosine(index, scores, dec_orig), keywords=keyword_matches,
                                       technical=dec_tech, heading=_heading_only(dec_orig))
            else:
                reason = _result_reason("", dec_tech)
        elif scores is not None:
            reason = _score_reason(_chunk_cosine(index, scores, primary), keywords=keyword_matches,
                                   technical=_source_tech_note(primary), heading=_heading_only(primary))
        else:
            reason = _result_reason("", _source_tech_note(primary))
        alternatives = []
        for alt_idx, (chunk, _) in enumerate(chunks[1:], 1):
            editions.setdefault(chunk["doc_id"], chunk)
            other_title = f'<span class="other-title">{escape(chunk["article_title"])}</span>'
            comparison = (' · Đối chiếu' if cohort and cohort != ALL and chunk["doc_id"] != primary["doc_id"] else '')
            alt_dec = (selection_decisions or {}).get(chunk["article_id"]) if index is not None else None
            alt_dec = (alt_dec if (alt_dec is not None
                                   and alt_dec.selected_chunk_id == chunk["chunk_id"]
                                   and alt_dec.original_chunk_id != chunk["chunk_id"]
                                   and alt_dec.original_chunk_id in index.by_chunk) else None)
            alt_orig = index.by_chunk[alt_dec.original_chunk_id] if alt_dec is not None else None
            alt_toc_id = f"toc-{method_slug}-r{number}-alt{alt_idx}"
            body = _edition_body(
                chunk, index, sources=sources, related=True, toc_id=alt_toc_id,
                retrieved_chunk=alt_orig,
                selection_label=("Đoạn ưu tiên trong cùng Điều" if alt_dec is not None else ""),
                cohort=cohort, question=question, preface=_transition_notice(chunk, cohort, question=question),
            )
            alt_badge = _rank_badge(alt_dec.badge) if alt_dec is not None else ""
            if alt_dec is not None and alt_orig is not None:
                alt_orig_cos = (f" (cosine {_display_score(alt_dec.original_cosine, 2)})"
                                if scores is not None else "")
                alt_sel_cos = (f" (cosine {_display_score(alt_dec.selected_cosine, 2)})"
                               if scores is not None else "")
                body += (
                    f'<p class="tech-meta-line"><strong>Guarded A2 ({escape(alt_dec.rule)}):</strong> '
                    f'đoạn truy xuất gốc của phiên bản này là {_citation(alt_orig)} '
                    f'<code>{escape(alt_orig["chunk_id"])}</code>{alt_orig_cos}; '
                    f'Khoản ưu tiên là {_citation(chunk)}{alt_sel_cos}.</p>'
                    '<details class="read-more original-excerpt"><summary>Xem đoạn truy xuất ban đầu</summary>'
                    f'{_edition_body(alt_orig, index, sources=sources, include_toc=False, raw_excerpt=True)}</details>'
                )
            alternatives.append(
                f'<details class="edition"><summary>{alt_badge}{escape(_edition(chunk))} · {_citation(chunk)}'
                f'{comparison}{other_title}</summary>{body}</details>'
            )
        opened = " open" if number == 1 and expand_first else ""
        if retrieved_chunk is None and direct and index is not None and raw_rank and primary["article_id"] in raw_rank:
            candidate_id = raw_rank[primary["article_id"]][1]
            if candidate_id != primary["chunk_id"]:
                retrieved_chunk = index.by_chunk[candidate_id]
        toc_id = f"toc-{method_slug}-r{number}"
        preface, related_readings = _supporting_readings(index, chunks, sources, question, cohort)
        body = _edition_body(
            primary, index,
            expand_excerpt=direct,
            sources=sources, retrieved_chunk=retrieved_chunk, toc_id=toc_id,
            selection_label=selection_label, preface=preface, related_readings=related_readings,
            cohort=cohort, question=question,
        )
        related = (
            f'<details class="read-more related-articles"><summary><span class="drawer-summary-left">'
            f'{_SVG_LAYERS} Điều cùng chủ đề ({len(alternatives)})</span>{_SVG_CHEVRON}</summary>'
            f'<div class="drawer-body">{"".join(alternatives)}</div></details>'
        ) if alternatives else ""
        drawers = f'<div class="folio-drawers">{related}{reason}</div>' if (related or reason) else ""
        active_cls = " is-active-folio" if number == 1 else ""
        low_conf_cue = (
            f'<span class="low-conf-cue">Độ khớp thấp — Nhấn để mở nội dung Điều {escape(str(primary["article"]))} đối chiếu</span>'
            if (number == 1 and not expand_first) else ""
        )
        cards.append(
            f'<section aria-label="Kết quả {number}" class="topic{active_cls}" data-rank="{number}" '
            f'data-chunk="{escape(primary["chunk_id"], quote=True)}"><details class="topic-panel"{opened}>'
            f'<summary class="topic-summary"><span class="rank" aria-label="Hạng {number}">{number}</span>'
            f'<span class="topic-label">{badge}<span class="reference">{escape(_edition(primary))} · {_citation(primary)}</span>'
            f'<span role="heading" aria-level="2" class="topic-title">{escape(primary["article_title"])}</span>'
            f'{low_conf_cue}</span></summary><div class="topic-body">{body}'
            f'{drawers}</div></details></section>'
        )
        sub_tags = []
        if badge_text:
            sub_tags.append(f'<span class="signal-tag">{escape(badge_text)}</span>')
        if primary.get("sua_doi"):
            sub_tags.append('<span class="signal-tag is-warn">Có sửa đổi</span>')
        if _heading_only(primary):
            sub_tags.append('<span class="signal-tag is-neutral">Khớp tiêu đề Điều</span>')
        if alternatives:
            sub_tags.append(f'<span class="rail-related-count">{len(alternatives)} Điều cùng chủ đề</span>')
        submeta = f'<div class="rail-submeta">{"".join(sub_tags)}</div>' if sub_tags else ""
        rail_ref = _rail_text(f"{_edition(primary)} · {_plain_citation(primary)}")
        rail_items.append(
            f'<button type="button" class="rail-card" data-rank="{number}" '
            f'aria-current="{"true" if number == 1 else "false"}" tabindex="{"0" if number == 1 else "-1"}">'
            f'<div class="rail-card-top"><div class="rail-rank-group">'
            f'<span class="rank-num">{number:02d}</span>'
            f'<span class="rail-ref">{rail_ref}</span></div>'
            f'<span class="viewing-label">Đang xem</span></div>'
            f'<span class="rail-title">{escape(primary["article_title"])}</span>'
            f'{submeta}</button>'
        )
    if not cards:
        return ""
    scope = []
    for chunk in editions.values():
        status = chunk.get("trang_thai")
        scope.append(f'<div><strong>{escape(_edition(chunk))} · {escape(chunk["title"])}</strong>'
                     f'<p>{escape(chunk["hieu_luc"])}{(" " + escape(status)) if status else ""}</p></div>')
    scope_label = ""
    if cohort:
        scope_label = cohort
        if cohort != ALL:
            scope_label += f' · {_edition(groups[0][0][0])}'
        else:
            scope_label += " · Quy chế 2021 và 2026"
        scope_label = _scope_line(scope_label, question)
        if cohort not in (ALL, "K26 trở đi"):
            transition = source_link(TRANSITION["notice"], "Hướng dẫn áp dụng cho K2025 trở về trước")
            scope_label += ('<p class="scope-guidance">Theo Điều 27, Trường lựa chọn áp dụng quy định mới '
                            f'có lợi hơn. Đối chiếu {transition} (ngoài chỉ mục).</p>')
    notice_class = "match-notice info-notice" if warning_tone == "info" else "match-notice"
    match_flag = ' data-weak-match="true"' if below_threshold else ""
    notice = f'<p class="{notice_class}" role="status"{match_flag}>{escape(warning)}</p>' if warning else ""
    workspace = (
        f'<div class="folio-workspace" data-active-rank="1">'
        f'<aside class="folio-rail" aria-label="Danh sách kết quả xếp hạng">'
        f'<div class="rail-header"><span>Kết quả xếp hạng</span><span>{len(cards)} chủ đề</span></div>'
        f'{"".join(rail_items)}</aside>'
        f'<div class="folio-stage">{"".join(cards)}</div></div>'
    )
    return (f'<div class="reading" lang="vi" data-query="{escape(question, quote=True)}">'
            f'{scope_label}<div class="result-tools"><span><strong>{len(cards)} chủ đề gần nhất</strong></span>'
            f'<details class="scope"><summary>Áp dụng theo khóa tuyển sinh {_SVG_CHEVRON}</summary>'
            f'<div class="validity-drawer">{"".join(scope)}</div></details>'
            f'</div>{notice}{workspace}</div>')


def _cohort_groups(index, ranked, edition, *, keywords=False):
    selected = ranked if edition is None else [item for item in ranked if index.by_chunk[item[2]]["doc_id"] == edition]
    groups, leaders = _group_ranked_articles(index, selected, require_signal=keywords)
    if edition == "hcmus-qcdt-2021":
        by_topic = {group[0][0]["topic_id"]: group for group in groups}
        for _, score, chunk_id in ranked:
            chunk = index.by_chunk[chunk_id]
            if chunk["doc_id"] == "hcmus-qcdt-2026" and chunk["topic_id"] in by_topic:
                by_topic[chunk["topic_id"]].append((chunk, score))
    return groups, leaders


def _chunk_cosine(index, scores, chunk):
    return next(scores[1][i] for i in index.groups[chunk["article_id"]]
                if index.chunks[i]["chunk_id"] == chunk["chunk_id"])


def _asks_graduation_conditions(question: str) -> bool:
    # Only redirect broad eligibility questions. A qualifier such as "hồ sơ",
    # "hạng giỏi" or "ai ký" changes the evidence the student needs.
    decomposed = unicodedata.normalize("NFD", question.casefold().replace("đ", "d"))
    words = re.findall(r"[a-z0-9]+", "".join(c for c in decomposed if not unicodedata.combining(c)))
    text = " ".join(words)
    if not re.search(r"\b(tot nghiep|ra truong)\b", text) or not re.search(
        r"\b(dieu kien|yeu cau|can gi|can (?:dap ung|dat)|can nhung gi)\b", text
    ):
        return False
    generic = ("dieu kien|yeu cau|tot nghiep|ra truong|cong nhan|dap ung|sinh vien|"
               "nhung|nhu the nao|the nao|la|gi|nao|muon|can|dat|phai|du|de|thi|"
               "em|minh|toi|duoc|xet|cac|gom|bao gom|xin|cho|hoi|biet|cua|co|vay|a|va|k[0-9]{2}")
    return not re.sub(r"\b(?:" + generic + r")\b", "", text).strip()


def _graduation_citations(index):
    # Resolve the cited list from the document itself. If an edition has
    # competing lists, leave its retrieved articles in their original order.
    found = {}
    for indices in index.groups.values():
        chunk = index.chunks[indices[0]]
        if "tốt nghiệp" not in chunk["article_title"].casefold():
            continue
        for i in indices:
            candidate = index.chunks[i]
            lead, _, listing = " ".join(candidate["text"].casefold().split()).partition(":")
            if listing.lstrip().startswith("a)") and candidate["clause"] is not None and re.fullmatch(
                r"\d+[.)] sinh viên .*tốt nghiệp khi có đủ các điều kiện sau", lead
            ):
                found.setdefault(chunk["doc_id"], []).append(candidate)
    return {items[0]["article_id"]: items[0]["chunk_id"] for items in found.values() if len(items) == 1}


def _prefer_citations(ranked, citations):
    ordered = sorted(ranked, key=lambda item: item[0] not in citations)
    return [(article, score, citations.get(article, original)) for article, score, original in ordered]


def _method_results(index, ranked, citations, scores, *, method, edition, cohort, question,
                    threshold, show_reasons, sources, id_prefix: str = "",
                    method_weight: float | None = 0.6, guard_evidence: bool = True):
    raw = {article: (rank, chunk) for rank, (article, _, chunk) in enumerate(ranked, 1)}
    keywords = method == "BM25"
    if guard_evidence:
        guarded, decisions = select_evidence(index, scores, ranked, question, weight=method_weight)
    else:
        guarded, decisions = ranked, {}
    preferred = _prefer_citations(guarded, citations) if citations else guarded
    active_decisions = {art: dec for art, dec in decisions.items() if art not in citations}
    groups, leaders = _cohort_groups(index, preferred, edition, keywords=keywords)
    no_lexical_match = keywords and not groups and bool(citations)
    if no_lexical_match:
        direct_ranked = [item for item in preferred if item[0] in citations]
        groups, leaders = _cohort_groups(index, direct_ranked, edition)
    if not groups:
        return "", ""
    first = groups[0][0][0]
    cosine = _chunk_cosine(index, scores, first)
    direct = citations.get(first["article_id"]) == first["chunk_id"]
    first_dec = None if direct else active_decisions.get(first["article_id"])
    effective_cosine = min(cosine, first_dec.original_cosine) if first_dec is not None else cosine
    low_confidence = threshold is not None and effective_cosine < threshold
    if threshold is None:
        notice = "Chưa cấu hình ngưỡng cảnh báo."
    elif low_confidence:
        if first_dec is not None and cosine >= threshold > first_dec.original_cosine:
            orig_ref = _plain_citation(index.by_chunk[first_dec.original_chunk_id])
            notice = (f"Độ khớp ngữ nghĩa thấp ở đoạn truy xuất gốc của {method} "
                      f"({_edition(first)}, {orig_ref}). Hãy đối chiếu văn bản gốc.")
        else:
            notice = (f"Độ khớp ngữ nghĩa thấp đối với trích đoạn hạng đầu của {method} "
                      f"({_edition(first)}, {_plain_citation(first)}). Hãy đối chiếu văn bản gốc.")
    else:
        notice = ""
    warning_tone = ("info" if (direct or first_dec is not None) and threshold is not None
                    and not low_confidence and not no_lexical_match else "warning")
    if no_lexical_match:
        notice = (notice + " Không có từ khóa khớp trong phạm vi đã chọn. Điểm BM25 bằng 0. "
                  "Căn cứ dưới đây được mở theo ưu tiên hiển thị.").strip()
    if direct:
        notice = (notice + " Mở Khoản liệt kê điều kiện xét và công nhận tốt nghiệp theo ưu tiên hiển thị.").strip()
    elif first_dec is not None:
        notice = (notice + " " + _a2_notice(not low_confidence)).strip()
    if citations:
        original_groups, _ = _cohort_groups(index, ranked, edition, keywords=keywords)
        prioritized = {chunk["chunk_id"] for i, group in enumerate(groups)
                       for chunk, _ in group[:1]
                       if citations.get(chunk["article_id"]) == chunk["chunk_id"]
                       and (i >= len(original_groups) or original_groups[i][0][0]["chunk_id"] != chunk["chunk_id"])}
    else:
        prioritized = set()
    return (render_groups(groups, index, question=question, keyword_matches=keywords,
                          expand_first=direct or threshold is None or not low_confidence,
                          full_excerpts=citations.values(), scores=scores if show_reasons else None,
                          cohort=cohort, rank_leaders=leaders if show_reasons else None, rank_method=method,
                          sources=sources, raw_rank=raw, warning=notice, prioritized=prioritized,
                          warning_tone=warning_tone, below_threshold=low_confidence, id_prefix=id_prefix,
                          selection_decisions=active_decisions), notice)


def answer(index, question, weight=None, threshold=None, *, edition=None, cohort=None, show_reasons=True,
           sources=None, prefer_graduation=True, guard_evidence: bool = True):
    question = question.strip()
    if not question:
        return "", "", "Nhập câu hỏi để tra cứu."
    try:
        scores = next(index.score([question]))
    except ValueError as exc:
        if "input exceeds" in str(exc):
            return "", "", "Câu hỏi vượt giới hạn đầu vào. Hãy rút gọn câu hỏi."
        raise
    citations = _graduation_citations(index) if prefer_graduation and _asks_graduation_conditions(question) else {}
    options = dict(edition=edition, cohort=cohort, question=question, threshold=threshold,
                   show_reasons=show_reasons, sources=sources, guard_evidence=guard_evidence)
    baseline, _ = index.rank(scores, "bm25")
    lexical, lexical_notice = _method_results(index, baseline, citations, scores, method="BM25", method_weight=1, **options)
    if not lexical:
        scope_html = ""
        if cohort:
            edition_name = ("Quy chế 2021 và 2026" if cohort == ALL else
                            "Quy chế 2026" if edition == "hcmus-qcdt-2026" else "Quy chế 2021")
            scope_html = _scope_line(f"{cohort} · {edition_name}", question)
        lexical = (f'<div class="reading" lang="vi">{scope_html}'
                   f'<p class="empty-keywords" data-query="{escape(question, quote=True)}">'
                   'Không có từ khóa giúp xếp hạng các Điều trong phạm vi đã chọn. '
                   'Hãy thử một cụm trong quy chế, như “hoãn thi”.</p></div>')
    if weight == 1:
        if 'class="empty-keywords"' in lexical:
            return lexical, lexical, lexical_notice
        primary, primary_notice = _method_results(
            index, baseline, citations, scores, method="BM25", method_weight=1, id_prefix="primary-bm25", **options
        )
        return primary, lexical, primary_notice
    ranked, _ = index.rank(scores, "dense" if weight is None else "hybrid", weight=weight or 0)
    primary, primary_notice = _method_results(index, ranked, citations, scores, method=_rank_method(weight),
                                              method_weight=weight, **options)
    return primary, lexical, primary_notice if primary else "Chưa có văn bản của khóa đã chọn trong chỉ mục."


def _d1_source_windows(siblings, article_id="") -> tuple[list[str], bool]:
    """Only fill spacing between windows if the result matches the pinned context ID."""
    pieces = []
    for row in sorted(siblings, key=lambda item: item["char_start"]):
        start, end, value = row["char_start"], row["char_end"], row["text"]
        if pieces:
            left, right, previous = pieces[-1]
            overlap = min(right, end) - start
            if (left <= start <= right and len(value) == end - start and len(previous) == right - left
                    and previous[start - left:start - left + overlap] == value[:overlap]):
                pieces[-1] = left, max(right, end), previous + value[overlap:]
                continue
        pieces.append((start, end, value))
    values = [value for _, _, value in pieces]
    if pieces and pieces[0][0] == 0 and all(len(value) == end - start for start, end, value in pieces):
        gaps = [current[0] - previous[1] for previous, current in zip(pieces, pieces[1:])]
        if all(0 <= gap <= 100 for gap in gaps):
            for spacing in ("\n", " ", "\r\n"):
                if any(gap % len(spacing) for gap in gaps):
                    continue
                candidate = values[0] + "".join(spacing * (gap // len(spacing)) + value
                                               for gap, value in zip(gaps, values[1:]))
                if sha256(candidate.encode("utf-8")).hexdigest() == article_id:
                    return [candidate], True
    return values, False


def _d1_clause_text(chunk: dict, source_text: str) -> tuple[str, bool]:
    start, end = chunk["char_start"], chunk["char_end"]
    if 0 <= start < end and source_text[start:end] == chunk["text"]:
        for left, right, number in clause_spans(source_text, _CLAUSE):
            if number == chunk["clause"] and left <= start < end <= right:
                return source_text[left:right].strip(), right < len(source_text)
    return chunk["text"], False


def _d1_result(index, item, rank, expanded, sources, scores, method,
               decision: SelectionDecision | None = None) -> tuple[str, str]:
    article_id, rank_score, chunk_id = item
    chunk = index.by_chunk[chunk_id]
    active_dec = (decision if (decision is not None
                               and decision.selected_chunk_id == chunk_id
                               and decision.original_chunk_id != chunk_id
                               and decision.original_chunk_id in index.by_chunk) else None)
    ref = _citation(chunk) if chunk["article"] is not None else "Đoạn nguồn"
    title = re.sub(r"^[:.\-–—\s]+", "", chunk["article_title"] or "").strip() or "Trích đoạn ViRHE4QA"
    heading_only = _heading_only(chunk)
    source = sources.get(article_id)
    label = "ViRHE4QA"
    doc_title = "Chưa xác định văn bản cho đoạn này."
    loc_line = ref
    provenance_note = ""
    cta_html = ""
    tech_source = ""
    if source:
        label = f'UIT · {escape(source["short"])}'
        doc_title = escape(source["document"])
        row_num = int(source["train_row"])
        archive = source_link(D1_ARCHIVE, "Bộ dữ liệu gốc ViRHE4QA")
        tech_source = (f'<p class="tech-source-note"><strong>Chi tiết nguồn dữ liệu:</strong> '
                       f'{archive} · raw_excel/train.xlsx, dòng {row_num}.</p>')
        if source["pages"]:
            first, last = source["pages"]
            span = first if first == last else f"{first}–{last}"
            archived = urlsplit(source["pdf_url"]).hostname == "web.archive.org"
            title_link = "Mở bản lưu PDF UIT" if archived else "Mở PDF UIT"
            link = source_link(f'{source["pdf_url"]}#page={first}', f"{title_link} · trang {span}")
            loc_line = f"{ref} · Trang PDF {span} (đoạn nguồn ViRHE4QA)"
            cta_html = f'<div class="citation-cta"><span class="source-open-link">{link}{_SVG_EXT}</span></div>'
            if archived:
                provenance_note = (f'<span class="citation-provenance-note">Liên kết qua Internet Archive · '
                                   f'Nếu bản lưu chưa mở được, xem dòng {row_num} trong mục Chi tiết nguồn bên dưới.</span>')
        else:
            loc_line = f"{ref} · Chưa đối chiếu được đúng trang PDF của UIT (dòng {row_num} ViRHE4QA)"
            cta_html = f'<div class="citation-cta"><span class="source-open-link">{archive}{_SVG_EXT}</span></div>'
    citation_strip = (
        f'<div class="citation-strip d1-citation">'
        f'<div class="citation-primary">'
        f'<span class="citation-doc">{doc_title}</span>'
        f'<span class="citation-loc">{loc_line}</span>'
        f'{provenance_note}</div>{cta_html}</div>'
    )
    siblings = [index.chunks[i] for i in index.groups[article_id]]
    context = ""
    pieces, complete = _d1_source_windows(siblings, article_id) if len(siblings) > 1 else ([], False)
    if len(siblings) > 1:
        opened = " open" if heading_only and expanded else ""
        context_label = "Xem toàn bộ đoạn nguồn" if complete else "Xem phần đoạn nguồn đã lập chỉ mục"
        coverage = ("" if complete else
                    '<p class="tech-meta-line">Các đoạn được giữ riêng vì phần giao hoặc khoảng trống chưa xác minh được.</p>')
        passages = "".join(f'<p class="d1-text">{escape(piece)}</p>' for piece in pieces)
        context = (
            f'<details class="read-more d1-source-drawer"{opened}><summary><span class="drawer-summary-left">'
            f'{_SVG_LIST} {context_label}</span>{_SVG_CHEVRON}</summary>'
            f'<div class="drawer-body"><div class="passage"><p class="passage-label">Nội dung đọc thêm</p>'
            f'{coverage}{passages}</div></div></details>'
        )
    passage_text = chunk["text"]
    evidence_note = ""
    if active_dec is not None:
        if complete:
            passage_text, bounded_clause = _d1_clause_text(chunk, pieces[0])
            if not bounded_clause:
                evidence_note = "Chưa xác minh được toàn văn Khoản ngoài phần có trong đoạn nguồn ViRHE4QA."
        else:
            evidence_note = "Chưa xác minh được toàn văn Khoản. Chỉ hiển thị đoạn đã lập chỉ mục."
    excerpt = ('<p class="d1-match heading-note-inline">Đoạn truy xuất khớp tiêu đề Điều. '
               'Cosine đo độ gần nghĩa của tiêu đề. '
               'Mở đoạn nguồn để đọc các Khoản.</p>') if heading_only else ""
    if evidence_note:
        excerpt += f'<p class="scope-guidance">{escape(evidence_note)}</p>'
    excerpt += f'<p class="d1-text">{escape(passage_text)}</p>'
    cos_val = _chunk_cosine(index, scores, chunk)
    badge = ""
    passage_label = "Đoạn được tìm thấy"
    sub_tags = []
    if active_dec is not None:
        orig_chunk = index.by_chunk[active_dec.original_chunk_id]
        orig_ref = _plain_citation(orig_chunk) if orig_chunk["article"] is not None else "Đoạn nguồn"
        sel_ref = _plain_citation(chunk) if chunk["article"] is not None else "Đoạn nguồn"
        orig_cos_str = _display_score(active_dec.original_cosine, 2)
        sel_cos_str = _display_score(cos_val, 2)
        badge = _rank_badge(active_dec.badge)
        passage_label = "Đoạn ưu tiên trong cùng Điều"
        sub_tags.append(f'<span class="signal-tag">{escape(active_dec.badge)}</span>')
        metrics_grid = (
            f'<div class="metrics-grid">'
            f'<div class="metric-tile"><span class="metric-label">Phương pháp</span>'
            f'<span class="metric-val">{escape(method)}</span></div>'
            f'<div class="metric-tile"><span class="metric-label">Điểm xếp hạng Điều</span>'
            f'<span class="metric-val">{_rank_badge(method, rank_score)}</span></div>'
            f'<div class="metric-tile"><span class="metric-label">Cosine gốc / ưu tiên</span>'
            f'<span class="metric-val">{escape(f"{orig_cos_str} / {sel_cos_str}")}</span></div>'
            f'</div>'
        )
        shared_note = (f" Từ khóa trọng tâm trùng khớp: {', '.join(active_dec.shared_terms)}."
                       if active_dec.shared_terms else "")
        orig_excerpt_html = (
            '<details class="read-more original-excerpt"><summary>Xem đoạn truy xuất ban đầu</summary>'
            f'<p class="d1-text">{escape(orig_chunk["text"])}</p></details>'
        )
        technical = (
            f'{metrics_grid}'
            f'<p class="tech-meta-line"><strong>Chọn lọc căn cứ thận trọng (Guarded A2 · {escape(active_dec.rule)}):</strong> '
            f'{escape(active_dec.reason)}{escape(shared_note)} '
            f'Đoạn gốc theo {escape(method)}: {escape(orig_ref)} '
            f'(cosine {orig_cos_str}). Đoạn ưu tiên trong chỉ mục: {escape(sel_ref)} '
            f'(cosine {sel_cos_str}).</p>'
            f'{orig_excerpt_html}{tech_source}{_chunk_identifiers(orig_chunk["chunk_id"], chunk_id)}'
        )
        orig_subject = (f"tiêu đề Điều truy xuất ban đầu ({orig_ref})" if _heading_only(orig_chunk)
                        else f"đoạn truy xuất ban đầu ({orig_ref})")
        extra = (f"Cosine của đoạn ưu tiên trong chỉ mục ({sel_ref}): {sel_cos_str}. "
                 "Ngưỡng cảnh báo xét thận trọng trên giá trị nhỏ hơn giữa đoạn gốc và đoạn ưu tiên.")
        reason_html = _score_reason(active_dec.original_cosine, subject=orig_subject,
                                    keywords=method == "BM25", technical=technical, extra=extra)
    else:
        metrics_grid = (
            f'<div class="metrics-grid">'
            f'<div class="metric-tile"><span class="metric-label">Phương pháp</span>'
            f'<span class="metric-val">{escape(method)}</span></div>'
            f'<div class="metric-tile"><span class="metric-label">Điểm xếp hạng</span>'
            f'<span class="metric-val">{_rank_badge(method, rank_score)}</span></div>'
            f'<div class="metric-tile"><span class="metric-label">Cosine</span>'
            f'<span class="metric-val">{escape(_display_score(cos_val, 2))}</span></div>'
            f'</div>'
        )
        technical = f'{metrics_grid}{tech_source}{_chunk_identifiers(chunk_id, chunk_id)}'
        reason_html = _score_reason(cos_val, heading=heading_only, keywords=method == "BM25", technical=technical)
    if heading_only:
        sub_tags.append('<span class="signal-tag is-neutral">Khớp tiêu đề Điều</span>')
    active_cls = " is-active-folio" if rank == 1 else ""
    low_conf_cue = (
        '<span class="low-conf-cue">Độ khớp thấp — Nhấn để mở nội dung đối chiếu</span>'
        if (rank == 1 and not expanded) else ""
    )
    card = (
        f'<section aria-label="Kết quả {rank}" class="topic{active_cls}" data-rank="{rank}" '
        f'data-chunk="{escape(chunk_id, quote=True)}">'
        f'<details class="topic-panel"{" open" if expanded else ""}>'
        f'<summary class="topic-summary"><span class="rank" aria-label="Hạng {rank}">{rank}</span><span class="topic-label">'
        f'{badge}<span class="reference">{label} · {ref}</span>'
        f'<span role="heading" aria-level="2" class="topic-title">{escape(title)}</span>{low_conf_cue}'
        f'</span></summary><div class="topic-body">'
        f'<div class="folio-masthead-extra">{citation_strip}</div>'
        f'<div class="reading-toolbar"><div class="reading-status-line">'
        f'<span class="status-dot" aria-hidden="true"></span>'
        f'<span class="passage-label" tabindex="-1">{passage_label}</span></div></div>'
        f'<div class="folio-body"><div class="passage">{excerpt}</div></div>'
        f'<div class="folio-drawers">{context}{reason_html}</div>'
        f'</div></details></section>'
    )
    submeta = f'<div class="rail-submeta">{"".join(sub_tags)}</div>' if sub_tags else ""
    rail = (
        f'<button type="button" class="rail-card" data-rank="{rank}" '
        f'aria-current="{"true" if rank == 1 else "false"}" tabindex="{"0" if rank == 1 else "-1"}">'
        f'<div class="rail-card-top"><div class="rail-rank-group">'
        f'<span class="rank-num">{rank:02d}</span>'
        f'<span class="rail-ref">{label} · {ref}</span></div>'
        f'<span class="viewing-label">Đang xem</span></div>'
        f'<span class="rail-title">{escape(title)}</span>{submeta}</button>'
    )
    return card, rail


def _d1_panel(get_index, weight, threshold):
    import gradio as gr

    sources = _load_d1_sources()
    gr.HTML(
        '<header class="search-header">'
        '<p class="entry-eyebrow">Trường Đại học Công nghệ Thông tin · Bộ dữ liệu ViRHE4QA (D1)</p>'
        '<h1>Quy chế đào tạo UIT</h1>'
        '<p class="intro">Chọn hệ đào tạo để lọc đúng văn bản trong bộ dữ liệu ViRHE4QA. '
        'Tra cứu chung tìm trên toàn bộ bộ dữ liệu, kể cả văn bản cũ.</p></header>',
        padding=False,
    )
    with gr.Row(elem_classes="search-form"):
        track = gr.Radio(TRACKS, label="Hệ đào tạo UIT", value=None, elem_id="uit-track")
        with gr.Row(elem_id="d1-question-row", equal_height=False):
            question = gr.Textbox(label="Câu hỏi về quy chế UIT", placeholder="Nhập câu hỏi về quy chế đào tạo UIT…",
                                  lines=1, max_lines=3, scale=5, min_width=160, elem_id="d1-question")
            submit = gr.Button("Tra cứu", variant="primary", scale=0, min_width=110, elem_id="d1-submit")
    gr.HTML('<p id="d1-feedback" role="status"></p>', padding=False, container=False)
    gr.HTML(
        '<div id="d1-examples" class="search-examples"><p class="starter-heading">Câu hỏi gợi ý</p>'
        '<div class="starter-grid">'
        f'<button type="button" class="starter-card" data-example data-query="Điều kiện xét công nhận tốt nghiệp là gì?">'
        f'{_SVG_SEARCH}<span><span class="starter-q">Điều kiện xét công nhận tốt nghiệp là gì?</span>'
        '<span class="starter-meta">Hệ Chính quy → Điều 33 · Hệ Từ xa → Điều 19</span></span></button>'
        f'<button type="button" class="starter-card" data-example data-query="Hạng tốt nghiệp và cấp bằng tốt nghiệp được quy định thế nào?">'
        f'{_SVG_SEARCH}<span><span class="starter-q">Hạng tốt nghiệp và cấp bằng tốt nghiệp được quy định thế nào?</span>'
        '<span class="starter-meta">Đối chiếu xếp hạng tốt nghiệp và Quy chế Văn bằng, chứng chỉ</span></span></button>'
        '</div></div>',
        padding=False, container=False,
    )
    result = gr.HTML('<div id="d1-response"></div>', elem_id="d1-results", padding=False)

    def search(query: str, selection: str | None) -> str:
        query = query.strip()
        attrs = f'class="reading" data-query="{escape(query, quote=True)}"'
        if selection not in TRACKS:
            return '<p role="status">Chọn hệ đào tạo trước khi tra cứu.</p>'
        attrs += f' data-scope="{escape(selection, quote=True)}"'
        if not query:
            return f'<p {attrs} role="status">Nhập câu hỏi D1 để tra cứu.</p>'
        index = get_index()
        try:
            scores = next(index.score([query]))
        except ValueError as exc:
            if "input exceeds" not in str(exc):
                raise
            return f'<p {attrs} role="status">Câu hỏi vượt giới hạn đầu vào. Hãy rút gọn câu hỏi.</p>'
        ranked, _ = index.rank(scores, "dense" if weight is None else "hybrid", weight=weight or 0)
        if selection != ALL:
            ranked = [item for item in ranked if sources.get(item[0], {}).get("track") == selection]
            if not ranked:
                return f'<p {attrs} role="status">Chưa có văn bản xác định cho hệ đã chọn.</p>'
        if weight == 1:
            ranked = [item for item in ranked if item[1] != 0]
            if not ranked:
                return f'<p {attrs} role="status">Không có từ khóa khớp trong dữ liệu D1.</p>'
        raw_top = ranked[:3]
        if not raw_top:
            return f'<p {attrs} role="status">Chưa có kết quả cho phạm vi đã chọn.</p>'
        ranked, decisions = select_evidence(index, scores, raw_top, query, weight=weight)
        first_dec = decisions.get(ranked[0][0])
        cosine = _chunk_cosine(index, scores, index.by_chunk[ranked[0][2]])
        effective_cosine = min(cosine, first_dec.original_cosine) if first_dec is not None else cosine
        confident = threshold is None or effective_cosine >= threshold
        if threshold is None:
            notice = "Chưa cấu hình ngưỡng cảnh báo."
        elif not confident:
            notice = ("Độ khớp thấp ở đoạn truy xuất gốc. Hãy đối chiếu đoạn nguồn."
                      if first_dec is not None and cosine >= threshold > first_dec.original_cosine
                      else "Độ khớp thấp. Hãy đối chiếu đoạn nguồn.")
        else:
            notice = ""
        warning_cls = "match-notice"
        if first_dec is not None:
            if threshold is not None and confident:
                warning_cls = "match-notice info-notice"
            notice = (notice + " " + _a2_notice(confident)).strip()
        method = _rank_method(weight)
        built = [_d1_result(index, item, i, confident and i == 1, sources, scores, method,
                            decision=decisions.get(item[0]))
                 for i, item in enumerate(ranked, 1)]
        cards = "".join(card for card, _ in built)
        rails = "".join(rail for _, rail in built)
        warning = f'<p class="{warning_cls}" role="status">{notice}</p>' if notice else ""
        workspace = (
            f'<div class="folio-workspace" data-active-rank="1">'
            f'<aside class="folio-rail" aria-label="Danh sách kết quả UIT">'
            f'<div class="rail-header"><span>Kết quả xếp hạng</span><span>{len(ranked)} đoạn</span></div>'
            f'{rails}</aside><div class="folio-stage">{cards}</div></div>'
        )
        return (f'<div {attrs}>{_scope_line("UIT · " + selection, query)}'
                f'<div class="result-tools"><span><strong>{len(ranked)} đoạn văn bản</strong> · {method} · Nguồn ViRHE4QA</span></div>'
                f'{warning}{workspace}</div>')

    gr.on(triggers=[submit.click, question.submit], fn=search, inputs=[question, track], outputs=result,
          api_name="search_d1", trigger_mode="always_last")


def _hcmus_panel(index, weight, threshold, sources):
    import gradio as gr

    gr.HTML(
        '<header class="search-header hcmus-search-header" lang="vi">'
        '<p class="entry-eyebrow">Đại học Khoa học Tự nhiên · ĐHQG-HCM</p>'
        '<h1>Quy chế đào tạo trình độ đại học</h1>'
        '<p class="intro">Chọn khóa tuyển sinh để tìm phiên bản quy chế liên quan (2021 hoặc 2026), '
        'hoặc dùng Tra cứu chung để đối chiếu cả hai bản. '
        + source_link("https://ttpc.hcmus.edu.vn/he-thong-van-ban-quan-ly-noi-bo/",
                      "Tra văn bản khác của Trường") + '</p></header>',
        padding=False,
    )
    with gr.Row(elem_classes="search-form"):
        cohort = gr.Radio(COHORTS, label="Khóa tuyển sinh HCMUS", value=None, elem_id="hcmus-cohort")
        with gr.Row(elem_id="question-row", equal_height=False):
            question = gr.Textbox(label="Câu hỏi", placeholder="Nhập câu hỏi về quy chế đào tạo HCMUS…",
                                  lines=1, max_lines=3, scale=5, min_width=160, elem_id="question")
            submit = gr.Button("Tra cứu", variant="primary", scale=0, min_width=110, elem_id="search-button")
    gr.HTML(f'<p id="cohort-unavailable" role="status">{EARLY_COHORT_NOTICE}</p>'
            '<p id="search-feedback" role="status"></p>', padding=False, container=False)
    status = gr.HTML('<p id="search-status" role="status"></p>', padding=False, container=False)
    method = _rank_method(weight)
    main_tab = {"Hybrid": "Kết quả kết hợp (Hybrid)", "BM25": "Kết quả từ khóa (BM25)",
                "SimCSE-VN": "Kết quả gần nghĩa (SimCSE-VN)"}[method]
    with gr.Tabs(elem_id="search-results"):
        with gr.Tab(main_tab, elem_id="ranked-tab"):
            results = gr.HTML('<div id="ranked-response"></div>', padding=False)
        with gr.Tab("Từ khóa (BM25)", elem_id="keyword-tab"):
            baseline = gr.HTML('<div id="keyword-response"></div>', padding=False)

    def search(query, selection):
        if selection not in COHORTS:
            return "", "", "Chọn khóa tuyển sinh trước khi tra cứu."
        if selection == "Trước K21":
            return "", "", EARLY_COHORT_NOTICE
        edition = None
        if selection != ALL:
            edition = "hcmus-qcdt-2026" if selection == "K26 trở đi" else "hcmus-qcdt-2021"
        ranked, lexical, notice = answer(index, query, weight, threshold, edition=edition, cohort=selection, sources=sources)
        if edition == "hcmus-qcdt-2021" and ranked:
            notice = (f"{selection} · Quy chế 2021. Theo Điều 27 Quy chế 2026, Trường lựa chọn áp dụng "
                      "quy định mới có lợi hơn cho người học. " + notice).strip()
        scope = f'<div data-scope="{escape(selection, quote=True)}">'
        return (scope + ranked + "</div>" if ranked else "", scope + lexical + "</div>" if lexical else "", notice)

    samples = (
        ("Điểm trung bình tích lũy được tính thế nào?", "Công thức tính điểm trung bình, bảng xếp loại & QĐ 91"),
        ("Điều kiện xét công nhận tốt nghiệp là gì?", "Điều kiện xét tốt nghiệp theo khóa K21–K25 hoặc K26 trở đi"),
        ("Khi nào sinh viên được hoãn thi?", "Điểm I, nộp đơn và thời hạn theo quy chế"),
        ("Quy định tổ chức lớp học phần và lấy ý kiến phản hồi ở Điều 8?", "Lớp học phần, lớp sinh hoạt và công khai phản hồi"),
    )
    buttons = "".join(
        f'<button type="button" class="starter-card" data-example data-query="{escape(q, quote=True)}">'
        f'{_SVG_SEARCH}<span><span class="starter-q">{escape(q)}</span>'
        f'<span class="starter-meta">{escape(meta)}</span></span></button>'
        for q, meta in samples
    )
    explainer = (
        '<div class="scope-explainer" aria-label="Phạm vi áp dụng quy chế">'
        '<div><strong>K21 – K25</strong>Tra Quy chế 2021 (QĐ 1175) và đối chiếu bản 2026 theo Điều 27.</div>'
        '<div><strong>K26 trở đi</strong>Chỉ tra Quy chế 2026 (QĐ 3087, từ năm học 2026–2027).</div>'
        '<div><strong>Tra cứu chung</strong>Tìm đồng thời trên cả hai phiên bản 2021 và 2026.</div>'
        '</div>'
    )
    gr.HTML(f'<div id="sample-questions" class="search-examples">'
            f'<p class="starter-heading">Câu hỏi gợi ý thường gặp</p>'
            f'<div class="starter-grid">{buttons}</div>{explainer}</div>',
            padding=False, container=False)
    gr.on(triggers=[submit.click, question.submit], fn=search, inputs=[question, cohort],
          outputs=[results, baseline, status], api_name="search", trigger_mode="always_last")


def create_demo(index, weight=None, threshold=None, *, get_d1_index=None, library=None, sources=None,
                report_link=""):
    import gradio as gr

    # Load the local sheet verbatim. Gradio's component scoping rewrites selectors
    # inside :is() and cannot reach the outer mobile page padding.
    styles = ["search.css", "selectors.css"]
    scripts = ["search.js"]
    if get_d1_index is not None or library is not None:
        styles.append("d1.css")
    if library is not None:
        if __package__:
            from .document_library import document_library_panel
        else:
            from document_library import document_library_panel

        styles.append("library.css")
        scripts.append("library.js")
    styles.append("academic.css")
    scripts.append("academic.js")
    stylesheet = "\n".join(Path(__file__).with_name(name).read_text(encoding="utf-8") for name in styles)
    callbacks = [Path(__file__).with_name(name).read_text(encoding="utf-8") for name in scripts]
    interaction = "() => { " + "\n".join(f"({callback})();" for callback in callbacks) + " }"
    settings = json.dumps({"weight": weight, "threshold": threshold}, allow_nan=False)
    theme_boot = (
        '<script>(()=>{const k="unisearch_theme_v1";let s=null;'
        'try{s=localStorage.getItem(k)}catch{}'
        'const d=s==="dark"||(s!=="light"&&window.matchMedia&&window.matchMedia("(prefers-color-scheme: dark)").matches);'
        'document.documentElement.dataset.theme=d?"dark":"light";'
        'document.documentElement.classList.toggle("dark",d);'
        '})();</script>'
    )
    head = f'{theme_boot}<style>{stylesheet}</style><script id="retrieval-settings" type="application/json">{settings}</script>'
    header_html = (
        '<a href="#main-workspace" class="skip-link">Bỏ qua tới nội dung chính</a>'
        '<header class="app-brand">'
        '<div class="brand-group">'
        f'<div class="brand-mark">{_SVG_BRAND}</div>'
        '<div class="brand-text">'
        '<strong>UniSearch-SimCSE</strong>'
        '<span class="brand-divider" aria-hidden="true"></span>'
        '<span class="brand-tagline">Tra cứu quy chế học vụ</span>'
        f'</div></div>{navigation()}'
        '<div class="header-actions">'
        '<a class="header-link" href="https://ttpc.hcmus.edu.vn/he-thong-van-ban-quan-ly-noi-bo/" '
        f'target="_blank" rel="noopener noreferrer">Văn bản Trường {_SVG_EXT}</a>'
        '<button type="button" id="theme-toggle" class="theme-toggle" aria-pressed="false" '
        f'aria-label="Chuyển giao diện Sáng hoặc Tối">{_SVG_MOON}{_SVG_SUN}<span id="theme-label">Tối</span></button>'
        '</div></header>'
        '<div id="folio-live-announcer" class="sr-only" role="status" aria-live="polite"></div>'
    )
    with gr.Blocks(title="UniSearch-SimCSE – Tra cứu quy chế đào tạo", theme=gr.themes.Base(), head=head,
                   js=interaction, analytics_enabled=False) as demo:
        with gr.Column(elem_id="regulations"):
            gr.HTML(header_html, padding=False, container=False)
            with gr.Column(elem_id="main-workspace"):
                with gr.Column(elem_id="tra-cuu"):
                    if get_d1_index is None and library is None:
                        _hcmus_panel(index, weight, threshold, sources)
                    else:
                        with gr.Tabs(selected="hcmus", elem_id="source-tabs"):
                            with gr.Tab("HCMUS", id="hcmus"):
                                _hcmus_panel(index, weight, threshold, sources)
                            if get_d1_index is not None:
                                with gr.Tab("Quy chế UIT (ViRHE4QA)", id="d1", render_children=True):
                                    _d1_panel(get_d1_index, weight, threshold)
                            if library is not None:
                                with gr.Tab("Tài liệu của tôi", id="library", elem_id="library-tab", render_children=True):
                                    document_library_panel(demo, library, weight if weight is not None else 0.6)
                gr.HTML(academic_content(report_link=report_link), elem_id="academic-content",
                        padding=False, container=False)
    return demo


def _load_d1_chunks(path, count_tokens):
    required = {"chunk_id", "article_id", "article", "article_title", "clause", "text", "char_start", "char_end"}
    chunks = []
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict) or row.get("doc_id") != "virhe4qa" or not required.issubset(row):
                raise ValueError("Expected ViRHE4QA source records or chunks")
            if row["chunk_id"] == f"{row['article_id']}:source":
                chunks.extend(article_chunks(row, count_tokens))
            else:
                chunks.append(row)
    if not chunks:
        raise ValueError("Empty ViRHE4QA corpus")
    return chunks


_INDEX_CACHE_VERSION = 2


def _safe_pkg_version(name: str) -> str:
    try:
        return package_version(name)
    except PackageNotFoundError:
        return ""


def _source_file_sha256(obj) -> str:
    try:
        src = inspect.getsourcefile(obj)
        if src and Path(src).is_file():
            return sha256(Path(src).read_bytes()).hexdigest()
    except (OSError, TypeError):
        pass
    return ""


def _encoder_fingerprint(encoder, tokenize=None) -> dict:
    """Capture encoder, tokenizer and preprocessing code identity so logic edits invalidate cache."""
    tok_id = "default"
    if tokenize is not None:
        tok_id = f"{getattr(tokenize, '__module__', '')}.{getattr(tokenize, '__qualname__', repr(tokenize))}"
    return {
        "class": f"{type(encoder).__module__}.{type(encoder).__qualname__}",
        "encoder_class_sha256": _source_file_sha256(type(encoder)),
        "encoders_module_sha256": _source_file_sha256(SimCSEEncoder),
        "preprocess_module_sha256": _source_file_sha256(retrieval_preprocess),
        "model_id": MODEL_ID,
        "revision": REVISION,
        "max_length": getattr(encoder, "max_length", MAX_LENGTH),
        "tokenize": tok_id,
    }


def _cache_checksum(serialized: str, vectors) -> str:
    digest = sha256(serialized.encode("utf-8"))
    digest.update(vectors.tobytes())
    return digest.hexdigest()


def _cached_retrieval_index(chunks, encoder, *, cache_dir: Path | None, name: str,
                            snapshot: dict | None, batch_size: int = 16, tokenize=None) -> tuple[RetrievalIndex, bool]:
    """Load or build an exact RetrievalIndex using a checksum-verified local NPZ cache."""
    index_kwargs = {"tokenize": tokenize} if tokenize is not None else {}
    if cache_dir is None or not isinstance(snapshot, dict) or not hasattr(encoder, "device"):
        return RetrievalIndex(chunks, encoder, batch_size, **index_kwargs), False

    import numpy as np

    key_payload = json.dumps({
        "version": _INDEX_CACHE_VERSION,
        "name": name,
        "device": str(getattr(encoder.device, "type", encoder.device)),
        "batch_size": batch_size,
        "snapshot": sorted(snapshot.items()),
        "pyvi": _safe_pkg_version("pyvi"),
        "torch": _safe_pkg_version("torch"),
        "transformers": _safe_pkg_version("transformers"),
        "numpy": _safe_pkg_version("numpy"),
        "encoder": _encoder_fingerprint(encoder, tokenize),
        "chunks_sha256": sha256(
            json.dumps(chunks, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ).hexdigest(),
    }, sort_keys=True, separators=(",", ":"))
    cache_key = sha256(key_payload.encode("utf-8")).hexdigest()
    target = cache_dir / f"{name}-{cache_key[:16]}.npz"
    expected_ids = [chunk["chunk_id"] for chunk in chunks]
    width = getattr(getattr(getattr(encoder, "model", None), "config", None), "hidden_size",
                    getattr(encoder, "embedding_size", 768))

    if target.is_file():
        try:
            with np.load(target, allow_pickle=False) as saved:
                payload_arr = saved["payload"]
                checksum_arr = saved["checksum"]
                vectors = saved["vectors"]
                serialized = payload_arr.item() if getattr(payload_arr, "ndim", -1) == 0 else None
                checksum = checksum_arr.item() if getattr(checksum_arr, "ndim", -1) == 0 else None
            if (isinstance(serialized, str) and isinstance(checksum, str)
                    and isinstance(vectors, np.ndarray) and vectors.ndim == 2
                    and vectors.shape == (len(chunks), width) and vectors.dtype.kind == "f"
                    and np.isfinite(vectors).all()
                    and checksum == _cache_checksum(serialized, vectors)):
                meta = json.loads(serialized)
                terms = meta.get("terms") if isinstance(meta, dict) else None
                if (isinstance(meta, dict)
                        and meta.get("version") == _INDEX_CACHE_VERSION
                        and meta.get("key") == cache_key
                        and meta.get("ids") == expected_ids
                        and isinstance(terms, list) and len(terms) == len(chunks)
                        and all(isinstance(row, list) and all(isinstance(t, str) for t in row) for row in terms)):
                    return RetrievalIndex(chunks, encoder, batch_size, terms=terms, vectors=vectors, **index_kwargs), True
        except (OSError, ValueError, KeyError, TypeError, EOFError, AttributeError, zipfile.BadZipFile, zlib.error):
            pass

    index = RetrievalIndex(chunks, encoder, batch_size, **index_kwargs)
    try:
        cache_dir.mkdir(parents=True, exist_ok=True)
        serialized = json.dumps({
            "version": _INDEX_CACHE_VERSION,
            "key": cache_key,
            "ids": expected_ids,
            "terms": index.terms,
        }, ensure_ascii=False, separators=(",", ":"))
        with TemporaryDirectory(prefix=f".cache-{name}-", dir=cache_dir) as tmp:
            staged = Path(tmp) / "index.npz"
            np.savez(staged, payload=serialized, vectors=index.vectors,
                     checksum=_cache_checksum(serialized, index.vectors))
            staged.replace(target)
    except OSError:
        pass
    return index, False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument("--d1-corpus", type=Path, help="ViRHE4QA source or chunk JSONL for the D1 tab")
    parser.add_argument("--model-path", type=Path, required=True)
    parser.add_argument("--device", choices=("auto", "cuda", "cpu"), default="auto",
                        help="SimCSE encoder device (default: CUDA when available, otherwise CPU)")
    parser.add_argument("--weight", type=float)
    parser.add_argument("--threshold", type=float)
    parser.add_argument("--library-path", type=Path, default=Path("outputs/document-library"),
                        help="Local directory for imported documents and indexes")
    args = parser.parse_args()
    for value, low, name in ((args.weight, 0, "weight"), (args.threshold, -1, "threshold")):
        if value is not None and not low <= value <= 1:
            parser.error(f"{name} must be in [{low}, 1]")
    with args.corpus.open(encoding="utf-8") as stream:
        chunks = [json.loads(line) for line in stream if line.strip()]
    if len({chunk["article_id"] for chunk in chunks}) != 51 or len({chunk["topic_id"] for chunk in chunks}) != 26:
        parser.error("Expected the complete HCMUS corpus with 51 articles and 26 topics")

    d1_path = args.d1_corpus or next((path for path in (
        Path("outputs/d1-test/inputs/corpus.jsonl"), Path("data/processed/d1/dense/corpus.jsonl"),
        Path("data/processed/d1/corpus.jsonl")
    ) if path.is_file()), None)

    import torch
    from simcse_lab.retrieval.library import MAX_BYTES, DocumentLibrary
    if __package__:
        from .document_library import library_pdf_route
    else:
        from document_library import library_pdf_route

    device = args.device
    if device != "cpu":
        if torch.cuda.is_available():
            device = "cuda"
        elif device == "cuda":
            parser.error("CUDA is unavailable. Run python -c \"import torch; print(torch.cuda.is_available())\" "
                         "with the demo's Python and check the PyTorch CUDA installation and NVIDIA driver.")
        else:
            device = "cpu"

    if device == "cuda":
        print(f"SimCSE encoder: CUDA ({torch.cuda.get_device_name()})", flush=True)
    elif args.device == "auto":
        print("SimCSE encoder: CPU (CUDA unavailable in this Python environment)", flush=True)
    else:
        print("SimCSE encoder: CPU", flush=True)

    torch.set_num_threads(4)
    snapshot = verify_snapshot(args.model_path)
    encoder = SimCSEEncoder(str(args.model_path), device)
    try:
        d1_chunks = _load_d1_chunks(d1_path, encoder.count_tokens) if d1_path is not None else []
    except (OSError, ValueError) as exc:
        parser.error(f"Cannot load D1 corpus {d1_path}: {exc}")
    cache_dir = args.library_path.resolve() / ".index-cache"
    t0 = time.perf_counter()
    index, hcmus_cached = _cached_retrieval_index(
        chunks, encoder, cache_dir=cache_dir, name="hcmus", snapshot=snapshot,
    )
    print(f"HCMUS index ready ({len(chunks)} chunks, {'cached' if hcmus_cached else 'built'} "
          f"in {time.perf_counter() - t0:.2f}s)", flush=True)

    def _prepare_d1():
        started = time.perf_counter()
        built, cached = _cached_retrieval_index(
            d1_chunks, encoder, cache_dir=cache_dir, name="d1", snapshot=snapshot,
        )
        print(f"ViRHE4QA (D1) index ready ({len(d1_chunks)} chunks, {'cached' if cached else 'built'} "
              f"in {time.perf_counter() - started:.2f}s)", flush=True)
        return built

    with ThreadPoolExecutor(max_workers=1) as worker:
        # Serve HCMUS while the second corpus is being loaded or encoded.
        d1 = worker.submit(_prepare_d1) if d1_chunks else None
        library = DocumentLibrary(args.library_path, encoder)
        project_root = Path(__file__).resolve().parents[1]
        sources = load_article_sources(project_root, {chunk["doc_id"] for chunk in chunks if "doc_id" in chunk})
        report = project_root / "docs/report/build/main.pdf"
        routes = [library_pdf_route(library)]
        report_available = report.is_file()
        if report_available:
            from starlette.responses import Response
            from starlette.routing import Route

            def open_report(_request):
                return Response(report.read_bytes(), media_type="application/pdf")

            routes.append(Route("/academic-report.pdf", open_report))
        demo = create_demo(index, args.weight, args.threshold, get_d1_index=d1.result if d1 else None,
                           library=library, sources=sources, report_link="./academic-report.pdf" if report_available else "")
        demo.launch(server_name="127.0.0.1", share=False, max_file_size=MAX_BYTES,
                    app_kwargs={"routes": routes})


if __name__ == "__main__":
    main()
