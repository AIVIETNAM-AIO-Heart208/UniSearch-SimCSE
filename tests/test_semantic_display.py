"""Source-grounded display regressions on the pinned HCMUS 2021 text."""

from pathlib import Path

import pytest

from apps.app import answer
from simcse_lab.regulation_excerpts import load_article_sources
from simcse_lab.retrieval.hcmus import prepare_corpus
from simcse_lab.retrieval.search import RetrievalIndex


@pytest.fixture(scope="module")
def hcmus():
    root = Path(__file__).resolve().parents[1]
    docs = {"hcmus-qcdt-2021"}
    chunks = prepare_corpus(root, lambda text: len(text.split()), docs)
    return RetrievalIndex(chunks, encoder=None, tokenize=str, vectors=[]), load_article_sources(root, docs)


def render(hcmus, monkeypatch, question, *winners, cohort="K24", weight=0.6):
    index, sources = hcmus
    lexical = [20.0 - winners.index(chunk["clause_id"]) if chunk["clause_id"] in winners else 0.0
               for chunk in index.chunks]
    cosine = [0.85 if chunk["clause_id"] in winners else 0.5 for chunk in index.chunks]
    monkeypatch.setattr(index, "score", lambda _: iter([(lexical, cosine)]))
    return answer(index, question, weight=weight, threshold=0.62, cohort=cohort,
                  edition="hcmus-qcdt-2021", sources=sources)


def test_d37_can_show_verified_eligibility_without_a_bm25_hit(hcmus, monkeypatch):
    primary, _, notice = render(hcmus, monkeypatch, "dieu kien xet tot nghiep la gi", weight=1.0)
    assert 'data-chunk="hcmus-qcdt-2021:dieu-17:0003"' in primary
    assert "Không có từ khóa khớp" in notice
    assert "Điểm BM25 0,000" in primary
    assert "Độ khớp ngữ nghĩa thấp" in notice

    unrelated, _, _ = render(hcmus, monkeypatch, "Ngày nào trăng tròn?", weight=1.0)
    assert 'class="empty-keywords"' in unrelated and 'class="topic-panel"' not in unrelated


def test_procedure_shows_same_edition_steps_without_reordering(hcmus, monkeypatch):
    primary, _, _ = render(hcmus, monkeypatch, "Cho tôi hỏi trình tự xét công nhận tốt nghiệp?",
                           "hcmus-qcdt-2021:dieu-18:khoan-7", "hcmus-qcdt-2021:dieu-17:khoan-1")
    card = primary.split("</section>", 1)[0]
    assert 'data-chunk="hcmus-qcdt-2021:dieu-18:0007"' in card
    initial_passage = card.split('class="clause-panel passage"', 1)[0]
    assert 'data-evidence-kind="transition"' not in initial_passage
    steps = card.split('data-evidence-kind="procedure"', 1)[1].split("</aside>", 1)[0]
    for snippet in ("thông báo xét tốt nghiệp", "nộp hồ sơ xét tốt nghiệp", "nhận và kiểm tra hồ sơ",
                    "Hiệu trưởng ban hành quyết định công nhận"):
        assert snippet in " ".join(steps.split())
    assert "không bị truy cứu trách nhiệm hình sự" not in steps

    authority, _, _ = render(hcmus, monkeypatch, "Ai có thẩm quyền ký quyết định công nhận?",
                             "hcmus-qcdt-2021:dieu-17:khoan-6")
    assert 'data-evidence-kind="procedure"' not in authority


def test_dossier_question_shows_attested_procedure(hcmus, monkeypatch):
    winner = "hcmus-qcdt-2021:dieu-20:khoan-3"
    primary, _, _ = render(hcmus, monkeypatch,
                           "Hồ sơ xin chuyển trường của sinh viên được giải quyết thế nào?", winner)
    card = primary.split("</section>", 1)[0]
    assert 'data-chunk="hcmus-qcdt-2021:dieu-20:0003"' in card
    assert 'data-evidence-kind="procedure"' in card
    steps = card.split('data-evidence-kind="procedure"', 1)[1].split("</aside>", 1)[0]
    content = " ".join(steps.split())
    assert "Điểm b Khoản 3 Điều 20" in content
    assert "minh chứng đã được tiếp nhận" in content
    assert "Điểm c Khoản 3 Điều 20" in content
    assert "tiếp nhận hồ sơ, xem xét và ra quyết định" in content
    assert "thành phần hồ sơ hoặc lịch nộp" in content
    assert "thông báo của Trường" in content

    for question in (
        "Ai tiếp nhận hồ sơ xin chuyển trường?",
        "Hạn nộp hồ sơ xin chuyển trường là khi nào?",
        "Em đã nộp hồ sơ xin chuyển trường. Bảo lưu được giải quyết ra sao?",
    ):
        other, _, _ = render(hcmus, monkeypatch, question, winner)
        assert 'data-evidence-kind="procedure"' not in other


