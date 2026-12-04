from concurrent.futures import ThreadPoolExecutor
from threading import Event
import unicodedata

import numpy as np
import pytest

from apps.document_library import library_pdf_route, render_matches
from simcse_lab.retrieval import library as library_module
from simcse_lab.retrieval.library import Document, DocumentLibrary, LibraryError, document_chunks, read_document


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
                           scale_single_article_chunks=True)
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


def test_previous_index_can_be_rebuilt_and_loaded_after_restart(tmp_path, monkeypatch):
    doc = document(tmp_path / "test.txt", "Hạn nộp hồ sơ là 5 ngày.")
    library = DocumentLibrary(tmp_path / "library", CountingEncoder())
    with monkeypatch.context() as patch:
        patch.setattr(library_module, "INDEX_VERSION", 2)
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


def two_page_pdf(path, days=5):
    pypdf = pytest.importorskip("pypdf")
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    writer = pypdf.PdfWriter()
    writer.add_blank_page(180, 180)
    page = writer.add_blank_page(180, 180)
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
    stream.set_data(f"BT /F1 12 Tf 15 90 Td (File deadline: {days} days.) Tj ET".encode("ascii"))
    page[NameObject("/Contents")] = stream
    writer.write(path)
    return path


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
            previous = page.locator(".library-response").get_attribute("data-request")
            question.press("Enter")
            assert searching.wait(10)
            choose(b.name)
            choose("A.txt")
            allow_search.set()
            page.wait_for_function(
                """old => {
                    const response = document.querySelector(".library-response");
                    return response && response.dataset.request !== old;
                }""", arg=previous,
            )
            playwright.expect(shown).to_have_count(0)
        finally:
            allow_import.set()
            allow_search.set()
            demo.close()
            browser.close()
