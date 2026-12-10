import json
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from threading import Event

import numpy as np
import pytest

from apps.document_library import library_pdf_route, render_matches
from apps.evidence_selection import select_evidence
from simcse_lab.retrieval import library as library_module
from simcse_lab.retrieval.library import Document, DocumentLibrary, LibraryError, document_chunks, read_document
from simcse_lab.retrieval.search import RetrievalIndex


class CountingEncoder:
    embedding_size = 2

    def __init__(self):
        self.calls = []

    def count_tokens(self, text):
        return len(text.split()) + 2

    def encode(self, texts, batch_size):
        self.calls.append(list(texts))
        return np.asarray([[0., 1.] if "nhiễu" in text else [1., 0.] for text in texts])


def document(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8-sig")
    return read_document(path)


def query(library, doc_id):
    item, index = library.load(doc_id)
    ranked, _ = index.rank(next(index.score(["Hạn nộp hồ sơ?"])), "hybrid", weight=0.6, k=3,
                           scale_degenerate_excerpt_scores=True)
    return render_matches(item, index, ranked, "")


def test_library_switch_and_restart_without_reencoding(tmp_path):
    a = document(tmp_path / "a" / "Quy chế.txt", "Nội dung nhiễu\n\nHạn nộp hồ sơ là 5 ngày.")
    b = document(tmp_path / "b" / "Quy chế.txt", "Nội dung nhiễu\n\nHạn nộp hồ sơ là 10 ngày.")
    encoder = CountingEncoder()
    root = tmp_path / "library"
    library = DocumentLibrary(root, encoder)
    assert library.catalog() == []
    assert library.add(a)[1] and library.add(b)[1]
    assert not library.add(a)[1]
    assert len(encoder.calls) == 2

    encoder = CountingEncoder()
    library = DocumentLibrary(root, encoder)
    assert {row["id"] for row in library.catalog()} == {a.id, b.id}
    for doc, value, other in ((a, "5 ngày", "10 ngày"), (b, "10 ngày", "5 ngày"), (a, "5 ngày", "10 ngày")):
        result = query(library, doc.id)
        assert value in result and other not in result and "Dòng 3" in result
    assert encoder.calls == [["Hạn nộp hồ sơ?"]] * 3


def test_single_article_multiple_clauses_and_html(tmp_path):
    doc = document(tmp_path / "test.txt",
                   "Điều 8. Nộp hồ sơ\n1. nhiễu\n2. Hạn nộp hồ sơ <5> ngày.")
    library = DocumentLibrary(tmp_path / "library", CountingEncoder())
    library.add(doc)
    result = query(library, doc.id)
    assert "Điều 8 · Khoản 2" in result and "&lt;5&gt;" in result


@pytest.mark.parametrize("kind", ["pdf", "mixed-pdf", "txt"])
def test_guarded_library_clause_keeps_continuation_and_source_coordinates(kind):
    heading = "Điều 8. Xét chuyển ngành\n"
    lead = "1. Sinh viên được xét chuyển ngành khi có đủ các điều kiện sau:\na) Đã học hai học kỳ.\n"
    continuation = "b) Không bị đình chỉ học tập, trừ trường hợp đã hết thời hạn 06 tháng."
    repeated_number = "1. Một Khoản in trùng số, có nội dung khác."
    if kind == "txt":
        text = heading + lead + " ".join(["Nội dung bổ sung."] * 80) + "\n" + continuation + "\n" + repeated_number
        document_source = Document("fixture", "QuyChe.txt", ".txt", b"", (text,))
        expected_location = "Dòng 2–5"
    else:
        later = continuation + "\n" + repeated_number
        sections = (heading + lead, "", later) if kind == "mixed-pdf" else (heading + lead, later)
        document_source = Document("fixture", "QuyChe.pdf", ".pdf", b"", sections)
        expected_location = "Trang PDF 1" if kind == "mixed-pdf" else "Trang PDF 1–2"
    encoder = CountingEncoder()
    chunks = document_chunks(document_source, encoder.count_tokens)
    index = RetrievalIndex(chunks, encoder, tokenize=str)
    assert chunks[0]["clause"] is None and chunks[1]["clause"] == 1
    assert continuation not in chunks[1]["text"]
    count = len(chunks) - 2
    scores = ([10., 8., *([1.] * count)], [.81, .79, *([.3] * count)])
    article = chunks[0]["article_id"]
    ranked, decisions = select_evidence(index, scores, [(article, 0.947, chunks[0]["chunk_id"])],
                                        "Quy định xét chuyển ngành là gì?", weight=0.6, scale_degenerate=True)
    assert ranked == [(article, 0.947, chunks[1]["chunk_id"])]
    item = {"id": document_source.id, "name": document_source.name, "suffix": document_source.suffix,
            "info": document_source.page_info}
    html = render_matches(item, index, ranked, "/original.pdf", decisions=decisions, document=document_source)
    primary = html.split('<div class="folio-body">', 1)[1].split('<div class="folio-drawers">', 1)[0]
    assert repeated_number not in primary
    assert expected_location in html
    assert "Điểm Hybrid 0,947" in html and "0,81 / 0,79" in html
    assert "Xem đoạn truy xuất ban đầu" in html and heading.strip() in html
    if kind == "mixed-pdf":
        assert continuation not in primary
        assert "Chưa xác minh được toàn văn Khoản" in primary
    else:
        assert continuation in primary
        assert "Chưa xác minh được toàn văn Khoản" not in primary
    if kind != "txt":
        assert "/original.pdf#page=1" in html


@pytest.mark.parametrize("weight", [0, 0.6, 1])
def test_hybrid_uses_matching_excerpts_when_article_maxima_tie(tmp_path, weight):
    doc = document(tmp_path / "rules.txt",
                   "Điều 1. Hồ sơ\n1. Nộp đơn.\nĐiều 2. Hồ sơ\n1. Nộp đơn.")
    library = DocumentLibrary(tmp_path / "library", CountingEncoder())
    library.add(doc)
    _, index = library.load(doc.id)
    ranked, _ = index.rank(([0, 1, 0, 1], [0., 1., 0., 1.]), "hybrid", weight=weight,
                           scale_degenerate_excerpt_scores=True)
    excerpts = [index.by_chunk[chunk_id] for _, _, chunk_id in ranked]
    assert [(row["article"], row["clause"]) for row in excerpts] == [(1, 1), (2, 1)]


def test_failed_import_preserves_existing_document_and_retry_works(tmp_path, monkeypatch):
    a = document(tmp_path / "A.txt", "Hạn nộp hồ sơ là 5 ngày.")
    b = document(tmp_path / "B.txt", "Hạn nộp hồ sơ là 10 ngày.")
    library = DocumentLibrary(tmp_path / "library", CountingEncoder())
    assert library.add(a)[1]
    with monkeypatch.context() as patch:
        def fail(*args):
            raise RuntimeError("encoder stopped")
        patch.setattr(library.encoder, "encode", fail)
        with pytest.raises(RuntimeError, match="encoder stopped"):
            library.add(b)
    assert [row["id"] for row in library.catalog()] == [a.id]
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(lambda _: library.add(b)[1], range(2))) == [False, True]
    assert "5 ngày" in query(library, a.id)


