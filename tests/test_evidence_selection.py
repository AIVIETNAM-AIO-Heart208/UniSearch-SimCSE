"""Unit and renderer-transparency tests for Guarded A2 (apps/evidence_selection.py)."""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from apps.app import _d1_result, _edition_body, answer, render_groups
from apps.document_library import render_matches
from apps.evidence_selection import (
    DEFAULT_CONFIG,
    SelectionConfig,
    _chunk_scores,
    _compatible_polarity,
    _statutory_list_polarity,
    is_heading_only,
    query_list_intent,
    select_evidence,
)
from simcse_lab.regulation_excerpts import load_article_sources
from simcse_lab.retrieval.hcmus import prepare_corpus
from simcse_lab.retrieval.search import RetrievalIndex


class StaticEncoder:
    embedding_size = 2

    def __init__(self, vectors: dict[str, list[float]]):
        self.vectors = vectors

    def encode(self, texts, batch_size=16):
        rows = []
        for t in texts:
            low = t.casefold()
            vec = next((v for k, v in self.vectors.items() if k.casefold() in low), [1.0, 0.0])
            rows.append(vec)
        return np.asarray(rows, dtype=np.float32)


def _chunk(cid: str, article: int | None, clause: int | None, text: str, *,
           doc_id: str = "hcmus-qcdt-2026", title: str = "Xử lý học vụ", use_lib_title: bool = False) -> dict:
    article_id = f"{doc_id}:dieu-{article}" if article is not None else f"{doc_id}:plain"
    row = {
        "chunk_id": cid,
        "doc_id": doc_id,
        "article_id": article_id,
        "topic_id": f"T{article or 0:02d}",
        "article": article,
        "clause": clause,
        "clause_id": f"{article_id}:khoan-{clause}" if clause is not None else None,
        "text": text,
        "char_start": 0,
        "char_end": len(text),
        "title": title if use_lib_title else "Quy chế đào tạo",
        "so_hieu": "3087/QĐ-KHTN",
        "ngay_ban_hanh": "2026-09-29",
        "hieu_luc": "Áp dụng từ K26",
        "nguyen_van": False,
        "source_url": "https://example.org/qd.pdf",
    }
    if not use_lib_title:
        row["article_title"] = title
    else:
        row.pop("doc_id")
        row["page"] = 1
        row["line_start"] = 1
        row["line_end"] = 4
    return row


def _fake_index(chunks: list[dict]):
    groups: dict[str, list[int]] = {}
    for i, c in enumerate(chunks):
        groups.setdefault(c["article_id"], []).append(i)
    return SimpleNamespace(chunks=chunks, by_chunk={c["chunk_id"]: c for c in chunks}, groups=groups)


def test_semantic_conditions_before_outcome_outweigh_signing_clause():
    """The conditions are in the clause that lists them, regardless of the strongest chunk score."""
    title = "Công nhận hoàn thành chương trình"
    heading = _chunk("heading", 8, None, f"Điều 8. {title}", title=title)
    conditions = _chunk(
        "conditions", 8, 4,
        "4. Theo kế hoạch của trường, người học có đủ các điều kiện sau đây có thể nộp hồ sơ "
        "đề nghị xét hoàn thành chương trình:\n- Hoàn thành các học phần bắt buộc.\n- Hoàn thành nghĩa vụ học phí.",
    )
    signing = _chunk("signing", 8, 5,
                     "5. Hiệu trưởng ký quyết định công nhận hoàn thành chương trình cho người học đủ điều kiện.")
    index = _fake_index([heading, conditions, signing])
    raw = [(heading["article_id"], 0.99, "heading")]
    scores = ([12., 8., 10.], [.74, .76, .79])

    ranked, decisions = select_evidence(
        index, scores, raw, "Điều kiện xét hoàn thành chương trình là gì?", weight=0.6,
    )
    assert ranked == [(heading["article_id"], 0.99, "conditions")]
    assert decisions[heading["article_id"]].rule == "G2_statutory_list"
    assert _statutory_list_polarity(conditions["text"]) == "positive"
    assert _statutory_list_polarity(
        "3. Người học đáp ứng đủ các điều kiện sau đây, được xét chuyển chương trình: "
        "a) Đủ tín chỉ b) Còn thời hạn."
    ) == "positive"
    assert _statutory_list_polarity(
        "3. Người học đáp ứng các tiêu chuẩn sau đây thì không thể nộp hồ sơ muộn: "
        "a) Đã hết hạn b) Đã thông báo."
    ) == "negative"
    assert _statutory_list_polarity(
        "3. Để biết người học có đủ các điều kiện sau đây hay không: hỏi bộ phận phụ trách."
    ) is None


