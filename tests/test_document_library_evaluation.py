import json

import pytest

from experiments.application import compare_document_library as audit


def frozen_case(qid):
    rows = (json.loads(line) for line in audit.PILOT.read_bytes().splitlines())
    row = next(row for row in rows if row["qid"] == qid)
    baseline = next(case for case in json.loads(audit.BASELINE.read_bytes())["cases"] if case["qid"] == qid)
    return row, baseline


class FixedIndex:
    def __init__(self, hits):
        self.by_chunk = {hit["chunk_id"]: hit for hit in hits}

    def score(self, questions):
        assert len(questions) == 1 and isinstance(questions[0], str)
        yield [7.0, 4.0, 1.5], [0.7, 0.5, 0.3]

    def rank(self, scores, method, weight, k, *, scale_degenerate_excerpt_scores):
        assert weight == 0.6 and k == 3 and scale_degenerate_excerpt_scores
        values = scores[0] if method == "bm25" else [1.0, 0.5, 0.0]
        return [(chunk_id, value, chunk_id) for chunk_id, value in zip(self.by_chunk, values)], None


@pytest.mark.parametrize(("page", "text", "reasons"), [
    (7, "HIỆU TRƯỞNG ban hành quy định về việc lấy ý kiến phản hồi\nmức độ, hình thức công khai", []),
    (7, "Quy định về tổ chức lớp học.", ["missing_evidence_phrases"]),
    (8, "Hiệu trưởng ban hành quy định về việc lấy ý kiến phản hồi mức độ, hình thức công khai",
     ["wrong_article_clause_or_page"]),
])
def test_comparison_detects_loss_of_evidence_even_when_the_clause_number_repeats(page, text, reasons):
    row, baseline = frozen_case("pilot-03")
    index = FixedIndex([
        {"chunk_id": "a", "article": 8, "clause": 3, "page": page, "text": text},
        {"chunk_id": "b", "article": 9, "clause": 1, "page": 8, "text": "Other passage."},
        {"chunk_id": "c", "article": 10, "clause": 1, "page": 9, "text": "Another passage."},
    ])
    result = audit.compare_case({"name": "rules.pdf", "id": "rules"}, index, row, baseline)
    for method in ("bm25", "hybrid"):
        comparison = result[method]
        assert comparison["full_evidence_at_1_before"] is True
        assert comparison["full_evidence_at_1_after"] is (not reasons)
        assert comparison["regression_reasons"] == reasons
        assert len(comparison["top3_before"]) == len(comparison["top3_after"]) == 3
    assert [hit["score"] for hit in result["bm25"]["top3_after"]] == [7.0, 4.0, 1.5]


def test_out_of_scope_query_records_the_actual_hybrid_cards_without_grading_them():
    row, baseline = frozen_case("pilot-16")
    index = FixedIndex([
        {"chunk_id": str(i), "article": i, "clause": 1, "page": i, "text": "Nội dung khác"}
        for i in range(1, 4)
    ])
    result = audit.compare_case({"name": "rules.pdf", "id": "rules"}, index, row, baseline)
    assert result["scope"] == "far_out"
    assert result["gold_passages"] == []
    assert result["hybrid"]["full_evidence_at_1_before"] is None
    assert result["hybrid"]["full_evidence_at_1_after"] is None
    assert result["hybrid"]["regression_reasons"] == []
    assert "Nội dung khác" in result["out_of_scope_html"]
    assert "./library-pdf/rules#page=1" in result["out_of_scope_html"]


def test_run_rejects_changed_pdf_without_loading_checkpoint_or_writing_output(tmp_path):
    pdf = tmp_path / "other.pdf"
    pdf.write_bytes(b"not the pinned pdf")
    output = tmp_path / "audit.json"
    with pytest.raises(ValueError, match="PDF SHA-256"):
        audit.run(pdf, tmp_path / "missing-checkpoint", output)
    assert not output.exists()


def test_run_preserves_existing_report(tmp_path):
    output = tmp_path / "audit.json"
    output.write_bytes(b"previous evidence")
    with pytest.raises(FileExistsError):
        audit.run(tmp_path / "missing.pdf", tmp_path / "missing-checkpoint", output)
    assert output.read_bytes() == b"previous evidence"