def test_corrupt_index_rebuild_uses_original(tmp_path):
    doc = document(tmp_path / "test.txt", "Hạn nộp hồ sơ là 5 ngày.")
    library = DocumentLibrary(tmp_path / "library", CountingEncoder())
    library.add(doc)
    index = library.root / doc.id / "index.npz"
    index.write_bytes(b"corrupt")
    with pytest.raises(LibraryError, match="Lập lại chỉ mục"):
        library.load(doc.id)
    library.rebuild(doc.id)
    assert "5 ngày" in query(library, doc.id)


@pytest.mark.parametrize("damage", ["changed_excerpt", "empty_terms"])
def test_library_rejects_changed_index_data_and_recovers_after_restart(tmp_path, damage):
    original = two_page_pdf(tmp_path / "rules.pdf")
    doc = read_document(original)
    library = DocumentLibrary(tmp_path / "library", CountingEncoder())
    library.add(doc)
    _, index = library.load(doc.id)
    expected = index.chunks
    path = library.root / doc.id / "index.npz"
    with np.load(path, allow_pickle=False) as saved:
        arrays = dict(saved)
    payload = json.loads(arrays["payload"].item())
    if damage == "changed_excerpt":
        payload["chunks"][0]["text"] = "File deadline: 9 days."
    else:
        payload["terms"] = [[] for _ in expected]
    serialized = json.dumps(payload, ensure_ascii=False)
    arrays["payload"] = serialized
    if damage == "empty_terms" and "checksum" in arrays:
        # A matching checksum is still insufficient for an invalid BM25 vocabulary.
        arrays["checksum"] = sha256(serialized.encode("utf-8") + arrays["vectors"].tobytes()).hexdigest()
    np.savez_compressed(path, **arrays)

    assert library.pdf_bytes(doc.id) == original.read_bytes()
    with pytest.raises(LibraryError, match="Lập lại chỉ mục"):
        library.load(doc.id)
    library.rebuild(doc.id)
    reopened = DocumentLibrary(library.root, CountingEncoder())
    item, index = reopened.load(doc.id)
    assert index.chunks == expected
    ranked, _ = index.rank(next(index.score(["File deadline?"])), "hybrid", weight=0.6)
    assert "#page=2" in render_matches(item, index, ranked, "/rules.pdf")


def test_library_reads_consistent_index_while_a_new_index_is_staged(tmp_path, monkeypatch):
    doc = document(tmp_path / "rules.txt", "Mở đầu\n\nHạn nộp hồ sơ là 5 ngày.")
    library = DocumentLibrary(tmp_path / "library", CountingEncoder())
    library.add(doc)
    reader = DocumentLibrary(library.root, CountingEncoder())
    _, original = reader.load(doc.id)
    writing, finish = Event(), Event()
    write_index = library._write_index

    def stage_index(path, document):
        write_index(path, document)
        writing.set()
        assert finish.wait(10)

    monkeypatch.setattr(library, "_write_index", stage_index)
    with ThreadPoolExecutor(max_workers=1) as pool:
        rebuild = pool.submit(library.rebuild, doc.id)
        try:
            assert writing.wait(10)
            assert reader.load(doc.id)[1].chunks == original.chunks
        finally:
            finish.set()
        rebuild.result(timeout=10)
    assert reader.load(doc.id)[1].chunks == original.chunks


@pytest.mark.parametrize("index_version", [2, 5])
def test_previous_index_can_be_rebuilt_and_loaded_after_restart(tmp_path, monkeypatch, index_version):
    doc = document(tmp_path / "test.txt", "Hạn nộp hồ sơ là 5 ngày.")
    library = DocumentLibrary(tmp_path / "library", CountingEncoder())
    with monkeypatch.context() as patch:
        patch.setattr(library_module, "INDEX_VERSION", index_version)
        library.add(doc)
    assert [item["id"] for item in library.catalog()] == [doc.id]
    with pytest.raises(LibraryError, match="Lập lại chỉ mục"):
        library.load(doc.id)
    library.rebuild(doc.id)
    assert library.original(doc.id).read_bytes() == doc.raw

    encoder = CountingEncoder()
    reopened = DocumentLibrary(library.root, encoder)
    assert "5 ngày" in query(reopened, doc.id)
    assert encoder.calls == [["Hạn nộp hồ sơ?"]]