@pytest.mark.parametrize("direction", ["positive", "negative"])
def test_semantic_heading_selection_filters_opposite_hcmus_condition_list(direction):
    """Both clauses come from QĐ 1175, where admission and removal are separate lists."""
    chunks = prepare_corpus(Path.cwd(), lambda text: len(text.split()), {"hcmus-qcdt-2021"})
    article = "hcmus-qcdt-2021:dieu-22"
    heading, allowed, removed = [row for row in chunks if row["article_id"] == article][:3]
    assert [row["clause"] for row in (heading, allowed, removed)] == [None, 1, 2]
    query, correct, opposite = (
        ("Điều kiện để được học cùng lúc hai chương trình là gì?", allowed, removed)
        if direction == "positive" else
        ("Khi nào sinh viên bị loại khỏi danh sách học cùng lúc hai chương trình?", removed, allowed)
    )
    raw = [(article, 0.97, heading["chunk_id"])]
    scores = ([13., 11., 8.], [.82, .80, .77])
    ranked, decisions = select_evidence(_fake_index([heading, opposite, correct]), scores, raw, query, weight=0.6)
    assert ranked == [(article, 0.97, correct["chunk_id"])]
    assert decisions[article].original_chunk_id == heading["chunk_id"]

    ranked, decisions = select_evidence(_fake_index([heading, opposite]), ([13., 11.], [.82, .80]),
                                        raw, query, weight=0.6)
    assert (ranked, decisions) == (raw, {})


def test_semantic_polarity_distinguishes_neutral_query_mixed_and_unknown_leads():
    unknown = "1. Căn cứ được ghi nhận trong các trường hợp sau: a) Đủ hồ sơ b) Đúng kỳ."
    mixed = (
        "1. Sinh viên được xét chuyển ngành hoặc bị loại trong các trường hợp sau: "
        "a) Hoàn thành học phần b) Không đáp ứng thời hạn."
    )
    assert query_list_intent("Điều kiện xét chuyển ngành là gì?") == "neutral"
    assert _statutory_list_polarity(unknown) == "unknown"
    assert _statutory_list_polarity(mixed) == "mixed"
    assert not _compatible_polarity("positive", "unknown")
    assert not _compatible_polarity("negative", "mixed")
    assert not _compatible_polarity("neutral", "unknown")
    assert _compatible_polarity("neutral", "positive")
    assert _compatible_polarity("neutral", "negative")
    assert query_list_intent("Khi nào sinh viên được xét chuyển ngành hoặc bị loại?") == "mixed"

    heading = _chunk("heading", 8, None, "Điều 8. Chuyển ngành", title="Chuyển ngành")
    contrary = _chunk("mixed", 8, 1, mixed)
    unclear = _chunk("unknown", 8, 2, unknown)
    raw = [(heading["article_id"], 0.98, "heading")]
    for q in ("Điều kiện để được xét chuyển ngành là gì?", "Điều kiện xét chuyển ngành là gì?"):
        ranked, decisions = select_evidence(_fake_index([heading, contrary, unclear]),
                                            ([12., 11., 9.], [.82, .81, .79]), raw, q, weight=0.6)
        assert (ranked, decisions) == (raw, {})


def test_semantic_signed_yes_no_heading_prefers_rule_to_administrative_decision():
    title = "Thu hồi, hủy bỏ văn bằng"
    heading = _chunk("heading", 8, None, f"Điều 8. {title}", title=title)
    rule = _chunk("rule", 8, 1, "1. Văn bằng bị thu hồi trong các trường hợp sau đây:\n"
                  "a) Có gian lận.\nb) Cấp sai thẩm quyền.")
    authority = _chunk("authority", 8, 2, "2. Hiệu trưởng ra quyết định thu hồi văn bằng và gửi người bị thu hồi.")
    index = _fake_index([heading, rule, authority])
    raw = [(heading["article_id"], 0.99, "heading")]
    scores = ([12., 8., 11.], [.78, .76, .77])
    ranked, decisions = select_evidence(index, scores, raw, "Văn bằng có bị hủy bỏ không?", weight=0.6)
    assert ranked == [(heading["article_id"], 0.99, "rule")]
    assert decisions[heading["article_id"]].polarity == "negative"


def test_hcmus_prioritized_clause_includes_full_verified_text_and_page_range():
    # QĐ 1175 Art. 3 cl. 1 spans two PDF pages and several index windows.
    corpus = prepare_corpus(Path.cwd(), lambda text: len(text.split()) * 2, {"hcmus-qcdt-2021"})
    article = "hcmus-qcdt-2021:dieu-3"
    siblings = [row for row in corpus if row["article_id"] == article]
    chosen = next(row for row in siblings if row["clause"] == 1)
    assert "Học phần tự chọn định hướng" not in chosen["text"]
    sources = load_article_sources(Path.cwd(), {"hcmus-qcdt-2021"})
    html = _edition_body(chosen, _fake_index(siblings), sources=sources, include_toc=False,
                         selection_label="Đoạn ưu tiên trong cùng Điều")
    assert "Học phần tự chọn định hướng" in html
    assert "Trang PDF 2–3" in html
    assert "#page=2" in html
    assert "2. Đề cương chi tiết học phần" not in html

    partial = _edition_body(chosen, _fake_index(siblings), include_toc=False,
                            selection_label="Đoạn ưu tiên trong cùng Điều")
    assert "Chưa xác minh được toàn văn Khoản" in partial


