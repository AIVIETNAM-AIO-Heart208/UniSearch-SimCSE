import json
import sys
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from apps.app import (
    _asks_graduation_conditions, _graduation_citations, _load_d1_chunks, _load_d1_sources,
    answer, create_demo, render_groups,
)
from simcse_lab.retrieval.hcmus import prepare_corpus, regulation_articles
from simcse_lab.retrieval.search import RetrievalIndex


@pytest.mark.parametrize(
    "arguments, cuda_available, expected",
    [
        ([], True, "cuda"),
        ([], False, "cpu"),
        (["--device", "cpu"], True, "cpu"),
        (["--device", "cuda"], True, "cuda"),
        (["--device", "cuda"], False, None),
    ],
)
def test_cli_encoder_device(arguments, cuda_available, expected, tmp_path, monkeypatch, capsys):
    import torch
    from apps import app

    corpus = tmp_path / "corpus.jsonl"
    corpus.write_text("\n".join(
        json.dumps({"article_id": i, "topic_id": i % 26}) for i in range(51)
    ), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", [
        "app.py", "--corpus", str(corpus), "--model-path", "fixture", *arguments,
    ])
    monkeypatch.setattr(torch.cuda, "is_available", lambda: cuda_available)
    monkeypatch.setattr(torch.cuda, "get_device_name", lambda: "Test GPU")
    monkeypatch.setattr(torch, "set_num_threads", lambda _: None)
    monkeypatch.setattr(app, "verify_snapshot", lambda _: None)
    devices = []

    class EncoderSelected(Exception):
        pass

    def capture_encoder(_path, device):
        devices.append(device)
        raise EncoderSelected

    monkeypatch.setattr(app, "SimCSEEncoder", capture_encoder)
    if expected is None:
        with pytest.raises(SystemExit) as exc:
            app.main()
        assert exc.value.code == 2
        assert devices == []
        assert "CUDA is unavailable" in capsys.readouterr().err
    else:
        with pytest.raises(EncoderSelected):
            app.main()
        assert devices == [expected]
        output = capsys.readouterr().out
        assert f"SimCSE encoder: {expected.upper()}" in output
        if expected == "cuda":
            assert "Test GPU" in output
        elif not arguments:
            assert "CUDA unavailable" in output