def test_blank_pdf_and_invalid_txt(tmp_path):
    PdfWriter = pytest.importorskip("pypdf").PdfWriter
    path = tmp_path / "scan.pdf"
    writer = PdfWriter()
    writer.add_blank_page(150, 150)
    writer.write(path)
    with pytest.raises(LibraryError, match="lớp chữ"):
        read_document(path)
    path = tmp_path / "bad.txt"
    path.write_bytes(b"\xff")
    with pytest.raises(LibraryError, match="UTF-8"):
        read_document(path)


def write_pdf(path, pages):
    pypdf = pytest.importorskip("pypdf")
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    writer = pypdf.PdfWriter()
    for lines in pages:
        page = writer.add_blank_page(612, 792)
        if not lines:
            continue
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({
                NameObject("/F1"): DictionaryObject({
                    NameObject("/Type"): NameObject("/Font"),
                    NameObject("/Subtype"): NameObject("/Type1"),
                    NameObject("/BaseFont"): NameObject("/Helvetica"),
                }),
            }),
        })
        stream = DecodedStreamObject()
        stream.set_data("\n".join(f"BT /F1 12 Tf 300 {y} Td ({line}) Tj ET" for y, line in lines).encode("ascii"))
        page[NameObject("/Contents")] = stream
    writer.write(path)
    return path


def two_page_pdf(path, days=5):
    return write_pdf(path, [[], [(700, f"File deadline: {days} days.")]])


def test_pdf_preserves_physical_page_after_a_blank_page(tmp_path):
    path = two_page_pdf(tmp_path / "two-pages.pdf")
    library = DocumentLibrary(tmp_path / "library", CountingEncoder())
    doc = read_document(path)
    assert doc.page_info == "1/2 trang có chữ"
    library.add(doc)
    item, index = library.load(doc.id)
    ranked, _ = index.rank(next(index.score(["deadline"])), "hybrid", weight=0.6)
    html = render_matches(item, index, ranked, "/original.pdf")
    assert "5 days" in html and "/original.pdf#page=2" in html
    assert library.original(doc.id).read_bytes() == path.read_bytes()


def test_pdf_excludes_margin_page_numbers_and_keeps_matching_numbers_in_the_body(tmp_path):
    path = write_pdf(tmp_path / "grades.pdf", [
        [(760, "1"), (630, "Credits required"), (610, "1"), (590, "for the elective"), (30, "1")],
        [(690, "2"), (670, "credits for the next term"), (30, "2")],
    ])
    doc = read_document(path)
    chunks = document_chunks(doc, CountingEncoder().count_tokens)
    assert [(row["page"], row["text"].split()) for row in chunks] == [
        (1, ["Credits", "required", "1", "for", "the", "elective"]),
        (2, ["2", "credits", "for", "the", "next", "term"]),
    ]
    for row in chunks:
        source = doc.sections[row["page"] - 1]
        assert source[row["char_start"]:row["char_end"]] == row["text"]
    assert doc.sections[0].splitlines()[0].strip() == "1"
    assert doc.sections[1].rstrip().endswith("2")


def test_pdf_keeps_leading_body_number_when_no_margin_number_exists(tmp_path):
    path = write_pdf(tmp_path / "amount.pdf", [[(690, "1"), (670, "credit required")]])
    doc = read_document(path)
    assert document_chunks(doc, CountingEncoder().count_tokens)[0]["text"].split() == ["1", "credit", "required"]


@pytest.mark.parametrize("lines", [
    [(690, "1"), (670, "credit required"), (760, "1")],
    [(690, "1"), (670, "credit required"), (760, "1"), (30, "1")],
    [(690, "1"), (760, "1"), (670, "credit required")],
    [(30, "1"), (690, "1"), (670, "credit required")],
], ids=["header-drawn-last", "header-and-footer-last", "header-drawn-between", "footer-drawn-first"])
def test_pdf_margin_number_is_removed_at_its_own_text_offset(tmp_path, lines):
    path = write_pdf(tmp_path / "draw-order.pdf", [lines])
    doc = read_document(path)
    chunks = document_chunks(doc, CountingEncoder().count_tokens)
    assert " ".join(chunk["text"] for chunk in chunks).split() == ["1", "credit", "required"]
    assert chunks[0]["char_start"] == (2 if lines[0][0] == 30 else 0)
    assert all(chunk["page"] == 1 for chunk in chunks)
    for chunk in chunks:
        assert doc.sections[0][chunk["char_start"]:chunk["char_end"]] == chunk["text"]


def test_appendix_resets_article_but_continued_clause_keeps_its_number():
    doc = Document("example", "quy-che.pdf", ".pdf", b"", (
        "Điều 8. Hồ sơ\n1. Nộp đơn, xem Phụ lục A.\nXem Phụ lục A để biết mẫu.",
        "Nộp trong vòng 5 ngày.",
        "\nPHỤ LỤC\n\nBiểu mẫu A",
    ))
    chunks = document_chunks(doc, CountingEncoder().count_tokens)
    continued = next(row for row in chunks if "5 ngày" in row["text"])
    original = next(row for row in chunks if "Nộp đơn" in row["text"])
    appendix = next(row for row in chunks if "Biểu mẫu" in row["text"])
    assert original["article_id"] == continued["article_id"]
    assert (continued["article"], continued["clause"], continued["page"]) == (8, 1, 2)
    assert (appendix["article"], appendix["clause"], appendix["page"]) == (None, None, 3)
    assert appendix["article_id"] != original["article_id"]