def test_uit_prioritized_clause_shows_verified_continuation_or_marks_coverage():
    title = "Xét chuyển ngành"
    heading = f"Điều 8. {title}"
    lead = "1. Sinh viên được xét chuyển ngành khi có đủ các điều kiện sau:\na) Đã học hai học kỳ."
    tail = "b) Không bị đình chỉ học tập, trừ trường hợp đã hết thời hạn 06 tháng."
    following = "2. Hội đồng có thẩm quyền xử lý hồ sơ."
    context = "\n".join((heading, lead, tail, following))
    article = sha256(context.encode()).hexdigest()
    chunks = []
    for cid, number, text in (("heading", None, heading), ("lead", 1, lead),
                              ("tail", 1, tail), ("following", 2, following)):
        start = context.index(text)
        chunks.append(dict(_chunk(cid, 8, number, text, title=title), article_id=article,
                           char_start=start, char_end=start + len(text)))
    raw = [(article, 0.99, "heading")]
    scores = ([12., 11., 1., 2.], [.83, .8, .66, .71])
    index = _fake_index(chunks)
    ranked, decisions = select_evidence(index, scores, raw, "Quy định xét chuyển ngành là gì?", weight=0.6)
    assert ranked == [(article, 0.99, "lead")]
    html, _ = _d1_result(index, ranked[0], 1, True, {}, scores, "Hybrid", decisions[article])
    primary = html.split('<div class="folio-body">', 1)[1].split('<div class="folio-drawers">', 1)[0]
    assert tail in primary and following not in primary
    assert "Chưa xác minh được toàn văn Khoản" not in primary

    partial, _ = _d1_result(_fake_index(chunks[:2]), ranked[0], 1, True, {}, scores, "Hybrid", decisions[article])
    primary = partial.split('<div class="folio-body">', 1)[1].split('<div class="folio-drawers">', 1)[0]
    assert lead in primary and tail not in primary
    assert "Chưa xác minh được toàn văn Khoản" in primary


def test_is_heading_only_preserves_substantive_unnumbered_chunks():
    assert is_heading_only(_chunk("h1", 23, None, "### Điều 23. Học cùng lúc hai chương trình",
                                  title="Học cùng lúc hai chương trình"))
    assert is_heading_only(_chunk("h2", 22, None, "Điều 22. Học cùng lúc hai chương trình",
                                  title="Học cùng lúc hai chương trình", use_lib_title=True))
    assert not is_heading_only(_chunk(
        "p1", 17, None,
        "Điều 17. Xử lý học vụ Hằng năm, Trường tiến hành xử lý học vụ 01 đợt vào tháng 12.",
        title="Xử lý học vụ",
    ))
    assert not is_heading_only(_chunk(
        "p2", 25, None,
        "### Điều 25. Xử lý vi phạm\n\nCăn cứ tính chất, mức độ hành vi, Trường quy định chi tiết như sau:",
        title="Xử lý vi phạm",
    ))
    assert not is_heading_only(_chunk("p3", None, None, "Thông báo lịch đăng ký học phần.", title=""))
    assert not is_heading_only(_chunk("p4", 1, 1, "Điều 1. Xử lý học vụ", title="Xử lý học vụ"))


def test_query_list_intent_guards_qualifiers_ambiguity_and_polarity():
    assert query_list_intent("Điều kiện để được xét chuyển ngành là gì?") == "positive"
    assert query_list_intent("Điều kiện xét chuyển ngành là gì?") == "neutral"
    assert query_list_intent("Trường hợp nào sinh viên bị buộc thôi học?") == "negative"
    assert query_list_intent("Khi nào sinh viên bị loại khỏi danh sách học hai chương trình?") == "negative"
    # Ambiguous ultra-short queries rejected
    assert query_list_intent("điều kiện") is None
    assert query_list_intent("tốt nghiệp") is None
    assert query_list_intent("buộc thôi học") is None
    # Non-list qualifiers rejected
    for blocked in (
        "Thủ tục nộp hồ sơ xét chuyển trường như thế nào?",
        "Ai có thẩm quyền ký quyết định công nhận?",
        "Hạng tốt nghiệp loại giỏi cần điểm trung bình bao nhiêu?",
        "Bị hạ bậc xếp loại trong trường hợp nào?",
        "Thời hạn tối đa được phép học là bao lâu?",
        "Lệ phí cấp bản sao bằng là bao nhiêu tiền?",
        "Sinh viên bị mất bằng có được cấp lại không?",
        "Sinh viên đang bị kỷ luật có được xét chuyển trường không?",
        "Trừ trường hợp nào sinh viên không được hoàn phí?",
        "Điều 17 khoản 6 quy định điều kiện gì?",
    ):
        assert query_list_intent(blocked) is None, f"Should reject: {blocked}"