class PassageHTML(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags, self.words, self.rows = [], [], []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        if tag == "tr":
            self.rows.append([])

    def handle_data(self, value):
        self.words.append(value)
        if self.lasttag in {"th", "td"} and self.rows:
            self.rows[-1].append(value)


@pytest.mark.parametrize("existing", ["latency.json", "demo-check.json"])
def test_benchmark_preserves_previous_outputs(existing, tmp_path, monkeypatch):
    from experiments.application import benchmark_cpu

    path = tmp_path / existing
    path.write_bytes(b"previous run")
    monkeypatch.setattr(sys, "argv", ["benchmark_cpu", "--demo", "--output", str(tmp_path / "latency.json")])
    with pytest.raises(SystemExit) as error:
        benchmark_cpu.main()
    assert error.value.code == 2
    assert path.read_bytes() == b"previous run"


class FixtureEncoder:
    def encode(self, texts, batch_size):
        return np.broadcast_to([1.0, 0.0], (len(texts), 2))


def fixture_index():
    pytest.importorskip("rank_bm25")
    chunks = []
    for article_id, doc_id, topic in [
        ("a", "hcmus-qcdt-2021", "T1"),
        ("b", "hcmus-qcdt-2026", "T1"),
        ("c", "hcmus-qcdt-2026", "T1"),
        ("d", "hcmus-qcdt-2021", "T2"),
    ]:
        for n in range(2 if article_id == "a" else 1):
            chunks.append(dict(article_id=article_id, chunk_id=f"{article_id}{n}", doc_id=doc_id,
                               article=len(chunks) + 1, article_title=article_id, clause=1,
                               topic_id=topic, title=doc_id, so_hieu=doc_id, ngay_ban_hanh="2026-09-29",
                               hieu_luc="Dữ liệu kiểm thử", text=article_id + " <fixture>",
                               nguyen_van=doc_id.endswith("2021")))
    return RetrievalIndex(chunks, FixtureEncoder(), tokenize=str)


def test_fusion_uses_all_articles_and_article_minmax_for_excerpts():
    index = fixture_index()
    scores = ([10., -6., 4., 5., 5.], [-0.1, 0.95, 0.8, 0.5, 0.5])
    ranked, cosine = index.rank(scores, "hybrid", weight=0.5, k=1)
    assert ranked == [["a", 1.0, "a0"]]
    assert cosine == -0.1
    assert index.rank(scores, "hybrid", weight=0) == index.rank(scores, "dense")
    assert index.rank(scores, "hybrid", weight=1) == index.rank(scores, "bm25")
    below_min = ([10., 2., 4., 5., 5.], scores[1])
    assert index.rank(below_min, "hybrid", weight=0.5, k=1) == ([["a", 1.0, "a1"]], 0.95)
    tied, _ = index.rank(([0.] * 5, [0.5] * 5), "hybrid")
    assert tied == [[article, 0.0, f"{article}0"] for article in "abcd"]


def test_bm25_without_query_embedding(monkeypatch):
    index = fixture_index()
    monkeypatch.setattr(index.encoder, "encode", lambda *_: pytest.fail("BM25 encoded the question"))
    ranked = index.rank_bm25("a")
    cosine = [-0.1, 0.95, 0.8, 0.5, 0.5]
    assert ranked[0][2] == "a0"
    full_ranked, confidence = index.rank((index._bm25_scores("a"), cosine), "bm25")
    assert ranked == full_ranked
    assert confidence == -0.1
    assert index.rank((index._bm25_scores("a"), cosine), "dense")[0][0][2] == "a1"


def test_app_group_order_plain_text_and_warning():
    index = fixture_index()
    assert "Nhập câu hỏi" in answer(index, " ")[2]
    rendered, baseline, status = answer(index, "a <fixture>")
    assert "Chưa cấu hình ngưỡng" in status
    assert rendered.count("<section ") == 2
    assert rendered.index("Điều 1") < rendered.index("Điều 3")
    assert "Điều 4" in rendered and "Bản ChatGPT chép từ scan" in rendered
    assert "Điểm SimCSE-VN 1,000" in rendered
    assert "&lt;fixture&gt;" in baseline
    index.vectors = index.vectors.copy()
    index.vectors[:, 0] = 0
    results, lexical, status = answer(index, "a <fixture>", weight=0.5, threshold=0.8)
    assert results and "Độ khớp ngữ nghĩa thấp đối với trích đoạn hạng đầu của Hybrid" in status
    assert 'class="topic-panel" open' not in results and 'class="topic-panel" open' not in lexical
    assert "trích đoạn hạng đầu của SimCSE-VN" in answer(index, "fixture", threshold=0.8)[2]


def test_reasons_use_the_retrieved_chunk_cosine_after_grouping(monkeypatch):
    index = fixture_index()
    scores = ([10., -6., 4., 5., 5.], [-0.10, 0.95, 0.8, 0.5, 0.5])
    monkeypatch.setattr(index, "score", lambda _: iter([scores]))
    ranked, lexical, _ = answer(index, "a", weight=0.5, edition="hcmus-qcdt-2021", cohort="K24")
    for html in (ranked, lexical):
        first = html.split("</section>", 1)[0]
        assert "Cosine của đoạn trích: -0,10." in first
        alternatives = first.split('<details class="edition">', 1)[1]
        edition = next(block for block in alternatives.split('<details class="edition">')
                       if block.startswith("<summary>Quy chế 2026 · Điều 3 · Khoản 1"))
        assert "Cosine" not in edition.split("</details>", 1)[0]
        assert "0,95" not in html
    assert "thứ tự kết quả dựa trên điểm BM25" in lexical
    assert "thứ tự kết quả dựa trên điểm BM25" not in ranked


@pytest.mark.parametrize(("weight", "badge"), [
    (None, "Điểm SimCSE-VN 0,950"),
    (0, "Điểm SimCSE-VN 0,950"),
    (0.5, "Điểm Hybrid 1,000"),
    (1, "Điểm BM25 10,000"),
])
def test_rank_score_and_primary_card_belong_to_the_same_article(monkeypatch, weight, badge):
    index = fixture_index()
    scores = ([10., -6., 4., 5., 5.], [-0.10, 0.95, 0.8, 0.5, 0.5])
    monkeypatch.setattr(index, "score", lambda _: iter([scores]))
    ranked, lexical, _ = answer(index, "a", weight=weight)
    for html, expected in ((ranked, badge), (lexical, "Điểm BM25 10,000")):
        card = html.split("</section>", 1)[0]
        header = card.split('<summary class="topic-summary">', 1)[1].split("</summary>", 1)[0]
        assert f'<span class="rank-badge">{expected}</span>' in card.split('class="read-more result-reason"', 1)[1]
        assert "Quy chế 2021" in header and "Điểm" not in header


def test_comparison_edition_does_not_raise_a_cohorts_rank_score(monkeypatch):
    index = fixture_index()
    scores = ([4., 2., 12., 1., 5.], [0.2, 0.1, 0.9, 0., 0.3])
    monkeypatch.setattr(index, "score", lambda _: iter([scores]))
    ranked, lexical, _ = answer(index, "a", weight=0.5, edition="hcmus-qcdt-2021", cohort="K24")
    # The 2026 comparison article scores 1 in Hybrid and 12 in BM25.
    assert "Điểm Hybrid 0,247" in ranked and "Điểm Hybrid 1,000" not in ranked
    assert "Điểm BM25 4,000" in lexical and "Điểm BM25 12,000" not in lexical


def test_keyword_rank_badge_uses_first_nonzero_article_even_when_negative(monkeypatch):
    index = fixture_index()
    monkeypatch.setattr(index, "score", lambda _: iter([([0., 0., -1.25, 0., -2.], [0.5] * 5)]))
    _, lexical, _ = answer(index, "a", weight=0.6)
    assert "Điểm BM25 -1,250" in lexical and "Điểm BM25 0,000" not in lexical


def test_pure_bm25_warning_uses_first_article_with_signal(monkeypatch):
    index = fixture_index()
    monkeypatch.setattr(index, "score", lambda _: iter([([0., 0., -1.25, 0., -2.], [0.99, 0.99, 0.1, 0.99, 0.1])]))
    ranked, _, notice = answer(index, "a", weight=1, threshold=0.7, cohort="Tra cứu chung")
    assert "Độ khớp ngữ nghĩa thấp" in notice and "Điều 3" in notice
    assert 'class="topic-panel" open' not in ranked


def test_hcmus_method_leader_and_warning_are_independent(monkeypatch):
    index = fixture_index()
    scores = ([10., 1., 2., 1., 3.], [0.10, 0.20, 0.90, 0.50, 0.60])
    monkeypatch.setattr(index, "score", lambda _: iter([scores]))
    ranked, lexical, _ = answer(index, "a", weight=0.25, threshold=0.80)
    assert 'data-chunk="b0"' in ranked.split("</section>", 1)[0]
    assert '<span class="reference">Quy chế 2021 · Điều 1 · Khoản 1</span>' in lexical.split('</section>', 1)[0]
    assert 'class="topic-panel" open' in ranked
    assert 'class="topic-panel" open' not in lexical
    assert "trích đoạn hạng đầu của BM25" in lexical
    assert "trích đoạn hạng đầu của BM25" not in ranked


@pytest.mark.parametrize(("cosine", "opened"), [(0.61, False), (0.62, True), (0.63, True)])
def test_hcmus_threshold_includes_equality_in_both_methods(monkeypatch, cosine, opened):
    index = fixture_index()
    monkeypatch.setattr(index, "score", lambda _: iter([([10.] + [0.] * 4, [cosine] * 5)]))
    ranked, lexical, _ = answer(index, "a", weight=0.6, threshold=0.62)
    for html in (ranked, lexical):
        assert ('class="topic-panel" open' in html) == opened
        assert ("Độ khớp ngữ nghĩa thấp" in html) != opened


def test_hcmus_toc_links_both_printed_clause_occurrences_in_source_order():
    root = Path(__file__).resolve().parents[1]
    corpus = prepare_corpus(root, lambda text: len(text.split()), {"hcmus-qcdt-2021"})
    index = RetrievalIndex(corpus, FixtureEncoder(), tokenize=str)
    from simcse_lab.regulation_excerpts import load_article_sources

    sources = load_article_sources(root, {"hcmus-qcdt-2021"})
    first_id = "hcmus-qcdt-2021:dieu-8:khoan-3:1"
    second_id = "hcmus-qcdt-2021:dieu-8:khoan-3:2"
    chunk = next(item for item in corpus if item["clause_id"] == second_id)
    html = render_groups([[(chunk, 0.7)]], index, sources=sources)
    assert "Xem các Khoản của Điều 8" in html
    assert html.index(f'data-clause="{first_id}"') < html.index(f'data-clause="{second_id}"')
    assert "Khoản 3 (lần 1)" in html and "Khoản 3 (lần 2)" in html
    assert "Về đoạn được tìm thấy" in html


def test_verified_source_drops_the_next_page_header_and_rejects_a_changed_clause_id():
    from simcse_lab.regulation_excerpts import load_article_sources, source_window

    root = Path(__file__).resolve().parents[1]
    corpus = prepare_corpus(root, lambda text: len(text.split()), {"hcmus-qcdt-2021"})
    sources = load_article_sources(root, {"hcmus-qcdt-2021"})
    chunk = next(c for c in corpus if c["article"] == 6 and c["clause"] == 3)
    source = sources[chunk["article_id"]]
    clause_id, start, end = source_window(chunk, source)
    assert clause_id == chunk["clause_id"]
    assert source.pages(start, end) == (4, 4)
    assert source_window(dict(chunk, clause_id=clause_id + ":changed"), source) is None


def test_unrecognized_layout_keeps_text_and_d1_does_not_merge_across_bad_overlap():
    from apps.app import _d1_source_windows
    from simcse_lab.regulation_excerpts import render_context

    chunk = {"article": 15, "article_title": "Điểm", "clause": 2}
    content = "Điểm trung bình   Xếp loại/hạng\nTừ 9 đến 10 Xuất sắc\nChú thích: & < 5\n$$\nA = x + y\n$$"
    html = render_context(content, chunk)
    assert "Chú thích: &amp; &lt; 5" in html and "A = x + y" in html
    assert "<math" not in html and "<table" not in html

    def window(start, text):
        return dict(char_start=start, char_end=start + len(text), text=text)

    from hashlib import sha256

    assert _d1_source_windows([window(0, "abc"), window(1, "bcde"), window(7, "xy")]) == (["abcde", "xy"], False)
    assert _d1_source_windows([window(0, "abc"), window(1, "BU")]) == (["abc", "BU"], False)
    full = "abc\nxyz"
    assert _d1_source_windows([window(0, "abc"), window(4, "xyz")],
                              sha256(full.encode()).hexdigest()) == ([full], True)


def test_d1_filters_no_signal_before_cutoff_and_confidence(monkeypatch):
    pytest.importorskip("gradio")
    index = fixture_index()
    for chunk in index.chunks:
        chunk.update(char_start=0, char_end=len(chunk["text"]))
    monkeypatch.setattr(index, "score", lambda _: iter([([0., 0., 0., 0., -1.5], [0.99] * 4 + [0.1])]))
    demo = create_demo(index, 1, 0.7, get_d1_index=lambda: index)
    search = next(event.fn for event in demo.fns.values() if event.api_name == "search_d1")
    html = search("a", "Tra cứu chung")
    assert html.count('class="topic-panel"') == 1 and "Điểm BM25 -1,500" in html
    assert "Độ khớp thấp" in html and 'class="topic-panel" open' not in html


@pytest.mark.parametrize(("question", "matches"), [
    ("Điều kiện xét công nhận tốt nghiệp là gì?", True),
    ("De duoc tot nghiep em can dap ung nhung gi?", True),
    ("Điều kiện để tốt nghiệp loại giỏi là gì?", False),
    ("Khi đủ điều kiện tốt nghiệp thì em nộp hồ sơ thế nào?", False),
    ("Ai ký quyết định công nhận tốt nghiệp cho sinh viên đủ điều kiện?", False),
    ("Điều kiện xét học bổng là gì?", False),
])
def test_general_graduation_requirements(question, matches):
    assert _asks_graduation_conditions(question) is matches


def test_graduation_citation_requires_a_unique_list_in_the_edition():
    clause = dict(doc_id="edition", article_id="article", article_title="Xét tốt nghiệp", clause=8,
                  chunk_id="list", text="8. Sinh viên được xét tốt nghiệp khi có đủ các điều kiện sau:\na) Tích lũy đủ.")
    index = SimpleNamespace(chunks=[clause], groups={"article": [0]})
    assert _graduation_citations(index) == {"article": "list"}
    index.chunks.append(dict(clause, chunk_id="other", article_id="other-article"))
    index.groups["other-article"] = [1]
    assert _graduation_citations(index) == {}


def test_only_a_prioritized_graduation_topic_gets_a_selection_badge(monkeypatch):
    index = fixture_index()
    clause = index.by_chunk["a0"]
    clause.update(article_title="Xét tốt nghiệp",
                  text="1. Sinh viên được xét tốt nghiệp khi có đủ các điều kiện sau: a) Tích lũy đủ.")
    monkeypatch.setattr(index, "score", lambda _: iter([([1., 1., 4., 3., 2.], [0.1, 0.1, 0.4, 0.3, 0.2])]))
    question = "Điều kiện xét tốt nghiệp là gì?"
    ranked, lexical, _ = answer(index, question, weight=0.6, edition=clause["doc_id"], cohort="K24")
    for html, method in ((ranked, "Hybrid"), (lexical, "BM25")):
        cards = html.split('</section>')
        headers = [card.split('<summary class="topic-summary">')[1] for card in cards[:2]]
        assert '<span class="rank-badge">Chọn theo khóa</span>' in headers[0].split("</summary>", 1)[0]
        assert f'<span class="rank-badge">Điểm {method} ' in cards[1].split('class="read-more result-reason"', 1)[1]
        assert "Chọn theo khóa" not in headers[1]
    general, _, _ = answer(index, question, weight=0.6, cohort="Tra cứu chung")
    assert '<span class="rank-badge">Chọn theo điều kiện tốt nghiệp</span>' in general
    newer, _, _ = answer(index, question, weight=0.6, edition="hcmus-qcdt-2026", cohort="K26 trở đi")
    assert "Chọn theo khóa" not in newer and "Điểm Hybrid " in newer


def test_no_keyword_signal_does_not_produce_a_ranking():
    index = fixture_index()
    question = 'unknown "term"'
    ranked, lexical, _ = answer(index, question, weight=0.6, threshold=0.7)
    assert 'class="topic-panel"' in ranked
    assert 'class="empty-keywords"' in lexical and 'class="topic-panel"' not in lexical
    assert 'data-query="unknown &quot;term&quot;"' in lexical
    assert 'data-query="unknown &quot;term&quot;"' in ranked
    assert answer(index, question, weight=1, threshold=0.7) == (lexical, lexical, "")


def test_keyword_tab_only_lists_topics_with_evidence_and_keeps_the_other_edition():
    index = fixture_index()
    _, lexical, _ = answer(index, "a", weight=0.6)
    assert lexical.count("<section ") == 1
    assert "Quy chế 2026" in lexical and "Quy chế 2021" in lexical
    assert 'data-chunk="a0"' in lexical.split("</section>", 1)[0]
    assert "Điều cùng chủ đề" in lexical
    assert "Điều 5" not in lexical


@pytest.mark.parametrize(("year", "source", "expected"), [
    (
        "2026",
        "### Điều 7. Tổ chức đăng ký học tập\n\n"
        "3. Gồm học phần học\n\n\n<!-- Trang 8/21 -->\n\nlại và học phần đã đạt. <trích đoạn>\n\n"
        "<!-- Trang 9/21 -->\n\n  a) Mức **tối đa** được quy định.\n\n<!-- Trang 10/21 -->",
        "Điều 7. Tổ chức đăng ký học tập\n\n"
        "3. Gồm học phần học lại và học phần đã đạt. <trích đoạn>\n  a) Mức tối đa được quy định.",
    ),
    (
        "2021",
        "3. Hạng tốt nghiệp của\r\n\f           15\r\n\r\nsinh viên có thể bị giảm đi một mức."
        "\r\n\f           16\r\n\r\n      a) Xét theo Điều 15.\r\n\f           17",
        "3. Hạng tốt nghiệp của sinh viên có thể bị giảm đi một mức.\n      a) Xét theo Điều 15.",
    ),
])
def test_app_removes_page_markers_from_displayed_excerpt(year, source, expected):
    chunk = next(chunk for chunk in fixture_index().by_chunk.values() if chunk["doc_id"].endswith(year))
    chunk["text"] = source
    rendered = render_groups([[(chunk, 1.0)]])
    visible = " ".join(" ".join(PassageHTML(rendered).words).split())
    assert "Trang " not in visible and "\f" not in visible and "**" not in visible
    assert " ".join(expected.split()) in visible
    assert chunk["text"] == source


def test_markdown_table_crossing_search_windows():
    chunk = next(c for c in fixture_index().chunks if c["doc_id"].endswith("2026"))
    table = ("| Điểm trung bình | Xếp loại/hạng |\n|---|---|\n"
             "| **a. Loại đạt** | |\n| Từ 9,0 đến 10 | Xuất sắc |\n"
             "| Từ 4,0 đến cận 5,0 | Yếu |")
    text = "3. Nội dung.\n\n" + table
    split = text.index("Xuất sắc")
    windows = [dict(chunk, chunk_id=f"c{i}", clause=3, clause_id="b:khoan-3",
                    char_start=start, char_end=end, text=text[start:end])
               for i, (start, end) in enumerate(((0, split), (text.index("|---"), len(text))))]
    index = RetrievalIndex(windows, FixtureEncoder(), tokenize=str)
    for window in windows:
        html = PassageHTML(render_groups([[(window, 0.8)]], index))
        assert html.tags.count("table") == 1 and html.tags.count("thead") == 1
        assert ["Từ 9,0 đến 10", "Xuất sắc"] in html.rows
        assert ["Từ 4,0 đến cận 5,0", "Yếu"] in html.rows
        assert "|---" not in " ".join(html.words)


def test_2021_grade_tables_and_formula_follow_printed_rows():
    root = Path(__file__).resolve().parents[1]
    corpus = prepare_corpus(root, lambda s: len(s.split()), {"hcmus-qcdt-2021"})
    for article, clause in ((15, 2), (11, 1), (6, 7)):
        chunk = next(c for c in corpus if c["article"] == article and c["clause"] == clause)
        shown = PassageHTML(render_groups([[(chunk, 0.5)]]))
        if article == 15:
            assert shown.tags.count("math") == 1 and shown.tags.count("table") == 2
            assert sum("đã sửa đổi theo QĐ 91/QĐ-KHTN" in word for word in shown.words) == 2
            assert ["Từ 5 đến cận 7", "Trung bình"] in shown.rows
            assert ["Từ 6 đến cận 7", "Trung bình khá"] in shown.rows
            assert shown.rows.count(["Dưới 4", "Kém"]) == 2
        elif article == 11:
            assert ["8,0 đến cận 9,0", "3,5", "A"] in shown.rows
            assert ["<3,0", "0,0", "F"] in shown.rows
        else:
            assert shown.tags.count("table") == 2
            assert any("18g00" in row[-1] for row in shown.rows)


def test_title_match_offers_opening_clause_separately():
    from simcse_lab.regulation_excerpts import ArticleSource

    base = fixture_index().chunks[0]
    title, clause = "Điều 1. Hoãn thi", "1. Nội dung của Khoản một."
    position = len(title) + 1
    heading = dict(base, article_title="Hoãn thi", text=title, clause=None, char_start=0,
                   char_end=len(title), chunk_id="title")
    opening = dict(base, text=clause, clause=1, char_start=position, char_end=position + len(clause))
    source = ArticleSource(title + "\n" + clause,
                           {None: (0, position, None), "a:khoan-1": (position, position + len(clause), 1)}, ())
    index = RetrievalIndex([opening, heading], FixtureEncoder(), tokenize=str)
    html = render_groups([[(heading, 1.)]], index, sources={"a": source})
    assert '<span class="reference">Quy chế 2021 · Điều 1</span>' in html
    assert "Khớp tiêu đề Điều." in html
    assert "Xem các Khoản của Điều 1" in html and "1. Nội dung của Khoản một." in html
    scores = ([0., 0.], [0.12, 0.81])
    html = render_groups([[(heading, 1.)]], index, scores=scores, sources={"a": source})
    assert "Cosine của tiêu đề Điều: 0,81." in html and "0,12" not in html


def test_regulation_ignores_signing_decision_and_preserves_offsets():
    signing = "\n".join(f"**Điều {i}.** Quyết định" for i in range(1, 4))
    regulation = "\n".join(f"## Điều {i}. Tên điều\n1. Nội dung" for i in range(1, 28))
    text = signing + "\n# Chương I\n" + regulation + "\nNơi nhận:\nLưu."
    articles = list(regulation_articles(text, "hcmus-qcdt-2026", 27))
    assert articles[0]["text"].startswith("## Điều 1.")
    assert text[articles[-1]["char_start"]:].startswith(articles[-1]["text"])
    assert "Nơi nhận" not in articles[-1]["text"]


def test_source_2021_matches_mapping_and_spans():
    root = Path(__file__).resolve().parents[1]
    selected = {"hcmus-qcdt-2021"}
    chunks = prepare_corpus(root, lambda text: len(text.split()), selected)
    assert len({c["article_id"] for c in chunks}) == 24
    assert len({c["chunk_id"] for c in chunks}) == len(chunks)
    assert chunks == prepare_corpus(root, lambda text: len(text.split()), selected)
    assert all("Nơi nhận" not in chunk["text"] for chunk in chunks)
    assert all("thực tập tốt nghiệp/dự án tốt nghiệp" in c["article_title"] for c in chunks if c["article"] == 10)
    assert all(bool(c["sua_doi"]) == (c["article"] == 15) for c in chunks)
    source = (root / "data/d2/Quy_che_dao_tao_2021_QD1175.txt").read_bytes().decode("utf-8")
    assert all(source[c["char_start"]:c["char_end"]] == c["text"] for c in chunks)


def test_hcmus_output_is_normalized_and_git_ignored(monkeypatch):
    root = Path(__file__).resolve().parents[1]
    monkeypatch.syspath_prepend(str(root / "experiments/external_dataset"))
    from run_retrieval import checked_corpus_output

    assert checked_corpus_output(root, Path("data/../outputs/hcmus-check")) == root / "outputs/hcmus-check"
    assert checked_corpus_output(root, root / "data/processed/hcmus-check") == root / "data/processed/hcmus-check"
    with pytest.raises(ValueError, match="Git-ignored"):
        checked_corpus_output(root, Path("data/d2/hcmus-check"))
    with pytest.raises(ValueError, match="inside"):
        checked_corpus_output(root, Path("../outside-hcmus-check"))


def test_d1_loader_accepts_sources_and_precomputed_windows(tmp_path):
    from data.prepare_virhe4qa import source_record

    path = tmp_path / "corpus.jsonl"
    source = source_record("Điều 1. Tốt nghiệp\n1. Điều kiện xét.")
    path.write_text(json.dumps(source), encoding="utf-8")
    chunks = _load_d1_chunks(path, lambda text: len(text.split()))
    assert [c["clause"] for c in chunks] == [None, 1]
    assert all(c["text"] == source["text"][c["char_start"]:c["char_end"]] for c in chunks)
    path.write_text("\n".join(json.dumps(chunk) for chunk in chunks), encoding="utf-8")
    assert _load_d1_chunks(path, lambda _: pytest.fail("unexpected tokenization")) == chunks
    path.write_text(json.dumps(dict(source, doc_id="hcmus-qcdt-2021")), encoding="utf-8")
    with pytest.raises(ValueError, match="ViRHE4QA"):
        _load_d1_chunks(path, len)


def test_d1_document_citations():
    sources = _load_d1_sources()
    assert len(sources) == 297
    assert len({source["document"] for source in sources.values()}) == 21
    assert all(len(key) == 64 and int(source["train_row"]) >= 2 for key, source in sources.items())
    regular = sources["dc17d6c33c4c33682ef624d34a32c155ccdd929b43cb7ab58a91f9f84ebaec05"]
    distance = sources["f97d7f975931894918ac75067b27d8edfb6cf14dfdc8c70048edc0a65080fefa"]
    assert "ĐẠI HỌC CHÍNH QUY" in regular["document"] and regular["pages"] == ("25", "26")
    assert "ĐÀO TẠO TỪ XA" in distance["document"]
    for source in sources.values():
        if source["pages"]:
            first, last = map(int, source["pages"])
            assert 1 <= first <= last and source["pdf_url"].startswith("https://")


def test_hcmus_demo_without_d1():
    pytest.importorskip("gradio")
    demo = create_demo(fixture_index())
    assert "search" in {event["api_name"] for event in demo.config["dependencies"]}
    assert "search_d1" not in {event["api_name"] for event in demo.config["dependencies"]}
    assert not any(c["props"].get("elem_id") == "source-tabs" for c in demo.config["components"])


def test_graduation_capture_uses_server_settings_and_rejects_other_baselines(tmp_path, monkeypatch):
    pytest.importorskip("gradio")
    from experiments.application import check_graduation_excerpts as capture

    settings = create_demo(fixture_index(), 0, None).config
    result = '<details class="topic-panel" open><span class="reference">Quy chế 2021 · Điều 17 · Khoản 3</span>'
    client = SimpleNamespace(config=settings, predict=lambda *args, **kwargs: (result, "", ""))
    monkeypatch.setattr(capture, "Client", lambda *args, **kwargs: client)
    output = tmp_path / "capture.json"
    monkeypatch.setattr(sys, "argv", ["check_graduation_excerpts", "--output", str(output)])
    capture.main()
    actual = json.loads(output.read_bytes())
    assert actual["weight"] == 0 and actual["threshold"] is None
    checked = tmp_path / "compared.json"
    actual["weight"] = 0.6
    output.write_text(json.dumps(actual), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["check_graduation_excerpts", "--output", str(checked), "--baseline", str(output)])
    with pytest.raises(SystemExit):
        capture.main()
    assert not checked.exists()


def test_gradio_local_api():
    pytest.importorskip("gradio")
    from gradio_client import Client

    pytest.importorskip("rank_bm25")
    root = Path(__file__).resolve().parents[1]
    corpus = prepare_corpus(root, lambda text: len(text.split()), {"hcmus-qcdt-2021"})
    selected = [next(chunk for chunk in corpus if chunk["article"] == number) for number in (10, 15)]
    newer = dict(selected[1], doc_id="hcmus-qcdt-2026", article_id="hcmus-qcdt-2026:dieu-16",
                 chunk_id="fixture-2026", article=16, text="Văn bản kiểm thử", nguyen_van=False, sua_doi=[])
    index = RetrievalIndex([*selected, newer], FixtureEncoder(), tokenize=str)
    source = dict(doc_id="virhe4qa", article_id="d1-source", article=None, article_title=None, clause=None)
    windows = [dict(source, chunk_id="d1:0", text="<Đoạn> đầu", char_start=0, char_end=10),
               dict(source, chunk_id="d1:1", text="đầu và cuối", char_start=7, char_end=18)]
    d1 = RetrievalIndex(windows, FixtureEncoder(), tokenize=str)
    d1.vectors = np.array([[0.32, 0.], [0.83, 0.]])
    demo = create_demo(index, get_d1_index=lambda: d1)
    try:
        _, url, _ = demo.launch(server_name="127.0.0.1", share=False, prevent_thread_lock=True, quiet=True)
        client = Client(url, verbose=False)
        assert "Chọn khóa" in client.predict("tốt nghiệp", None, api_name="/search")[2]
        missing = client.predict("tốt nghiệp", "Trước K21", api_name="/search")
        assert not any(missing[:2]) and "chưa có quy chế" in missing[2]
        assert "Chọn hệ" in client.predict("đầu", None, api_name="/search_d1")
        assert "Chưa có văn bản" in client.predict("đầu", "Từ xa", api_name="/search_d1")
        results, baseline, status = client.predict("thực tập tốt nghiệp", "Tra cứu chung", api_name="/search")
        assert results and baseline
        for html in (results, baseline):
            assert "thực tập tốt nghiệp/dự án tốt nghiệp" in html
            assert "91/QĐ-KHTN" in html and "Bản ChatGPT chép từ scan" in html
            assert "https://drive.google.com/file/d/1jNYskZmwL866hip7yL9AHlBuLOb9y1xJ/view" in html
            assert "Bị thay thế" in html
        assert "Chưa cấu hình ngưỡng" in status
        assert "Nhập câu hỏi" in client.predict("", "Tra cứu chung", api_name="/search")[2]
        d1_html = client.predict("đầu", "Tra cứu chung", api_name="/search_d1")
        assert 'data-query="đầu"' in d1_html
        assert '<span class="rank-badge">Điểm SimCSE-VN 0,830</span>' in d1_html
        assert "d1:1" in d1_html and "Cosine của đoạn trích: 0,83." in d1_html
        assert "&lt;Đoạn&gt; đầu và cuối" in d1_html and "ViRHE4QA" in d1_html
        assert "Chưa xác định văn bản" in d1_html and "train.xlsx" not in d1_html
        assert "Điều None" not in d1_html and "QĐ" not in d1_html
        assert "Nhập câu hỏi D1" in client.predict("  ", "Tra cứu chung", api_name="/search_d1")
    finally:
        demo.close()


def test_prioritized_graduation_card_keeps_original_citation_and_toc_markers(monkeypatch):
    from simcse_lab.regulation_excerpts import ArticleSource

    index = fixture_index()
    c1 = index.by_chunk["a0"]
    c2 = index.by_chunk["a1"]
    t1 = "1. Sinh viên được xét tốt nghiệp khi có đủ các điều kiện sau: a) Tích lũy đủ."
    t2 = "2. Quy trình ban hành quyết định công nhận tốt nghiệp."
    full = f"Điều 1. Xét tốt nghiệp\n{t1}\n{t2}"
    s1 = full.index(t1)
    s2 = full.index(t2)
    c1.update(article=1, article_title="Xét tốt nghiệp", clause=1, clause_id="a:khoan-1",
              text=t1, char_start=s1, char_end=s1 + len(t1))
    c2.update(article=1, article_title="Xét tốt nghiệp", clause=2, clause_id="a:khoan-2",
              text=t2, char_start=s2, char_end=s2 + len(t2))
    source = ArticleSource(
        full,
        {None: (0, s1, None), "a:khoan-1": (s1, s2, 1), "a:khoan-2": (s2, len(full), 2)},
        (),
        "hcmus-qcdt-2021",
    )
    monkeypatch.setattr(index, "score", lambda _: iter([([1., 5., 0., 0., 0.], [0.80, 0.72, 0.1, 0.1, 0.1])]))
    ranked, _, _ = answer(index, "Điều kiện xét tốt nghiệp là gì?", weight=0.6, threshold=0.62,
                          edition="hcmus-qcdt-2021", cohort="K24", sources={"a": source})
    card = ranked.split("</section>", 1)[0]
    assert 'class="match-notice info-notice"' in ranked
    assert "Khoản 1 · Có đoạn được ưu tiên" in card
    assert "Khoản 2 · Có đoạn được tìm thấy" in card
    assert "Về đoạn ưu tiên" in card
    assert "Chưa xác định được vị trí trong PDF" in card
    reason_block = card.split('class="read-more result-reason"', 1)[1]
    assert "Chữ trích từ PDF" in reason_block
    assert "Điều 1 · Khoản 2</span>" not in reason_block and "· Điều 1 · Khoản 2 của Quy chế 2021" in reason_block
    assert "Cosine của đoạn truy xuất ban đầu (Điều 1 · Khoản 2): 0,72." in reason_block
    assert "Cosine của đoạn ưu tiên dùng để xét cảnh báo (Điều 1 · Khoản 1): 0,80." in reason_block
    assert "dưới ngưỡng cảnh báo" not in reason_block
    assert reason_block.count("Xem các Khoản của Điều") == 0

    low_ranked, _, _ = answer(index, "Điều kiện xét tốt nghiệp là gì?", weight=0.6, threshold=0.85,
                              edition="hcmus-qcdt-2021", cohort="K24", sources={"a": source})
    assert 'class="match-notice"' in low_ranked
    assert "vẫn được mở dù dưới ngưỡng cảnh báo." in low_ranked


def test_bm25_empty_state_includes_sent_scope_line():
    index = fixture_index()
    _, lexical, _ = answer(index, "khongkhopxyz", weight=0.6, threshold=0.62, cohort="Tra cứu chung")
    assert '<p class="sent-query"><strong>Tra cứu chung · Quy chế 2021 và 2026</strong> · khongkhopxyz</p>' in lexical
    assert 'class="empty-keywords"' in lexical


def test_folio_split_markup_has_unique_ids_valid_aria_and_clause_sources():
    import re
    from simcse_lab.regulation_excerpts import load_article_sources

    root = Path(__file__).resolve().parents[1]
    corpus = prepare_corpus(root, lambda text: len(text.split()), {"hcmus-qcdt-2021"})
    index = RetrievalIndex(corpus, FixtureEncoder(), tokenize=str)
    sources = load_article_sources(root, {"hcmus-qcdt-2021"})
    ranked, lexical, _ = answer(index, "tổ chức lớp học phần phản hồi Điều 8", weight=0.6, threshold=0.62,
                                edition="hcmus-qcdt-2021", cohort="K24", sources=sources)
    combined = ranked + "\n" + lexical
    ids = re.findall(r'\bid="([^"]+)"', combined)
    assert len(ids) == len(set(ids)), f"Duplicate IDs found: {ids}"
    controls = re.findall(r'\baria-controls="([^"]+)"', combined)
    assert controls and set(controls).issubset(set(ids))
    assert 'class="folio-rail"' in ranked and 'class="folio-stage"' in ranked
    assert 'class="clause-quickbar"' in ranked
    # Duplicate Khoản 3 in Điều 8 has distinct IDs in both TOC and quickbar
    d8_chunk = next(item for item in corpus if item["clause_id"] == "hcmus-qcdt-2021:dieu-8:khoan-3:2")
    d8_html = render_groups([[(d8_chunk, 0.7)]], index, sources=sources)
    assert d8_html.count('data-clause="hcmus-qcdt-2021:dieu-8:khoan-3:1"') == 2
    assert d8_html.count('data-clause="hcmus-qcdt-2021:dieu-8:khoan-3:2"') == 2
    # Every clause panel carries its own citation strip and concise heading
    panels = d8_html.split('class="clause-panel passage"')[1:]
    assert len(panels) >= 4 and all('class="citation-strip source-line"' in p for p in panels)
    assert 'class="reading-heading-anchor" tabindex="-1">Điều 8 · Khoản 3 (lần 1)</h3>' in d8_html
    assert "Nội dung đọc thêm ·" not in d8_html
    assert '<details class="scope"><summary>Áp dụng theo khóa tuyển sinh <svg class="inline-ico chevron-ico"' in ranked


def test_verified_index_cache_preserves_exact_vectors_and_invalidates_on_tamper(tmp_path, monkeypatch):
    import zipfile
    import numpy as np
    from apps import app as app_mod
    from apps.app import _cache_checksum, _cached_retrieval_index

    class CountingFixtureEncoder(FixtureEncoder):
        device = "cpu"
        embedding_size = 2

        def __init__(self):
            self.calls = 0

        def encode(self, texts, batch_size=16):
            self.calls += 1
            return super().encode(texts, batch_size=batch_size)

    chunks = fixture_index().chunks
    encoder = CountingFixtureEncoder()
    snapshot = {"config.json": "abc123", "pytorch_model.bin": "def456"}
    cache_dir = tmp_path / ".index-cache"

    first, hit1 = _cached_retrieval_index(
        chunks, encoder, cache_dir=cache_dir, name="fixture", snapshot=snapshot, batch_size=16, tokenize=str
    )
    assert not hit1 and encoder.calls == 1
    cache_files = list(cache_dir.glob("fixture-*.npz"))
    assert len(cache_files) == 1
    cache_path = cache_files[0]

    second, hit2 = _cached_retrieval_index(
        chunks, encoder, cache_dir=cache_dir, name="fixture", snapshot=snapshot, batch_size=16, tokenize=str
    )
    assert hit2 and encoder.calls == 1
    assert np.array_equal(first.vectors, second.vectors)
    assert first.terms == second.terms
    q = ["điều kiện xét tốt nghiệp"]
    s1, s2 = next(first.score(q)), next(second.score(q))
    assert s1 == s2 and first.rank(s1, "hybrid", weight=0.6) == second.rank(s2, "hybrid", weight=0.6)

    # Corrupt cached vectors without updating checksum -> automatic verified rebuild
    calls_before = encoder.calls
    with np.load(cache_path, allow_pickle=False) as saved:
        tampered = {k: saved[k] for k in saved.files}
    tampered["vectors"] = tampered["vectors"] + 1.0
    np.savez(cache_path, **tampered)
    rebuilt, hit3 = _cached_retrieval_index(
        chunks, encoder, cache_dir=cache_dir, name="fixture", snapshot=snapshot, batch_size=16, tokenize=str
    )
    assert not hit3 and encoder.calls == calls_before + 1
    assert np.array_equal(first.vectors, rebuilt.vectors)

    # Truncated / corrupt ZIP raising zipfile.BadZipFile -> automatic recovery & rebuild
    raw_bytes = cache_path.read_bytes()
    cache_path.write_bytes(raw_bytes[: max(12, len(raw_bytes) // 3)])
    with pytest.raises(zipfile.BadZipFile):
        np.load(cache_path, allow_pickle=False)
    recovered_zip, hit_zip = _cached_retrieval_index(
        chunks, encoder, cache_dir=cache_dir, name="fixture", snapshot=snapshot, batch_size=16, tokenize=str
    )
    assert not hit_zip and encoder.calls == calls_before + 2
    assert np.array_equal(first.vectors, recovered_zip.vectors)

    # Empty 0-byte file and non-ZIP garbage -> automatic recovery
    for corrupt_bytes in (b"", b"not-a-zip-archive"):
        cache_path.write_bytes(corrupt_bytes)
        rec, hit_corrupt = _cached_retrieval_index(
            chunks, encoder, cache_dir=cache_dir, name="fixture", snapshot=snapshot, batch_size=16, tokenize=str
        )
        assert not hit_corrupt and np.array_equal(first.vectors, rec.vectors)

    # Valid ZIP / valid checksum with non-dict JSON metadata -> automatic recovery without AttributeError
    bad_meta = "[]"
    np.savez(cache_path, payload=bad_meta, vectors=first.vectors,
             checksum=_cache_checksum(bad_meta, first.vectors))
    rec_meta, hit_meta = _cached_retrieval_index(
        chunks, encoder, cache_dir=cache_dir, name="fixture", snapshot=snapshot, batch_size=16, tokenize=str
    )
    assert not hit_meta and np.array_equal(first.vectors, rec_meta.vectors)

    # Valid ZIP missing required keys -> automatic recovery
    np.savez(cache_path, only_one=np.array([1, 2]))
    rec_keys, hit_keys = _cached_retrieval_index(
        chunks, encoder, cache_dir=cache_dir, name="fixture", snapshot=snapshot, batch_size=16, tokenize=str
    )
    assert not hit_keys and np.array_equal(first.vectors, rec_keys.vectors)

    # Snapshot change -> cache miss & rebuild
    calls_snap = encoder.calls
    _, hit4 = _cached_retrieval_index(
        chunks, encoder, cache_dir=cache_dir, name="fixture", snapshot={"config.json": "changed"},
        batch_size=16, tokenize=str
    )
    assert not hit4 and encoder.calls == calls_snap + 1

    # Transformers package version change -> cache miss & rebuild
    real_pkg_ver = app_mod._safe_pkg_version
    monkeypatch.setattr(app_mod, "_safe_pkg_version",
                        lambda pkg: "9.9.9-test" if pkg == "transformers" else real_pkg_ver(pkg))
    _, hit_tf = _cached_retrieval_index(
        chunks, encoder, cache_dir=cache_dir, name="fixture", snapshot=snapshot, batch_size=16, tokenize=str
    )
    assert not hit_tf and encoder.calls == calls_snap + 2
    monkeypatch.setattr(app_mod, "_safe_pkg_version", real_pkg_ver)

    # Encoder / preprocessing logic fingerprint change -> cache miss & rebuild
    real_fp = app_mod._encoder_fingerprint
    monkeypatch.setattr(app_mod, "_encoder_fingerprint",
                        lambda enc, tok=None: {**real_fp(enc, tok), "preprocess_module_sha256": "deadbeef"})
    _, hit_fp = _cached_retrieval_index(
        chunks, encoder, cache_dir=cache_dir, name="fixture", snapshot=snapshot, batch_size=16, tokenize=str
    )
    assert not hit_fp and encoder.calls == calls_snap + 3
    monkeypatch.setattr(app_mod, "_encoder_fingerprint", real_fp)

    # Non-dict snapshot (e.g. monkeypatched unit tests) -> bypass cache cleanly
    _, hit5 = _cached_retrieval_index(
        chunks, encoder, cache_dir=cache_dir, name="fixture", snapshot=None, batch_size=16, tokenize=str
    )
    assert not hit5 and encoder.calls == calls_snap + 4


def test_weight_one_bm25_tabs_have_distinct_html_ids_and_valid_aria():
    import re
    from simcse_lab.regulation_excerpts import load_article_sources

    root = Path(__file__).resolve().parents[1]
    corpus = prepare_corpus(root, lambda text: len(text.split()), {"hcmus-qcdt-2021"})
    index = RetrievalIndex(corpus, FixtureEncoder(), tokenize=str)
    sources = load_article_sources(root, {"hcmus-qcdt-2021"})
    primary, lexical, _ = answer(index, "hoãn thi điểm I", weight=1, threshold=0.62,
                                 edition="hcmus-qcdt-2021", cohort="K24", sources=sources)
    assert primary and lexical
    combined = primary + "\n" + lexical
    ids = re.findall(r'\bid="([^"]+)"', combined)
    assert ids and len(ids) == len(set(ids)), f"Duplicate IDs with weight=1: {ids}"
    controls = re.findall(r'\baria-controls="([^"]+)"', combined)
    assert controls and set(controls).issubset(set(ids))
    assert 'id="toc-primary-bm25-r1"' in primary and 'id="toc-bm25-r1"' in lexical


def test_pdf_page_coordinates_reflect_expanded_excerpt_across_page_break():
    from apps.app import _edition_body
    from simcse_lab.regulation_excerpts import ArticleSource, excerpt_span

    page1 = "Điều 9. Kiểm tra học phần\n1. Phần đầu của đoạn văn nằm ở trang một\n"
    page2 = "\f2\ntiếp nối cùng đoạn văn sang trang hai.\n2. Khoản tiếp theo."
    full = page1 + page2
    c_start = full.index("1. Phần đầu")
    c_end = full.index("trang một") + len("trang một")
    chunk = {
        "chunk_id": "hcmus-qcdt-2021:dieu-9:0001", "doc_id": "hcmus-qcdt-2021",
        "article_id": "hcmus-qcdt-2021:dieu-9", "article": 9, "article_title": "Kiểm tra học phần",
        "clause": 1, "clause_id": "hcmus-qcdt-2021:dieu-9:khoan-1",
        "text": full[c_start:c_end], "char_start": c_start, "char_end": c_end,
        "title": "Quy chế đào tạo trình độ đại học", "so_hieu": "1175/QĐ-KHTN",
        "ngay_ban_hanh": "2021-09-24", "nguyen_van": True,
        "source_url": "https://example.org/qcdt.pdf",
    }
    clause1_end = full.index("2. Khoản")
    source = ArticleSource(
        full,
        {None: (0, c_start, None), chunk["clause_id"]: (c_start, clause1_end, 1),
         "hcmus-qcdt-2021:dieu-9:khoan-2": (clause1_end, len(full), 2)},
        (0, full.index("\f") + 1),
        "hcmus-qcdt-2021",
    )
    assert source.pages(c_start, c_end) == (1, 1)
    span = excerpt_span(chunk, source)
    assert span is not None and source.pages(*span) == (1, 2)
    html = _edition_body(chunk, None, sources={chunk["article_id"]: source}, include_toc=False)
    assert "tiếp nối cùng đoạn văn sang trang hai." in html
    assert "Trang PDF 1–2" in html


def test_d1_result_strips_leading_colon_from_article_title():
    from apps.app import _d1_result, _heading_only

    chunk = {
        "chunk_id": "a" * 64 + ":0000", "doc_id": "virhe4qa",
        "article_id": "a" * 64, "article": 9,
        "article_title": ": Xét tốt nghiệp và cấp bằng",
        "clause": None, "clause_id": None,
        "text": "Điều 9: Xét tốt nghiệp và cấp bằng",
        "char_start": 0, "char_end": 34,
    }
    index = RetrievalIndex([chunk], FixtureEncoder(), tokenize=str)
    scores = next(index.score(["xét tốt nghiệp"]))
    assert _heading_only(chunk)
    card_html, rail_html = _d1_result(
        index, (chunk["article_id"], 1.0, chunk["chunk_id"]), 1, True, {}, scores, "Hybrid"
    )
    assert ">Xét tốt nghiệp và cấp bằng<" in card_html
    assert ">Xét tốt nghiệp và cấp bằng<" in rail_html
    assert ">: Xét tốt nghiệp" not in card_html