@pytest.mark.parametrize("heading", ["PHỤ LỤC A BIỂU MẪU", "Phụ lục II Biểu mẫu", "Phụ lục 1 Biểu mẫu"])
def test_titled_appendix_resets_clause_and_uses_txt_lines(tmp_path, heading):
    doc = document(tmp_path / "rules.txt",
                   f"Điều 3. Thủ tục\n1. Nộp đơn.\nPhụ lục A quy định mẫu.\n\n{heading}\nMẫu đề nghị cấp lại thẻ.")
    library = DocumentLibrary(tmp_path / "library", CountingEncoder())
    library.add(doc)
    item, index = library.load(doc.id)
    refer = next(row for row in index.chunks if "quy định mẫu" in row["text"])
    form = next(row for row in index.chunks if "Mẫu đề nghị" in row["text"])
    assert (refer["article"], refer["clause"]) == (3, 1)
    assert (form["article"], form["clause"], form["line_start"], form["line_end"]) == (None, None, 5, 6)
    html = render_matches(item, index, [(form["article_id"], 1, form["chunk_id"])], "")
    assert "Dòng 5–6" in html and "Khoản 1" not in html


def test_titled_pdf_appendix_preserves_previous_clause_continuation_on_the_same_page():
    doc = Document("example", "rules.pdf", ".pdf", b"", (
        "Điều 3. Thủ tục\n1. Nộp đơn, xem Phụ lục A.\n",
        "Ký đơn trong vòng 5 ngày.\n\nPHỤ LỤC A BIỂU MẪU\nMẫu đề nghị cấp lại thẻ.",
    ))
    chunks = document_chunks(doc, CountingEncoder().count_tokens)
    continuation = next(row for row in chunks if "5 ngày" in row["text"])
    form = next(row for row in chunks if "Mẫu đề nghị" in row["text"])
    assert (continuation["article"], continuation["clause"], continuation["page"]) == (3, 1, 2)
    assert (form["article"], form["clause"], form["page"]) == (None, None, 2)
    assert doc.sections[1][form["char_start"]:form["char_end"]] == form["text"]


@pytest.mark.parametrize(("heading", "number"), [
    ("Điều 8a. Bổ sung hồ sơ", "8a"), ("Điều 9\nBảo lưu", 9), ("Điều\u00a09. Bảo lưu", 9),
])
def test_new_article_heading_replaces_previous_article(tmp_path, heading, number):
    doc = document(tmp_path / "quy-che.txt", f"Điều 8. Hồ sơ\n1. Nộp bản giấy.\n{heading}\n1. Nộp đơn.")
    library = DocumentLibrary(tmp_path / "library", CountingEncoder())
    library.add(doc)
    item, index = library.load(doc.id)
    answer = next(row for row in index.chunks if "Nộp đơn." in row["text"])
    assert answer["article"] == number and answer["clause"] == 1
    assert answer["article_id"] != index.chunks[0]["article_id"]
    assert answer["text"] == doc.sections[0][answer["char_start"]:answer["char_end"]]
    result = render_matches(item, index, [(answer["article_id"], 1, answer["chunk_id"])], "")
    assert f"Điều {number} · Khoản 1" in result


def test_new_chapter_ends_the_previous_article():
    # Excerpts from the verified 2026 regulation, with Markdown headings removed.
    text = ("Điều 5. Hình thức và phương thức tổ chức đào tạo\n"
            "5. Trường công bố công khai trên cổng thông tin điện tử của Trường trước khi tuyển sinh.\n\n"
            "Chương II\n\nKẾ HOẠCH VÀ TỔ CHỨC ĐÀO TẠO\n\n"
            "Điều 6. Kế hoạch giảng dạy và học tập\n"
            "1. Một năm học có 02 hoặc 03 học kỳ chính. Thực hiện theo Điều 9, xem Chương II và xem Phụ lục A.")
    doc = Document("example", "2026.txt", ".txt", b"", (text,))
    chunks = document_chunks(doc, CountingEncoder().count_tokens)
    for excerpt, article, clause, line in [
        ("Trường công bố", 5, 5, 2), ("Chương II", None, None, 4),
        ("KẾ HOẠCH VÀ TỔ CHỨC ĐÀO TẠO", None, None, 6), ("Một năm học", 6, 1, 9),
    ]:
        row = next(row for row in chunks if excerpt in row["text"])
        assert (row["article"], row["clause"], row["line_start"]) == (article, clause, line)
        assert text[row["char_start"]:row["char_end"]] == row["text"]


def test_uncertain_article_heading_uses_lines_instead_of_previous_clause():
    text = "Điều 8. Hồ sơ\n1. Nộp bản giấy.\nĐiều 9/1. Trường hợp bổ sung\nNộp đơn trực tuyến."
    doc = Document("example", "quy-che.txt", ".txt", b"", (text,))
    answer = document_chunks(doc, CountingEncoder().count_tokens)[-1]
    assert (answer["article"], answer["clause"], answer["line_start"], answer["line_end"]) == (None, None, 3, 4)


@pytest.mark.parametrize("damage", ["missing_original", "different_original", "missing_metadata", "invalid_metadata"])
def test_reimport_repairs_an_incomplete_entry(tmp_path, damage):
    doc = read_document(two_page_pdf(tmp_path / "A.pdf"))
    encoder = CountingEncoder()
    library = DocumentLibrary(tmp_path / "library", encoder)
    library.add(doc)
    original = library.original(doc.id)
    metadata = original.with_name("document.json")
    if damage == "missing_original":
        original.unlink()
    elif damage == "different_original":
        original.write_bytes(two_page_pdf(tmp_path / "B.pdf", days=10).read_bytes())
    elif damage == "missing_metadata":
        metadata.unlink()
    else:
        metadata.write_text("{}", encoding="utf-8")
    with pytest.raises(LibraryError):
        library.load(doc.id)
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert [item["id"] for item, _ in pool.map(library.add, [doc, doc])] == [doc.id, doc.id]
    assert library.original(doc.id).read_bytes() == doc.raw
    assert library.load(doc.id)[0]["name"] == doc.name
    assert len(encoder.calls) == 1