def test_g1_promotes_strict_heading_only_and_guards_oos_and_substantive_preamble():
    heading = _chunk("d23:0", 23, None, "### Điều 23. Học song ngành", title="Học song ngành")
    k1 = _chunk("d23:1", 23, 1, "1. Sinh viên được đăng ký học song ngành từ học kỳ thứ ba.")
    k2 = _chunk("d23:2", 23, 2, "2. Quy định chi tiết về học phí song ngành.")
    idx = _fake_index([heading, k1, k2])
    raw = [("hcmus-qcdt-2026:dieu-23", 0.91, "d23:0")]
    # Confident match -> promotes to highest raw-scoring numbered clause, keeping article rank/score
    scores_hi = ([10.0, 6.0, 5.0], [0.76, 0.74, 0.65])
    upd, decs = select_evidence(idx, scores_hi, raw, "Quy định học song ngành của trường là gì?", weight=0.6)
    assert upd == [("hcmus-qcdt-2026:dieu-23", 0.91, "d23:1")]
    assert decs["hcmus-qcdt-2026:dieu-23"].rule == "G1_heading_only"
    # Below min_cos (OOS / uncertain) -> keeps raw heading untouched
    scores_low = ([10.0, 6.0, 5.0], [0.57, 0.58, 0.50])
    upd_low, decs_low = select_evidence(idx, scores_low, raw, "Lệ phí gửi xe học song ngành là bao nhiêu?", weight=0.6)
    assert upd_low == raw and decs_low == {}
    # Explicit clause ref -> keeps raw untouched
    upd_ref, decs_ref = select_evidence(idx, scores_hi, raw, "Điều 23 khoản 2 học song ngành quy định gì?", weight=0.6)
    assert upd_ref == raw and decs_ref == {}
    # Ultra-short ambiguous query -> keeps raw untouched
    upd_short, decs_short = select_evidence(idx, scores_hi, raw, "song ngành", weight=0.6)
    assert upd_short == raw and decs_short == {}
    # Substantive clause=None preamble -> NEVER promoted
    preamble = _chunk("d25:0", 25, None, "### Điều 25. Học song ngành\nMỗi năm trường mở 02 đợt.", title="Học song ngành")
    raw_p = [("hcmus-qcdt-2026:dieu-25", 0.91, "d25:0")]
    k1_p = dict(k1, article=25, article_id="hcmus-qcdt-2026:dieu-25")
    idx_p = _fake_index([preamble, k1_p])
    upd_p, decs_p = select_evidence(idx_p, ([10.0, 6.0], [0.78, 0.76]), raw_p, "Quy định học song ngành của trường là gì?", weight=0.6)
    assert upd_p == raw_p and decs_p == {}


def test_g2_requires_secondary_origin_polarity_match_and_preserves_existing_list():
    pos_list = _chunk(
        "d22:1", 22, 1,
        "1. Sinh viên được xét học song bằng khi sinh viên có đủ các điều kiện sau:\n"
        "a) Hoàn tất ít nhất hai học kỳ.\nb) Điểm trung bình tích lũy từ 7.0 trở lên.",
        title="Học song bằng",
    )
    neg_list = _chunk(
        "d22:2", 22, 2,
        "2. Sinh viên sẽ bị loại khỏi danh sách học song bằng nếu thuộc các trường hợp sau:\n"
        "a) Điểm trung bình dưới 5.0.\nb) Tích lũy dưới 15 tín chỉ.",
        title="Học song bằng",
    )
    secondary = _chunk(
        "d22:3", 22, 3,
        "3. Thời gian tối đa được phép học song bằng là 6 năm.",
        title="Học song bằng",
    )
    prefix_list = _chunk(
        "d22:4", 22, 4,
        "4. Điều kiện để sinh viên được xét cấp bằng ngành hai:\n"
        "a) Đã hoàn tất ngành một.\nb) Đủ điều kiện xét ngành hai.",
        title="Học song bằng",
    )
    substantive_rule = _chunk(
        "d22:5", 22, 5,
        "5. Sinh viên học song bằng được miễn các môn trùng nội dung giữa hai chương trình.",
        title="Học song bằng",
    )
    idx = _fake_index([pos_list, neg_list, secondary, prefix_list, substantive_rule])
    raw_sec = [("hcmus-qcdt-2026:dieu-22", 0.95, "d22:3")]
    scores = ([7.0, 7.0, 12.0, 5.0, 4.0], [0.78, 0.77, 0.72, 0.65, 0.60])

    # Positive query picks positive list (not negative list)
    upd_pos, dec_pos = select_evidence(idx, scores, raw_sec, "Điều kiện để sinh viên được học song bằng là gì?", weight=0.6)
    assert upd_pos == [("hcmus-qcdt-2026:dieu-22", 0.95, "d22:1")]
    assert dec_pos["hcmus-qcdt-2026:dieu-22"].rule == "G2_statutory_list"
    assert dec_pos["hcmus-qcdt-2026:dieu-22"].polarity == "positive"

    # Negative query picks negative list (not positive list)
    upd_neg, dec_neg = select_evidence(idx, scores, raw_sec, "Trường hợp nào sinh viên bị loại khỏi danh sách học song bằng?", weight=0.6)
    assert upd_neg == [("hcmus-qcdt-2026:dieu-22", 0.95, "d22:2")]
    assert dec_neg["hcmus-qcdt-2026:dieu-22"].polarity == "negative"

    # Existing prefix-style statutory list ("4. Điều kiện để ...:") is NEVER overwritten
    raw_prefix = [("hcmus-qcdt-2026:dieu-22", 0.95, "d22:4")]
    upd_pre, dec_pre = select_evidence(idx, scores, raw_prefix, "Điều kiện để sinh viên được xét cấp bằng ngành hai?", weight=0.6)
    assert upd_pre == raw_prefix and dec_pre == {}

    # Substantive non-secondary declarative rule is NOT overwritten solely because sibling has bullets
    raw_sub = [("hcmus-qcdt-2026:dieu-22", 0.95, "d22:5")]
    upd_sub, dec_sub = select_evidence(idx, scores, raw_sub, "Điều kiện miễn môn trùng khi học song bằng là gì?", weight=0.6)
    assert upd_sub == raw_sub and dec_sub == {}

    # Conflicting polarity only -> rejected
    idx_neg_only = _fake_index([neg_list, secondary])
    upd_conf, dec_conf = select_evidence(
        idx_neg_only, ([7.0, 12.0], [0.77, 0.72]), raw_sec,
        "Điều kiện để sinh viên được học song bằng là gì?", weight=0.6,
    )
    assert upd_conf == raw_sec and dec_conf == {}