def test_graduation_grade_cross_reference_separates_amendment_from_original(hcmus, monkeypatch):
    primary, _, _ = render(hcmus, monkeypatch, "Hạng tốt nghiệp được xác định như thế nào?",
                           "hcmus-qcdt-2021:dieu-18:khoan-3")
    card = primary.split("</section>", 1)[0]
    companion = card.split('data-evidence-kind="reference"', 1)[1].split("</details>", 1)[0]
    assert "Điểm b Khoản 2 Điều 15" in companion
    assert "Xem QĐ 91/QĐ-KHTN" in companion
    assert "Bảng gốc" in companion and "đã sửa đổi" in companion
    assert "https://drive.google.com/file/d/1jNYskZmwL866hip7yL9AHlBuLOb9y1xJ/view" in companion


def test_signed_amendment_table_splits_rating_bands_and_cites_both_pages(hcmus, monkeypatch):
    primary, _, _ = render(hcmus, monkeypatch, "Hạng tốt nghiệp được xác định như thế nào?",
                           "hcmus-qcdt-2021:dieu-18:khoan-3")
    card = primary.split("</section>", 1)[0]
    cited = card.split('data-evidence-kind="reference"', 1)[1].split("Bảng gốc năm 2021", 1)[0]
    assert "QĐ 91/QĐ-KHTN · PDF 1–2" in cited
    assert "<td>6 đến dưới 7</td><td>Trung bình khá</td>" in cited
    assert "<td>5 đến dưới 6</td><td>Trung bình</td>" in cited
    assert "<td>Dưới 4</td><td>Kém</td>" in cited


def test_positive_eligibility_list_is_indirect_for_a_negative_question(hcmus, monkeypatch):
    clauses = ("hcmus-qcdt-2021:dieu-17:khoan-3",)
    negative, _, _ = render(hcmus, monkeypatch, "Trường hợp nào sinh viên không được xét tốt nghiệp?", *clauses)
    affirmative, _, _ = render(hcmus, monkeypatch, "Điều kiện xét tốt nghiệp là gì?", *clauses)
    assert 'data-evidence-kind="indirect"' in negative and "Căn cứ gián tiếp" in negative
    assert 'data-evidence-kind="indirect"' not in affirmative
    pane = negative.split('data-clause-body="hcmus-qcdt-2021:dieu-17:khoan-3"', 1)[1]
    assert 'data-evidence-kind="indirect"' in pane.split('class="return-to-excerpt"', 1)[0]


def test_legacy_scope_links_specific_transition_instead_of_claiming_current_threshold(hcmus, monkeypatch):
    primary, _, _ = render(hcmus, monkeypatch, "Khi nào sinh viên bị cảnh báo học tập?",
                           "hcmus-qcdt-2021:dieu-16:khoan-1")
    card = primary.split("</section>", 1)[0]
    guidance = card.split('data-evidence-kind="transition"', 1)[1].split("</aside>", 1)[0]
    assert "1856/KHTN-ĐT" in guidance and "PDF 3–4" in guidance
    assert "https://drive.google.com/file/d/1XI2qIGQPhnLhN0vZdxNhah2pWabruEry/view" in guidance
    assert "văn bản gốc" in guidance
    pane = card.split('data-clause-body="hcmus-qcdt-2021:dieu-16:khoan-1"', 1)[1]
    opened = pane.split('class="return-to-excerpt"', 1)[0]
    assert 'data-evidence-kind="transition"' in opened and "PDF 3–4" in opened
    assert "Mục 7" not in opened


def test_read_in_place_preserves_reference_of_the_opened_clause(hcmus, monkeypatch):
    primary, _, _ = render(hcmus, monkeypatch, "Ai có thẩm quyền công nhận tốt nghiệp?",
                           "hcmus-qcdt-2021:dieu-17:khoan-6")
    pane = primary.split('data-clause-body="hcmus-qcdt-2021:dieu-18:khoan-3"', 1)[1]
    opened = pane.split('class="return-to-excerpt"', 1)[0]
    assert 'data-evidence-kind="reference"' in opened
    assert "Điểm b Khoản 2 Điều 15" in opened and "QĐ 91/QĐ-KHTN · PDF 1–2" in opened


def test_conditions_are_visible_alongside_later_step_without_changing_original_rank(hcmus, monkeypatch):
    primary, _, _ = render(hcmus, monkeypatch, "Khi nào sinh viên được hoãn thi?",
                           "hcmus-qcdt-2021:dieu-12:khoan-3")
    card = primary.split("</section>", 1)[0]
    assert 'data-chunk="hcmus-qcdt-2021:dieu-12:0003"' in card
    evidence = card.split('data-evidence-kind="conditions"', 1)[1].split("</aside>", 1)[0]
    assert "lý do chính đáng" in evidence and "05 ngày làm việc" in evidence
    assert "Khoản 1" in evidence and "Khoản 2" in evidence