def test_pdf_link_refuses_changed_source_and_recovers_on_reimport(tmp_path):
    from starlette.applications import Starlette
    from starlette.testclient import TestClient

    doc = read_document(two_page_pdf(tmp_path / "A.pdf"))
    library = DocumentLibrary(tmp_path / "library", CountingEncoder())
    library.add(doc)
    client = TestClient(Starlette(routes=[library_pdf_route(library)]))
    url = f"/library-pdf/{doc.id}"
    assert client.get(url).content == doc.raw
    original = library.original(doc.id)
    original.write_bytes(two_page_pdf(tmp_path / "B.pdf", days=10).read_bytes())
    assert client.get(url).status_code == 404
    library.add(doc)
    assert client.get(url).content == doc.raw


def test_nfd_preserves_article_structure_and_original_offsets(tmp_path):
    text = "Điều 8. Hồ sơ\nKhoản 1. Nộp đơn.\nKhoản 2. Hẹn trả.\nĐiều 9. Bảo lưu\nKhoản 1. Hạn nộp."
    results = []
    for form in ("NFC", "NFD"):
        doc = document(tmp_path / f"{form}.txt", unicodedata.normalize(form, text))
        chunks = document_chunks(doc, CountingEncoder().count_tokens)
        results.append([(row["article"], row["clause"], unicodedata.normalize("NFC", row["text"]))
                        for row in chunks])
        for row in chunks:
            assert doc.sections[0][row["char_start"]:row["char_end"]] == row["text"]
    assert results[0] == results[1]
    assert [(article, clause) for article, clause, _ in results[0]] == [
        (8, None), (8, 1), (8, 2), (9, None), (9, 1),
    ]


def test_txt_form_feed_does_not_advance_editor_line_numbers(tmp_path):
    text = "Điều 1. Hồ sơ\r\n1. Nộp đơn.\r\n\f\r\nĐiều 2. Bảo lưu\r\n1. Xác nhận đã nộp."
    path = tmp_path / "rules.txt"
    path.write_bytes(text.encode("utf-8-sig"))
    doc = read_document(path)
    chunks = document_chunks(doc, CountingEncoder().count_tokens)
    assert doc.page_info == "5 dòng"
    answer = next(row for row in chunks if "Xác nhận" in row["text"])
    assert (answer["article"], answer["clause"], answer["line_start"], answer["line_end"]) == (2, 1, 5, 5)
    assert text[answer["char_start"]:answer["char_end"]] == "1. Xác nhận đã nộp."


def test_txt_citations_match_editor_lines_on_the_2021_regulations():
    path = Path(__file__).resolve().parents[1] / "data/d2/Quy_che_dao_tao_2021_QD1175.txt"
    doc = read_document(path)
    chunks = document_chunks(doc, CountingEncoder().count_tokens)
    assert doc.page_info == "847 dòng"
    for excerpt, line in [
        ("Điều 17. Xét tốt nghiệp", 651),
        ("3. Sinh viên được xét và công nhận tốt nghiệp", 655),
        ("Điều 24. Điều khoản thi hành", 837),
    ]:
        row = next(row for row in chunks if row["text"].startswith(excerpt))
        assert row["line_start"] == line
        assert doc.sections[0][row["char_start"]:row["char_end"]] == row["text"]


@pytest.mark.parametrize("separator", ["\n", "\r\n", "\r"], ids=["LF", "CRLF", "CR"])
def test_txt_line_references_use_the_original_line_boundaries(tmp_path, separator):
    path = tmp_path / "quy-che.txt"
    path.write_bytes(separator.join(("Mở đầu", "", "Hạn nộp hồ sơ là 5 ngày.", "", "Kết thúc")).encode("utf-8"))
    doc = read_document(path)
    chunks = document_chunks(doc, CountingEncoder().count_tokens)
    assert doc.page_info == "5 dòng"
    answer = next(row for row in chunks if "5 ngày" in row["text"])
    assert (answer["text"], answer["line_start"], answer["line_end"]) == ("Hạn nộp hồ sơ là 5 ngày.", 3, 3)

    path.write_bytes(separator.join(("Mở đầu", "", "Hạn nộp hồ sơ", "là 5 ngày.", ""))
                     .encode("utf-8-sig"))
    doc = read_document(path)
    answer = next(row for row in document_chunks(doc, CountingEncoder().count_tokens) if "5 ngày" in row["text"])
    assert (answer["line_start"], answer["line_end"]) == (3, 4)
    assert doc.sections[0][answer["char_start"]:answer["char_end"]] == answer["text"]


def test_long_paragraph_counts_local_windows_and_preserves_overlapping_source_spans():
    text = "word " * 10_000
    doc = Document("example", "long.txt", ".txt", b"", (text,))
    lengths = []

    def count(text):
        lengths.append(len(text))
        return len(text.split()) + 2

    chunks = document_chunks(doc, count)
    assert sum(lengths) < 10 * len(text)
    assert chunks[0]["char_start"] == 0 and chunks[-1]["char_end"] == len(text.rstrip())
    for left, right in zip(chunks, chunks[1:]):
        assert left["char_start"] < right["char_start"] < left["char_end"] < right["char_end"]
    for row in chunks:
        assert row["text"] == text[row["char_start"]:row["char_end"]]
        assert count(row["text"]) <= 256