def test_g2_enforces_cos_margin_focus_coverage_enum_count_and_bm25_purity():
    cond_list = _chunk(
        "d16:2", 16, 2,
        "2. Sinh viên bị buộc thôi học trong các trường hợp sau:\na) Quá hạn đào tạo.\nb) Không đóng học phí.",
    )
    single_bullet = _chunk(
        "d16:5", 16, 5,
        "5. Sinh viên bị buộc thôi học trong các trường hợp sau:\na) Chỉ có một mục duy nhất.",
    )
    conseq = _chunk(
        "d16:3", 16, 3,
        "3. Sinh viên thuộc diện bị buộc thôi học sẽ bị xóa tên và thông báo chính thức.",
    )
    idx = _fake_index([cond_list, conseq])
    raw = [("hcmus-qcdt-2026:dieu-16", 1.0, "d16:3")]

    # Cosine drop exceeding cos_margin (0.85 - 0.70 = 0.15 > 0.10) -> rejected
    upd_m, dec_m = select_evidence(idx, ([8.0, 12.0], [0.70, 0.85]), raw,
                                   "Trường hợp nào sinh viên bị buộc thôi học?", weight=0.6)
    assert upd_m == raw and dec_m == {}

    # BM25 mode never promotes zero-lexical candidate even with cosine 0.99
    upd_b, dec_b = select_evidence(idx, ([0.0, 12.0], [0.99, 0.50]), raw,
                                   "Trường hợp nào sinh viên bị buộc thôi học?", weight=1.0)
    assert upd_b == raw and dec_b == {}

    # Single bullet fails min_enum_items=2
    idx_one = _fake_index([single_bullet, conseq])
    upd_1, dec_1 = select_evidence(idx_one, ([9.0, 12.0], [0.78, 0.74]), raw,
                                   "Trường hợp nào sinh viên bị buộc thôi học?", weight=0.6,
                                   config=DEFAULT_CONFIG)
    assert upd_1 == raw and dec_1 == {}

    # Focus-term coverage actually governs admission on a query with active list intent
    cov_query = "Trường hợp nào sinh viên bị buộc thôi học danh sách chính thức?"
    assert query_list_intent(cov_query) == "negative"
    conseq_cov = _chunk(
        "d16:3", 16, 3,
        "3. Sinh viên thuộc diện bị buộc thôi học sẽ bị xóa tên khỏi danh sách chính thức.",
    )
    idx_cov = _fake_index([cond_list, conseq_cov])
    upd_pass, dec_pass = select_evidence(idx_cov, ([9.0, 12.0], [0.78, 0.74]), raw,
                                         cov_query, weight=0.6,
                                         config=SelectionConfig(min_focus_coverage=0.3))
    assert upd_pass == [("hcmus-qcdt-2026:dieu-16", 1.0, "d16:2")]
    assert dec_pass["hcmus-qcdt-2026:dieu-16"].rule == "G2_statutory_list"
    upd_f, dec_f = select_evidence(idx_cov, ([9.0, 12.0], [0.78, 0.74]), raw,
                                   cov_query, weight=0.6,
                                   config=SelectionConfig(min_focus_coverage=0.5))
    assert upd_f == raw and dec_f == {}


def test_renderers_distinguish_original_vs_guarded_a2_and_keep_conservative_warning():
    cond = _chunk(
        "hcmus-qcdt-2026:dieu-16:0002", 16, 2,
        "2. Sinh viên bị buộc thôi học trong các trường hợp sau:\na) Quá thời hạn.\nb) Bỏ học hai kỳ.",
    )
    conseq = _chunk(
        "hcmus-qcdt-2026:dieu-16:0003", 16, 3,
        "3. Trong trường hợp nào sinh viên bị buộc thôi học sẽ bị xóa tên khỏi danh sách.",
    )
    filler = _chunk("hcmus-qcdt-2026:dieu-99:0001", 99, 1, "1. Quy định chung về cơ sở vật chất thư viện phòng máy.")
    filler2 = _chunk("hcmus-qcdt-2026:dieu-98:0001", 98, 1, "1. Điều khoản thi hành và hiệu lực văn bản ban hành.")
    filler3 = _chunk("hcmus-qcdt-2026:dieu-97:0001", 97, 1, "1. Trách nhiệm phối hợp của các đơn vị quản lý đào tạo.")
    q = "Trường hợp nào sinh viên bị buộc thôi học?"
    # Raw chunk cosine 0.58 (< 0.62 threshold), promoted clause cosine 0.78 (>= 0.62 threshold)
    vec_map = {
        "quá thời hạn": [0.78, float(np.sqrt(1 - 0.78 ** 2))],
        "xóa tên": [0.58, float(np.sqrt(1 - 0.58 ** 2))],
        "cơ sở vật chất": [0.1, float(np.sqrt(1 - 0.1 ** 2))],
        "điều khoản thi hành": [0.1, float(np.sqrt(1 - 0.1 ** 2))],
        "trách nhiệm phối hợp": [0.1, float(np.sqrt(1 - 0.1 ** 2))],
    }
    index = RetrievalIndex([cond, conseq, filler, filler2, filler3], StaticEncoder(vec_map), tokenize=str)
    scores = next(index.score([q]))
    raw_h, _ = index.rank(scores, "hybrid", weight=0.9)
    assert raw_h[0][2] == conseq["chunk_id"]

    # Guarded A2 promotes cond, labels original vs promoted, and stays conservatively collapsed
    primary, _, notice = answer(index, q, weight=0.9, threshold=0.62, edition="hcmus-qcdt-2026", cohort="K26 trở đi")
    assert 'data-chunk="hcmus-qcdt-2026:dieu-16:0002"' in primary
    assert "Chọn Khoản điều kiện" in primary
    assert "Guarded A2 · G2_statutory_list" in primary
    assert "Xem đoạn truy xuất ban đầu" in primary
    assert "hcmus-qcdt-2026:dieu-16:0003" in primary
    assert "Cosine gốc / ưu tiên" in primary
    assert "Độ khớp ngữ nghĩa thấp ở đoạn truy xuất gốc" in notice
    assert "Đã chọn Khoản có căn cứ trong cùng Điều" in notice
    assert "Đang mở Khoản" not in notice
    assert 'data-weak-match="true"' in primary
    assert '<details class="topic-panel" open>' not in primary

    # Opt-out flag preserves raw output verbatim
    raw_html, _, _ = answer(index, q, weight=0.9, threshold=0.62, edition="hcmus-qcdt-2026",
                            cohort="K26 trở đi", guard_evidence=False)
    assert 'data-chunk="hcmus-qcdt-2026:dieu-16:0003"' in raw_html
    assert "Guarded A2" not in raw_html

    # ViRHE4QA D1 renderer displays distinct original vs promoted excerpt & scores
    upd, decs = select_evidence(index, scores, raw_h, q, weight=0.9)
    d1_card, d1_rail = _d1_result(index, upd[0], 1, True, {}, scores, "Hybrid", decision=decs[upd[0][0]])
    assert "Chọn Khoản điều kiện" in d1_card and "Chọn Khoản điều kiện" in d1_rail
    assert "Cosine gốc / ưu tiên" in d1_card
    assert "Xem đoạn truy xuất ban đầu" in d1_card
    assert "hcmus-qcdt-2026:dieu-16:0003" in d1_card

    # Document Library renderer displays provenance drawer only when decision is present
    lib_item = {"id": "doc1", "name": "QuyChe.pdf", "suffix": ".pdf", "info": "2/2 trang có chữ"}
    lib_chunks = [
        _chunk("lib:2", 16, 2, cond["text"], use_lib_title=True),
        _chunk("lib:3", 16, 3, conseq["text"], use_lib_title=True),
        _chunk("lib:99", 99, 1, filler["text"], use_lib_title=True),
        _chunk("lib:98", 98, 1, filler2["text"], use_lib_title=True),
        _chunk("lib:97", 97, 1, filler3["text"], use_lib_title=True),
    ]
    lib_idx = RetrievalIndex(lib_chunks, StaticEncoder(vec_map), tokenize=str)
    lib_scores = next(lib_idx.score([q]))
    lib_raw, _ = lib_idx.rank(lib_scores, "hybrid", weight=0.9, k=3, scale_degenerate_excerpt_scores=True)
    lib_upd, lib_decs = select_evidence(lib_idx, lib_scores, lib_raw, q, weight=0.9, scale_degenerate=True)
    lib_html = render_matches(lib_item, lib_idx, lib_upd, "/library-pdf/doc1", decisions=lib_decs)
    assert "Chọn Khoản điều kiện" in lib_html
    assert "Vì sao mở đoạn này?" in lib_html
    assert "Xem đoạn truy xuất ban đầu" in lib_html
    assert "sẽ bị xóa tên" in lib_html
    bm25_lib_html = render_matches(lib_item, lib_idx, lib_upd, "/library-pdf/doc1", decisions=lib_decs, method="BM25")
    assert "chỉ dựa trên tín hiệu từ khóa" in bm25_lib_html
    plain_html = render_matches(lib_item, lib_idx, lib_raw, "/library-pdf/doc1")
    assert "Guarded A2" not in plain_html