def test_browser_hides_stale_results_when_an_import_selects_a_new_document(tmp_path, monkeypatch):
    pytest.importorskip("gradio")
    playwright = pytest.importorskip("playwright.sync_api")
    from apps.app import create_demo

    encoder = CountingEncoder()
    library = DocumentLibrary(tmp_path / "library", encoder)
    a = document(tmp_path / "A.txt", "Hạn nộp hồ sơ là 5 ngày.")
    b = document(tmp_path / "Quy chế (bản 2) [2026].txt", "Hạn nộp hồ sơ là 10 ngày.")
    broken = document(tmp_path / "C.txt", "Hạn nộp hồ sơ là 20 ngày.")
    library.add(a)
    indexing, allow_import = Event(), Event()
    searching, allow_search = Event(), Event()
    write_index, encode = library._write_index, encoder.encode

    def blocked_index(path, doc):
        if doc.id == broken.id:
            raise LibraryError("Không thể nhập C.txt.")
        indexing.set()
        assert allow_import.wait(30)
        write_index(path, doc)

    def blocked_query(texts, batch_size):
        if texts == ["Chậm: hạn nộp hồ sơ?"]:
            searching.set()
            assert allow_search.wait(30)
        return encode(texts, batch_size)

    monkeypatch.setattr(library, "_write_index", blocked_index)
    monkeypatch.setattr(encoder, "encode", blocked_query)
    monkeypatch.setenv("GRADIO_ANALYTICS_ENABLED", "False")
    demo = create_demo(None, weight=0.6, library=library)
    with playwright.sync_playwright() as engine:
        try:
            browser = engine.chromium.launch(channel="chrome")
        except playwright.Error as exc:
            if "distribution 'chrome' is not found" in str(exc):
                pytest.skip("Chrome is required for the document library browser regression")
            raise
        try:
            _, url, _ = demo.launch(server_name="127.0.0.1", prevent_thread_lock=True, quiet=True)
            page = browser.new_page()
            page.add_init_script("""
                const nativeFetch = window.fetch;
                window.fetch = (url, options) => {
                    if (!String(url).endsWith('/gradio_api/run/search_document')) return nativeFetch(url, options);
                    const {signal, ...request} = options;
                    return nativeFetch(url, request);
                };
                """)
            page.goto(url)
            page.get_by_role("tab", name="Tài liệu của tôi").click()
            picker = page.locator("#library-document input")
            question = page.locator("#library-question textarea")
            shown = page.locator(".library-response:visible")
            playwright.expect(picker).to_have_value("A.txt")

            second = browser.new_page()
            second.goto(url)
            second.get_by_role("tab", name="Tài liệu của tôi").click()
            playwright.expect(second.locator("#library-document input")).to_have_value("A.txt")

            add = page.get_by_role("button", name="Lập chỉ mục", exact=True)

            def upload(doc):
                page.get_by_role("button", name="+ Thêm tài liệu").click()
                page.locator("#library-upload input[type=file]").set_input_files(tmp_path / doc.name)
                playwright.expect(add).to_be_enabled()
                playwright.expect(page.locator("#library-upload strong")).to_have_text(doc.name)
                add.click()

            upload(broken)
            playwright.expect(page.locator("#library-import-status")).to_contain_text("Không thể nhập C.txt.")
            playwright.expect(picker).to_have_value("A.txt")
            question.fill("Hạn nộp hồ sơ?")
            question.press("Enter")
            playwright.expect(shown).to_contain_text("5 ngày")
            page.get_by_role("button", name="Hủy", exact=True).click()
            playwright.expect(picker).to_have_value("A.txt")
            playwright.expect(shown).to_contain_text("5 ngày")

            upload(b)
            assert indexing.wait(10)
            playwright.expect(add).to_be_disabled()
            upload_panel = page.locator("#library-upload")
            playwright.expect(upload_panel).to_have_attribute("inert", "")
            clear = upload_panel.get_by_role("button", name="Clear")
            playwright.expect(clear).to_have_count(0)
            question.focus()
            page.keyboard.press("Shift+Tab")
            assert not upload_panel.evaluate("panel => panel.contains(document.activeElement)")
            previous = shown.get_attribute("data-request")
            question.press("Enter")
            playwright.expect(shown).to_contain_text("5 ngày")
            playwright.expect(shown).not_to_have_attribute("data-request", previous)

            allow_import.set()
            playwright.expect(picker).to_have_value(b.name)
            playwright.expect(page.locator("#library-import-status")).to_contain_text("Đã thêm tài liệu")
            playwright.expect(shown).to_have_count(0)
            playwright.expect(question).to_have_value("Hạn nộp hồ sơ?")
            question.press("Enter")
            playwright.expect(shown).to_contain_text("10 ngày")
            playwright.expect(shown).to_have_attribute("data-document", b.id)
            playwright.expect(second.locator("#library-document input")).to_have_value("A.txt")
            playwright.expect(second.locator(".library-response:visible")).to_have_count(0)

            def choose(name):
                picker.click()
                page.get_by_role("option", name=name, exact=True).click()
                playwright.expect(picker).to_have_value(name)

            choose("A.txt")
            playwright.expect(page.locator("#library-import-status")).to_be_hidden()
            question.fill("Chậm: hạn nộp hồ sơ?")
            question.press("Enter")
            assert searching.wait(10)
            choose(b.name)
            choose("A.txt")
            with page.expect_response(lambda response: response.url.endswith("/run/search_document")) as late:
                allow_search.set()
            assert late.value.ok
            late.value.finished()
            playwright.expect(page.locator("#library-response")).to_be_empty()
            playwright.expect(shown).to_have_count(0)

            searching.clear()
            allow_search.clear()
            question.press("Enter")
            assert searching.wait(10)
            page.get_by_text("Quản lý tài liệu", exact=True).click()
            page.get_by_role("button", name="Lập lại chỉ mục", exact=True).click()
            playwright.expect(page.locator("#library-import-status")).to_contain_text("Đã lập lại chỉ mục")
            with page.expect_response(lambda response: response.url.endswith("/run/search_document")) as late:
                allow_search.set()
            assert late.value.ok
            late.value.finished()
            playwright.expect(page.locator("#library-response")).to_be_empty()
            question.press("Enter")
            playwright.expect(shown).to_have_attribute("data-document", a.id)
            playwright.expect(shown).to_contain_text("5 ngày")
        finally:
            allow_import.set()
            allow_search.set()
            demo.close()
            browser.close()