def test_polarity_negations_penalty_noun_phrases_and_sentence_isolation():
    # Negated positive statutory leads must classify as negative, never neutral or positive
    for lead in (
        "2. Sinh viên không được xét tốt nghiệp trong các trường hợp sau:\na) Nợ học phí.\nb) Đang bị kỷ luật.",
        "2. Sinh viên không được dự thi kết thúc học phần nếu thuộc các trường hợp sau:\na) Vắng quá 20%.\nb) Nợ học phí.",
        "2. Sinh viên không được cấp bằng tốt nghiệp khi thuộc một trong các trường hợp sau:\na) Truy cứu.\nb) Vi phạm.",
        "2. Sinh viên không được phép bảo lưu trong các trường hợp sau:\na) Năm nhất.\nb) Cảnh báo học vụ.",
        "2. Sinh viên chưa được xét công nhận tốt nghiệp nếu thuộc các trường hợp sau:\na) Thiếu tín chỉ.\nb) Thiếu ngoại ngữ.",
        "3. Hạng tốt nghiệp của sinh viên có điểm trung bình tích lũy loại xuất sắc và giỏi sẽ bị giảm đi một mức "
        "nếu thuộc một trong các trường hợp sau:\na) Học lại quá 5%.\nb) Bị kỷ luật từ cảnh cáo trở lên.",
        "1. Nhà trường ra quyết định cho thôi học chương trình ĐH-ThS đối với người học trong các trường hợp sau:\n"
        "a) Quá hạn.\nb) Không đăng ký học phần.",
    ):
        assert _statutory_list_polarity(lead) == "negative", f"Expected negative: {lead.splitlines()[0]}"

    # Earlier unrelated negative sentence must not neutralize a positive statutory list lead sentence
    multi = (
        "2. Sinh viên bị buộc thôi học sẽ mất quyền học tập. "
        "Sau đó, sinh viên được xét tiếp nhận khi có đủ các điều kiện sau:\n"
        "a) Hết thời hạn quy định.\nb) Nộp đơn đúng hạn."
    )
    assert _statutory_list_polarity(multi) == "positive"

    # Negated query polarities
    assert query_list_intent("Những trường hợp sinh viên không đủ điều kiện xét tốt nghiệp?") == "negative"
    assert query_list_intent("Điều kiện nào sinh viên chưa được tốt nghiệp?") == "negative"

    # Cross-reference inline letters ("điểm a) và điểm b)") must not qualify as an enumerated list
    xref = "2. Quy định trong các trường hợp sau: áp dụng theo điểm a) và điểm b) của khoản 1 Điều này."
    assert _statutory_list_polarity(xref) is None
    # Genuine single-line inline enumeration starting at a) still passes
    inline = "2. Sinh viên được xét chuyển trường khi có đủ các điều kiện sau: a) Không bị kỷ luật b) Còn thời hạn."
    assert _statutory_list_polarity(inline) == "positive"


def test_diacritic_collision_long_yesno_grade_tier_and_avoidance_blocked():
    # "cần đặt" (book/reserve) must not collide with "cần đạt" (meet/achieve)
    assert query_list_intent("Em chuẩn bị báo cáo seminar, cần đặt mượn micro không dây của trường. Em gọi số nội bộ nào?") is None
    # Explicit "cần đạt" and diacritic-free "can dat" stay eligible when unqualified
    assert query_list_intent("Sinh viên cần đạt những yêu cầu nào để bảo lưu?") == "neutral"
    assert query_list_intent("Sinh vien can dat gi de chuyen nganh?") == "neutral"
    # Long (>45 char) yes/no question inside a single sentence is rejected (e.g. pilot-09)
    assert query_list_intent(
        "Em đang học chương trình tích hợp và tính chuyển ra. "
        "Theo quy chế 2026, em có được cung cấp đầy đủ thông tin về điều kiện chuyển ra không?"
    ) is None
    # "loại giỏi" honors tier and sanction-avoidance phrasing ("để không bị ...") are rejected
    assert query_list_intent("Điều kiện để được tốt nghiệp đại học loại giỏi là gì?") is None
    assert query_list_intent("Điều kiện để không bị buộc thôi học là gì?") is None
    assert query_list_intent("Điều kiện không bị cấm thi cuối kỳ là gì?") is None


def test_g1_bm25_purity_g2_heading_max_cos_degenerate_scale_and_boundaries():
    import unicodedata

    # NFD Unicode and dash separators accepted by is_heading_only
    nfd_text = unicodedata.normalize("NFD", "Điều 12 – Nghỉ học tạm thời")
    assert is_heading_only(_chunk("h-nfd", 12, None, nfd_text, title="Nghỉ học tạm thời", use_lib_title=True))

    heading = _chunk("d23:0", 23, None, "### Điều 23. Học song ngành", title="Học song ngành")
    k1 = _chunk("d23:1", 23, 1, "1. Sinh viên được đăng ký học song ngành từ học kỳ thứ ba.")
    k2 = _chunk("d23:2", 23, 2, "2. Sinh viên học song ngành nộp học phí theo tín chỉ.")
    idx = _fake_index([heading, k1, k2])
    raw = [("hcmus-qcdt-2026:dieu-23", 5.0, "d23:0")]
    # Tied BM25 scores (6.0 == 6.0): BM25 mode must NOT use dense cosine (0.10 vs 0.99) to break ties
    upd_bm25, dec_bm25 = select_evidence(idx, ([5.0, 6.0, 6.0], [0.80, 0.10, 0.99]), raw,
                                         "Quy định học song ngành của trường là gì?", weight=1.0)
    assert upd_bm25 == [("hcmus-qcdt-2026:dieu-23", 5.0, "d23:1")]
    assert dec_bm25["hcmus-qcdt-2026:dieu-23"].rule == "G1_heading_only"

    # G2 max_cos must include high-cosine heading origin so heading drop > cos_margin is rejected
    cond_low = _chunk(
        "d23:3", 23, 3,
        "3. Sinh viên được xét học song ngành khi có đủ các điều kiện sau:\na) Điểm từ 7.0.\nb) Không bị kỷ luật.",
    )
    idx_h = _fake_index([heading, cond_low])
    upd_h, dec_h = select_evidence(
        idx_h, ([10.0, 8.0], [0.90, 0.65]), [("hcmus-qcdt-2026:dieu-23", 0.90, "d23:0")],
        "Điều kiện để được học song ngành là gì?", weight=0.6,
    )
    assert upd_h == [("hcmus-qcdt-2026:dieu-23", 0.90, "d23:0")] and dec_h == {}

    # Degenerate single-article fallback scaling stays continuous rather than binarizing positive scores to 1.0
    single_scores = _chunk_scores(idx, ([5.0, 10.0, 1.0], [0.70, 0.80, 0.65]), weight=0.6, scale_degenerate=True)
    assert single_scores[1] > single_scores[0] > single_scores[2]

    # Cross-doc_id boundary prevents substituting a chunk from a different document even if grouped together
    foreign = _chunk("other:1", 23, 1, k1["text"], doc_id="hcmus-qcdt-2021")
    mixed_idx = SimpleNamespace(
        chunks=[heading, foreign],
        by_chunk={heading["chunk_id"]: heading, foreign["chunk_id"]: foreign},
        groups={heading["article_id"]: [0, 1]},
    )
    upd_x, dec_x = select_evidence(mixed_idx, ([10.0, 12.0], [0.75, 0.85]), raw,
                                   "Quy định học song ngành của trường là gì?", weight=0.6)
    assert upd_x == raw and dec_x == {}


def test_render_groups_provenance_for_alternatives_and_hidden_reasons_plus_d37_precedence():
    cond = _chunk(
        "hcmus-qcdt-2026:dieu-19:0001", 19, 1,
        "1. Sinh viên được xét và công nhận tốt nghiệp khi có đủ các điều kiện sau:\na) Tích lũy đủ.\nb) Không bị kỷ luật.",
        title="Xét và công nhận tốt nghiệp",
    )
    sec = _chunk(
        "hcmus-qcdt-2026:dieu-19:0005", 19, 5,
        "5. Quy trình, thủ tục xét và công nhận tốt nghiệp do Hội đồng xét tốt nghiệp thực hiện.",
        title="Xét và công nhận tốt nghiệp",
    )
    alt_parent = _chunk(
        "hcmus-qcdt-2021:dieu-17:0003", 17, 3,
        "3. Sinh viên được xét và công nhận tốt nghiệp khi có đủ các điều kiện sau:\na) Tích lũy đủ.\nb) Đủ ngoại ngữ.",
        doc_id="hcmus-qcdt-2021", title="Xét và công nhận tốt nghiệp",
    )
    alt_parent["topic_id"] = cond["topic_id"]
    fillers = [
        _chunk(f"hcmus-qcdt-2026:dieu-{n}:0001", n, 1, f"1. Quy định chung về cơ sở vật chất phòng số {n}.")
        for n in (91, 92, 93, 94)
    ]
    vec_map = {
        "quy trình": [0.74, float(np.sqrt(1 - 0.74 ** 2))],
        "tích lũy đủ": [0.78, float(np.sqrt(1 - 0.78 ** 2))],
        "cơ sở vật chất": [0.1, float(np.sqrt(1 - 0.1 ** 2))],
    }
    index = RetrievalIndex([cond, sec, alt_parent, *fillers], StaticEncoder(vec_map), tokenize=str)
    q = "Điều kiện xét công nhận tốt nghiệp là gì?"
    # With raw chunk forced to sec, Guarded A2 triggers when prefer_graduation=False, while D-37 overrides it when True
    scores_q = next(index.score([q]))
    _, would_guard = select_evidence(index, scores_q, [(cond["article_id"], 0.9, sec["chunk_id"])], q, weight=0.6)
    assert cond["article_id"] in would_guard
    primary, _, notice = answer(index, q, weight=0.9, threshold=0.62, edition="hcmus-qcdt-2026", cohort="K26 trở đi")
    assert "Chọn theo khóa" in primary or "ưu tiên hiển thị" in notice
    assert "Guarded A2" not in primary

    # Alternative/comparison card includes collapsible original-excerpt drawer and hides cosine when scores=None
    scores = next(index.score(["Điều kiện xét công nhận tốt bằng tốt nghiệp"]))
    raw_alt = [(cond["article_id"], 0.9, sec["chunk_id"])]
    upd_alt, decs_alt = select_evidence(index, scores, raw_alt, "Điều kiện xét công nhận tốt bằng tốt nghiệp", weight=0.6)
    assert cond["article_id"] in decs_alt and upd_alt[0][2] == cond["chunk_id"]
    html_hidden = render_groups([[(alt_parent, 0.95), (cond, 0.9)]], index, cohort="K24",
                                selection_decisions=decs_alt, scores=None, rank_leaders=None)
    assert "Xem đoạn truy xuất ban đầu" in html_hidden
    assert "Quy trình, thủ tục xét và công nhận tốt nghiệp" in html_hidden
    assert "cosine" not in html_hidden.casefold()
    # Primary card with show_reasons=False (rank_leaders=None, scores=None) still discloses Guarded A2 replacement
    html_pri_hidden = render_groups([[(cond, 0.9)]], index, cohort="K26 trở đi",
                                    selection_decisions=decs_alt, scores=None, rank_leaders=None)
    assert "Chọn Khoản điều kiện" in html_pri_hidden
    assert "Xem đoạn truy xuất ban đầu" in html_pri_hidden
    assert "cosine" not in html_pri_hidden.casefold()