@pytest.mark.parametrize("endpoint", ["join", "data", "data-body"])
def test_browser_retries_txt_import_by_keyboard_after_one_connection_failure(tmp_path, monkeypatch, endpoint):
    pytest.importorskip("gradio")
    playwright = pytest.importorskip("playwright.sync_api")
    from apps.app import create_demo

    a = document(tmp_path / "A.txt", "Hạn nộp hồ sơ là 5 ngày.")
    b = document(tmp_path / "B.txt", "Hạn nộp hồ sơ là 10 ngày.")
    library = DocumentLibrary(tmp_path / "library", CountingEncoder())
    library.add(a)
    stored = Event()
    add_document = library.add

    def record_import(doc):
        result = add_document(doc)
        if doc.id == b.id:
            stored.set()
        return result

    monkeypatch.setattr(library, "add", record_import)
    monkeypatch.setenv("GRADIO_ANALYTICS_ENABLED", "False")
    demo = create_demo(None, weight=0.6, library=library)
    with playwright.sync_playwright() as engine:
        try:
            browser = engine.chromium.launch(channel="chrome")
        except playwright.Error as exc:
            if "distribution 'chrome' is not found" in str(exc):
                pytest.skip("Chrome is required for the document library browser regression")
            raise
        try:
            _, url, _ = demo.launch(server_name="127.0.0.1", prevent_thread_lock=True, quiet=True)
            page = browser.new_page(viewport={"width": 320, "height": 740})
            if endpoint == "data-body":
                # Keep the real HTTP 200 and first SSE bytes, then fail a subsequent body read.
                page.add_init_script("""(() => {
                    const fetchRequest = window.fetch.bind(window);
                    window.fetch = async (input, init) => {
                        const url = new URL(input instanceof Request ? input.url : input, location.href);
                        const response = await fetchRequest(input, init);
                        if (!window.breakImportStream || !url.pathname.endsWith('/queue/data')) return response;
                        window.breakImportStream = false;
                        const reader = response.clone().body.getReader();
                        const first = await reader.read();
                        return new Response(new ReadableStream({
                            start(controller) {
                                controller.enqueue(first.value);
                                window.dropImportBody = () => controller.error(new TypeError('Connection lost'));
                            }
                        }), {status: response.status, headers: response.headers});
                    };
                })();""")
            page.goto(url)
            page.get_by_role("tab", name="Tài liệu của tôi").click()
            panel = page.locator("#library-tab")
            picker = panel.locator("#library-document input")
            playwright.expect(picker).to_have_value(a.name)
            panel.get_by_role("button", name="+ Thêm tài liệu").click()
            upload = panel.locator("#library-upload")
            upload.locator("input[type=file]").set_input_files(tmp_path / b.name)
            preview = upload.locator("strong")
            button = upload.get_by_role("button", name="Lập chỉ mục", exact=True)
            playwright.expect(preview).to_have_text(b.name)
            playwright.expect(button).to_be_enabled()

            queue = f"/gradio_api/queue/{'data' if endpoint == 'data-body' else endpoint}"
            if endpoint == "data-body":
                page.evaluate("window.breakImportStream = true")
                with page.expect_response(lambda response: queue in response.url) as stream:
                    button.click()
                assert stream.value.status == 200
                page.wait_for_function("typeof window.dropImportBody === 'function'", timeout=10000)
                assert stored.wait(10)
                page.evaluate("window.dropImportBody()")
            else:
                page.route(f"**{queue}*", lambda route: route.abort("internetdisconnected"), times=1)
                with page.expect_event("requestfailed", lambda request: queue in request.url
                                       and request.failure == "net::ERR_INTERNET_DISCONNECTED"):
                    if endpoint == "data":
                        with page.expect_response(lambda response: "/queue/join" in response.url
                                                  and response.request.method == "POST") as joined:
                            button.click()
                        assert joined.value.status == 200
                    else:
                        button.click()
            if endpoint != "join":
                assert stored.wait(10)
            message = panel.get_by_role("status").filter(has_text="Nhấn Lập chỉ mục để thử lại.")
            playwright.expect(message).to_contain_text("Không nhận được kết quả lập chỉ mục.")
            playwright.expect(preview).to_have_text(b.name)
            playwright.expect(picker).to_have_value(a.name)
            present = [a.id] if endpoint == "join" else [a.id, b.id]
            assert sorted(item["id"] for item in library.catalog()) == sorted(present)
            playwright.expect(button).to_be_enabled()
            playwright.expect(button).to_be_focused()

            page.keyboard.press("Enter")
            playwright.expect(picker).to_have_value(b.name)
            result = "Đã thêm tài liệu" if endpoint == "join" else "Tệp này đã có trong thư viện. Đã chọn bản lưu"
            playwright.expect(panel.get_by_role("status").filter(has_text=result)).to_be_visible()
            playwright.expect(message).to_have_count(0)
            assert sorted(item["id"] for item in library.catalog()) == sorted((a.id, b.id))
            picker.click()
            playwright.expect(panel.get_by_role("option", name=b.name, exact=True)).to_have_count(1)
            page.keyboard.press("Escape")
            question = panel.locator("#library-question textarea")
            question.fill("Hạn nộp hồ sơ?")
            question.press("Enter")
            playwright.expect(panel.locator(".library-response:visible")).to_contain_text("10 ngày")
        finally:
            demo.close()
            browser.close()


@pytest.mark.parametrize("has_d1", [False, True], ids=["without-d1", "with-d1"])
def test_browser_cli_source_tabs_and_keyboard_disclosure(tmp_path, monkeypatch, has_d1):
    gr = pytest.importorskip("gradio")
    playwright = pytest.importorskip("playwright.sync_api")
    import torch
    from apps import app

    monkeypatch.chdir(tmp_path)
    hcmus_path = tmp_path / "hcmus.jsonl"
    hcmus_path.write_text("\n".join(json.dumps({
        "article_id": f"article-{i}", "chunk_id": f"chunk-{i}", "topic_id": i % 26, "text": "Nội dung.",
    }) for i in range(51)), encoding="utf-8")
    if has_d1:
        d1_path = tmp_path / "outputs/d1-test/inputs/corpus.jsonl"
        d1_path.parent.mkdir(parents=True)
        d1_path.write_text(json.dumps({
            "doc_id": "virhe4qa", "article_id": "uit:1", "chunk_id": "uit:1:0000",
            "article": 1, "article_title": "Thủ tục", "clause": 1,
            "text": "Sinh viên nộp đơn.", "char_start": 0, "char_end": 16,
        }), encoding="utf-8")
    encoder = CountingEncoder()
    doc = document(tmp_path / "Hồ sơ.txt", "Hạn nộp hồ sơ là 5 ngày.")
    DocumentLibrary(tmp_path / "outputs/document-library", encoder).add(doc)
    monkeypatch.setattr(torch, "set_num_threads", lambda _threads: None)
    monkeypatch.setattr(app, "verify_snapshot", lambda _path: None)
    monkeypatch.setattr(app, "SimCSEEncoder", lambda _path, _device: encoder)
    monkeypatch.setattr(sys, "argv", ["app.py", "--corpus", str(hcmus_path), "--model-path", "fixture"])
    monkeypatch.setenv("GRADIO_ANALYTICS_ENABLED", "False")
    launched = []
    real_launch = gr.Blocks.launch

    def launch(demo, **kwargs):
        _, url, _ = real_launch(demo, prevent_thread_lock=True, quiet=True, **kwargs)
        launched.append((demo, url))

    monkeypatch.setattr(gr.Blocks, "launch", launch)
    with playwright.sync_playwright() as engine:
        try:
            browser = engine.chromium.launch(channel="chrome")
        except playwright.Error as exc:
            if "distribution 'chrome' is not found" in str(exc):
                pytest.skip("Chrome is required for the document library browser regression")
            raise
        try:
            app.main()
            _, url = launched[0]
            desktop = browser.new_page(viewport={"width": 1440, "height": 960}, locale="vi-VN")
            desktop.goto(url)
            desktop_sources = desktop.locator("#source-tabs > .tab-wrapper > [role=tablist]")
            expected = ["HCMUS", "Quy chế UIT (ViRHE4QA)", "Tài liệu của tôi"] if has_d1 else ["HCMUS", "Tài liệu của tôi"]
            playwright.expect(desktop_sources.get_by_role("tab")).to_have_text(expected)
            playwright.expect(desktop_sources.get_by_role("tab", name="HCMUS")).to_have_attribute("aria-selected", "true")
            playwright.expect(desktop.get_by_role("button", name="Các nguồn tra cứu khác")).to_have_count(0)
            library_tab = desktop_sources.get_by_role("tab", name="Tài liệu của tôi")
            library_tab.press("Enter")
            playwright.expect(library_tab).to_have_attribute("aria-selected", "true")
            playwright.expect(desktop.get_by_role("textbox", name="Câu hỏi về tài liệu")).to_be_visible()
            playwright.expect(desktop.locator("#d1-results")).to_have_count(int(has_d1))
            if not has_d1:
                return

            phone = browser.new_page(viewport={"width": 320, "height": 740}, locale="vi-VN")
            phone.goto(url)
            sources = phone.locator("#source-tabs > .tab-wrapper")
            hcmus = sources.get_by_role("tab", name="HCMUS")
            d1 = sources.get_by_role("tab", name="Quy chế UIT (ViRHE4QA)")
            toggle = sources.get_by_role("button", name="Các nguồn tra cứu khác")
            hcmus.focus()
            phone.keyboard.press("Tab")
            playwright.expect(d1).to_be_focused()
            phone.keyboard.press("Tab")
            playwright.expect(toggle).to_be_focused()
            playwright.expect(toggle).to_have_css("outline-style", "solid")
            playwright.expect(toggle).to_have_attribute("aria-expanded", "false")
            other_sources = sources.locator("#source-tabs-overflow")
            playwright.expect(toggle).to_have_attribute("aria-controls", "source-tabs-overflow")
            playwright.expect(other_sources).to_be_hidden()
            phone.keyboard.press("Enter")
            playwright.expect(toggle).to_have_attribute("aria-expanded", "true")
            phone.keyboard.press("Space")
            playwright.expect(toggle).to_have_attribute("aria-expanded", "false")
            phone.keyboard.press("Enter")
            phone.keyboard.press("Tab")
            playwright.expect(other_sources.get_by_role("button", name="Tài liệu của tôi")).to_be_focused()
            phone.keyboard.press("Enter")
            playwright.expect(toggle).to_have_attribute("aria-expanded", "false")
            playwright.expect(toggle).to_be_focused()

            def tab_to(target, key):
                for _ in range(12):
                    if target.evaluate("element => element === document.activeElement"):
                        break
                    phone.keyboard.press(key)
                playwright.expect(target).to_be_focused()

            question = phone.get_by_role("textbox", name="Câu hỏi về tài liệu")
            playwright.expect(question).to_be_visible()
            tab_to(question, "Tab")
            phone.keyboard.insert_text("Hạn nộp hồ sơ?")
            phone.keyboard.press("Enter")
            playwright.expect(phone.locator(".library-response:visible")).to_contain_text("5 ngày")
            tab_to(hcmus, "Shift+Tab")
            phone.keyboard.press("Enter")
            playwright.expect(hcmus).to_have_attribute("aria-selected", "true")
            playwright.expect(question).to_be_hidden()
        finally:
            for demo, _ in launched:
                demo.close()
            browser.close()
