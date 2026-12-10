"""Read local documents and persist reusable retrieval indexes."""

from __future__ import annotations

import json
import re
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO, StringIO
from itertools import accumulate
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import RLock
from unicodedata import normalize
from zipfile import BadZipFile

import numpy as np

from simcse_lab.model.encoders import MAX_LENGTH, REVISION
from .ingest import _CLAUSE, chunk_spans
from .search import RetrievalIndex

MAX_BYTES = 15 * 1024 * 1024
MAX_PAGES = 150
MAX_CHUNKS = 1200
MAX_CHARACTERS = 500_000
INDEX_VERSION = 6
_ID = re.compile(r"[a-f0-9]{64}")
_ARTICLE = re.compile(r"Điều\s+(\d+)([a-z])?(?:\s*[.:–—-]\s*(.*))?", re.IGNORECASE)
_SECTION = re.compile(
    r"(?:Chương\s+(?:\d+|[IVXLCDM]+)|Phụ\s+lục(?:\s+(?:\d+|[IVXLCDM]+|[A-Z]))?)"
    r"(?:\s*[.:–—-]\s*.*)?",
    re.IGNORECASE,
)
_TITLED_APPENDIX = re.compile(r"Phụ\s+lục\s+(?:\d+|[IVXLCDM]+|[A-Z])\s+(?P<title>\S.*)", re.IGNORECASE)
_UNKNOWN_ARTICLE = re.compile(r"Điều\s+\d+[^\s]*\s*[.:–—-].*", re.IGNORECASE)


class LibraryError(ValueError):
    """An error that can be shown to the document owner."""


@dataclass(frozen=True)
class Document:
    id: str
    name: str
    suffix: str
    raw: bytes
    sections: tuple[str, ...]
    page_body_ranges: tuple[tuple[tuple[int, int], ...], ...] = ()

    def body_ranges(self, section_index: int) -> tuple[tuple[int, int], ...]:
        """Return contiguous content ranges within the original extracted section."""
        if self.page_body_ranges:
            return self.page_body_ranges[section_index]
        return ((0, len(self.sections[section_index])),)

    @property
    def page_info(self):
        if self.suffix == ".pdf":
            count = sum(any(page[start:end].strip() for start, end in self.body_ranges(i))
                        for i, page in enumerate(self.sections))
            return f"{count}/{len(self.sections)} trang có chữ"
        return f'{sum(1 for _ in StringIO(self.sections[0], newline=""))} dòng'


def _pdf_page_text(page, page_number: int) -> tuple[str, tuple[tuple[int, int], ...]]:
    marker = str(page_number)
    box = page.cropbox
    rotation = page.rotation % 360
    width, height = float(box.width), float(box.height)
    fragments = []
    offset = 0
    margin_numbers = set()

    def visit(fragment, cm, tm, _font, _font_size):
        nonlocal offset
        start = offset
        offset += len(fragment)
        fragments.append(fragment)
        if fragment.strip() != marker or width <= 0 or height <= 0:
            return
        # Map the text origin into the visible page before checking its margins.
        if rotation in (90, 270):
            x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
            position = (x - float(box.left)) / width
        else:
            y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
            position = (y - float(box.bottom)) / height
        if rotation in (90, 180):
            position = 1 - position
        if 0 <= position <= 0.08 or 0.92 <= position <= 1:
            margin_numbers.add(start + len(fragment) - len(fragment.lstrip()))

    text = page.extract_text(visitor_text=visit) or ""
    if not margin_numbers or "".join(fragments) != text:
        return text, ((0, len(text)),)
    # A margin position must refer to the same standalone line in the extracted text.
    ranges = []
    start = 0
    for line in re.finditer(rf"(?m)^[^\S\r\n]*({marker})[^\S\r\n]*(?:\r\n?|\n|$)", text):
        if line.start(1) in margin_numbers:
            if start < line.start():
                ranges.append((start, line.start()))
            start = line.end()
    if start < len(text):
        ranges.append((start, len(text)))
    return text, tuple(ranges)


def read_document(path, name=None):
    filename = (name or path.name).replace("\\", "/").rsplit("/", 1)[-1]
    suffix = Path(filename).suffix.lower()
    if suffix not in {".pdf", ".txt"}:
        raise LibraryError("Chọn tài liệu PDF hoặc TXT UTF-8.")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise LibraryError("Tệp vượt giới hạn 15 MiB. Hãy chia tệp thành phần nhỏ hơn.")
    if not raw:
        raise LibraryError("Tệp rỗng. Hãy chọn tài liệu có nội dung.")
    page_body_ranges = []
    if suffix == ".txt":
        try:
            body = raw.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise LibraryError("Hãy lưu tệp TXT dưới dạng UTF-8 rồi thử lại.") from exc
        if "\x00" in body:
            raise LibraryError("Hãy chọn tệp văn bản TXT UTF-8.")
        sections = (body,)
    else:
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError

        try:
            reader = PdfReader(BytesIO(raw))
            if reader.is_encrypted:
                raise LibraryError("PDF đang khóa. Hãy chọn bản đã mở khóa.")
            if len(reader.pages) > MAX_PAGES:
                raise LibraryError("PDF vượt giới hạn 150 trang. Hãy chia tệp rồi thử lại.")
            pages = []
            characters = 0
            for page_number, page in enumerate(reader.pages, 1):
                body, ranges = _pdf_page_text(page, page_number)
                characters += len(body)
                if characters > MAX_CHARACTERS:
                    raise LibraryError("Văn bản vượt 500.000 ký tự. Hãy chia tài liệu rồi nhập lại.")
                pages.append(body)
                page_body_ranges.append(ranges)
            sections = tuple(pages)
        except LibraryError:
            raise
        except (PyPdfError, OSError, ValueError, TypeError, RecursionError) as exc:
            raise LibraryError("Không đọc được PDF. Hãy kiểm tra tệp rồi thử lại.") from exc
    document = Document(sha256(raw).hexdigest(), filename, suffix, raw, sections, tuple(page_body_ranges))
    if not any(section[start:end].strip()
               for i, section in enumerate(sections) for start, end in document.body_ranges(i)):
        raise LibraryError("Tài liệu chưa có lớp chữ đọc được. Hãy chọn bản có thể sao chép văn bản.")
    if sum(map(len, sections)) > MAX_CHARACTERS:
        raise LibraryError("Văn bản vượt 500.000 ký tự. Hãy chia tài liệu rồi nhập lại.")
    return document


def _is_section_heading(label: str) -> bool:
    if _SECTION.fullmatch(label):
        return True
    appendix = _TITLED_APPENDIX.fullmatch(label)
    return appendix is not None and appendix["title"][0].isupper()


def _document_segments(document: Document):
    """Yield original body ranges and the structure carried across physical pages."""
    article_id = None
    article = None
    title = ""
    clause = None
    clause_start = None
    for page, text in enumerate(document.sections, 1):
        lines = StringIO(text, newline="") if document.suffix == ".txt" else text.splitlines(keepends=True)
        line_starts = list(accumulate(map(len, lines), initial=0))
        segments = []
        for body_start, body_end in document.body_ranges(page - 1):
            # An excluded line splits excerpts while leaving the article and clause in force.
            boundaries = [(body_start, article_id, article, title, clause, clause_start)]
            first = bisect_left(line_starts, body_start)
            last = bisect_left(line_starts, body_end)
            for line_index in range(first, last):
                start, end = line_starts[line_index:line_index + 2]
                label = normalize("NFC", text[start:end].strip())
                heading = _ARTICLE.fullmatch(label)
                if heading is not None:
                    article_id = f"{document.id}:{page}:{start}"
                    article = f"{heading[1]}{heading[2].lower()}" if heading[2] else int(heading[1])
                    title = heading[3] or ""
                    clause, clause_start = None, None
                elif _is_section_heading(label) or _UNKNOWN_ARTICLE.fullmatch(label):
                    article_id, article, title, clause = None, None, "", None
                    clause_start = None
                elif article_id and (number := _CLAUSE.match(label)):
                    clause = int(number[1])
                    clause_start = page, start
                elif not article_id and not label:
                    start = end
                else:
                    continue
                boundaries.append((start, article_id, article, title, clause, clause_start))
            ends = [boundary[0] for boundary in boundaries[1:]] + [body_end]
            segments.extend(zip(boundaries, ends))

        yield page, text, line_starts, segments


def document_chunks(document, count_tokens):
    chunks = []
    for page, text, line_starts, segments in _document_segments(document):
        for (start, group, number, heading, subnumber, _), end in segments:
            try:
                spans = chunk_spans(text, start, end, count_tokens, MAX_LENGTH, bounded=True)
                for begin, stop in spans:
                    chunks.append(dict(
                        chunk_id=f"{document.id}:{len(chunks):06d}",
                        article_id=group or f"{document.id}:{page}:{start}",
                        article=number, title=heading, clause=subnumber, text=text[begin:stop],
                        char_start=begin, char_end=stop, page=page if document.suffix == ".pdf" else None,
                        line_start=bisect_right(line_starts, begin), line_end=bisect_right(line_starts, stop - 1),
                    ))
                    if len(chunks) > MAX_CHUNKS:
                        raise LibraryError("Tài liệu vượt giới hạn 1.200 đoạn. Hãy chia tệp rồi thử lại.")
            except LibraryError:
                raise
            except ValueError as exc:
                raise LibraryError("Có một từ vượt giới hạn 256 token. Hãy chỉnh tài liệu rồi nhập lại.") from exc
    return chunks


@dataclass(frozen=True)
class ClauseExcerpt:
    text: str
    first: int
    last: int


def document_clause_excerpts(document: Document, chunks: list[dict]) -> dict[str, ClauseExcerpt]:
    """Resolve complete clause occurrences against exact spans in the extracted source."""
    if not chunks:
        return {}
    pdf = document.suffix == ".pdf"
    parts = {}
    anchors = {}
    incomplete = set()
    current_clause = None
    for page, text, line_starts, segments in _document_segments(document):
        readable = False
        for (start, article_id, _, _, clause, clause_start), end in segments:
            body = text[start:end].rstrip()
            if not body.strip():
                continue
            readable = True
            current_clause = clause_start
            if clause_start is None:
                continue
            first = page if pdf else bisect_right(line_starts, start + len(body) - len(body.lstrip()))
            last = page if pdf else bisect_right(line_starts, start + len(body) - 1)
            parts.setdefault(clause_start, []).append(ClauseExcerpt(body.strip(), first, last))
            for chunk in chunks:
                left, right = chunk["char_start"], chunk["char_end"]
                if ((chunk["page"] or 1) == page and chunk["article_id"] == article_id and chunk["clause"] == clause
                        and start <= left < right <= end and text[left:right] == chunk["text"]):
                    anchors[chunk["chunk_id"]] = clause_start
        if pdf and not readable and current_clause is not None:
            incomplete.add(current_clause)
    return {
        chunk_id: ClauseExcerpt("\n\n".join(part.text for part in parts[key]), parts[key][0].first, parts[key][-1].last)
        for chunk_id, key in anchors.items() if key not in incomplete
    }


def _index_checksum(payload: str, vectors: np.ndarray) -> str:
    digest = sha256(payload.encode("utf-8"))
    digest.update(vectors.tobytes())
    return digest.hexdigest()


def _valid_chunk(row: dict, doc_id: str, suffix: str) -> bool:
    if not isinstance(row, dict):
        return False
    for key in ("chunk_id", "article_id"):
        if not isinstance(row[key], str) or not row[key].startswith(doc_id + ":"):
            return False
    article, clause, page = row["article"], row["clause"], row["page"]
    if article is not None and type(article) not in (int, str):
        return False
    if clause is not None and (type(clause) is not int or clause < 0):
        return False
    if suffix == ".pdf":
        if type(page) is not int or not 1 <= page <= MAX_PAGES:
            return False
    elif page is not None:
        return False
    first, last = row["line_start"], row["line_end"]
    begin, end = row["char_start"], row["char_end"]
    return (
        type(first) is int and type(last) is int and 1 <= first <= last <= MAX_CHARACTERS
        and type(begin) is int and type(end) is int and 0 <= begin < end <= MAX_CHARACTERS
        and isinstance(row["text"], str) and len(row["text"]) == end - begin
    )


class DocumentLibrary:
    def __init__(self, root, encoder, revision=REVISION):
        self.root = root.resolve()
        self.encoder = encoder
        self.revision = revision
        self._lock = RLock()

    def _folder(self, doc_id):
        if not isinstance(doc_id, str) or not _ID.fullmatch(doc_id):
            raise LibraryError("Hãy chọn một tài liệu trong thư viện.")
        folder = self.root / doc_id
        if folder.resolve() != folder:
            raise LibraryError("Vị trí lưu tài liệu không hợp lệ.")
        return folder

    def catalog(self):
        entries = []
        for folder in self.root.glob("*"):
            if not _ID.fullmatch(folder.name):
                continue
            try:
                entries.append(self.metadata(folder.name))
            except LibraryError:
                continue
        return sorted(entries, key=lambda item: (item["name"].casefold(), item["id"]))

    def metadata(self, doc_id):
        try:
            item = json.loads((self._folder(doc_id) / "document.json").read_text(encoding="utf-8"))
            if (item["id"] != doc_id or item["suffix"] not in {".pdf", ".txt"}
                    or not isinstance(item["name"], str) or not isinstance(item["info"], str)):
                raise ValueError("Invalid metadata")
            return item
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise LibraryError("Không đọc được thông tin tài liệu. Hãy chọn tài liệu khác hoặc nhập lại.") from exc

    def _verified_original(self, item):
        path = self._folder(item["id"]) / f"original{item['suffix']}"
        try:
            if path.resolve() != path:
                raise OSError("Unexpected source path")
            with path.open("rb") as stream:
                raw = stream.read(MAX_BYTES + 1)
        except OSError as exc:
            raise LibraryError("Thiếu tệp gốc. Hãy nhập lại đúng tài liệu ban đầu.") from exc
        if len(raw) > MAX_BYTES or sha256(raw).hexdigest() != item["id"]:
            raise LibraryError("Tệp gốc đã thay đổi. Hãy nhập lại đúng tài liệu ban đầu.")
        return path, raw

    def original(self, doc_id):
        with self._lock:
            return self._verified_original(self.metadata(doc_id))[0]

    def pdf_bytes(self, doc_id):
        with self._lock:
            item = self.metadata(doc_id)
            if item["suffix"] != ".pdf":
                raise LibraryError("Tài liệu này không phải PDF.")
            return self._verified_original(item)[1]

    def _write_index(self, destination, document):
        chunks = document_chunks(document, self.encoder.count_tokens)
        index = RetrievalIndex(chunks, self.encoder)
        payload = {"version": INDEX_VERSION, "revision": self.revision, "suffix": document.suffix,
                   "chunks": chunks, "terms": index.terms, "ids": list(index.by_chunk)}
        serialized = json.dumps(payload, ensure_ascii=False)
        np.savez_compressed(destination, payload=serialized, vectors=index.vectors,
                            checksum=_index_checksum(serialized, index.vectors))

    def add(self, document):
        folder = self._folder(document.id)
        self.root.mkdir(parents=True, exist_ok=True)
        metadata = {"id": document.id, "name": document.name, "suffix": document.suffix,
                    "info": document.page_info}
        with TemporaryDirectory(prefix=".import-", dir=self.root) as tmp:
            staged = Path(tmp) / "document"
            staged.mkdir()
            (staged / f"original{document.suffix}").write_bytes(document.raw)
            (staged / "document.json").write_text(json.dumps(metadata, ensure_ascii=False), encoding="utf-8")
            with self._lock:
                if folder.is_dir():
                    return self._restore(folder, metadata, staged)
            self._write_index(staged / "index.npz", document)
            with self._lock:
                try:
                    staged.rename(folder)
                except OSError:
                    if not folder.is_dir():
                        raise
                    return self._restore(folder, metadata, staged)
        return metadata, True

    def _restore(self, folder, metadata, staged):
        try:
            current = self.metadata(metadata["id"])
        except LibraryError:
            current = None
        if current:
            try:
                self._verified_original(current)
            except LibraryError:
                pass
            else:
                if current["suffix"] != metadata["suffix"] or current == metadata:
                    return current, False
                (staged / "document.json").replace(folder / "document.json")
                return metadata, False
        # The imported bytes match this folder's ID. Publish the source before its metadata.
        source = f"original{metadata['suffix']}"
        (staged / source).replace(folder / source)
        (staged / "document.json").replace(folder / "document.json")
        return metadata, False

    def rebuild(self, doc_id):
        with self._lock:
            item = self.metadata(doc_id)
            document = read_document(self._verified_original(item)[0], item["name"])
        if document.id != doc_id:
            raise LibraryError("Tệp gốc đã thay đổi. Hãy nhập lại tệp đó như một tài liệu mới.")
        folder = self._folder(doc_id)
        with TemporaryDirectory(prefix=".rebuild-", dir=folder) as tmp:
            fresh = Path(tmp) / "index.npz"
            self._write_index(fresh, document)
            with self._lock:
                current = self.metadata(doc_id)
                self._verified_original(current)
                fresh.replace(folder / "index.npz")
                if current["info"] != document.page_info:
                    current["info"] = document.page_info
                    updated = Path(tmp) / "document.json"
                    updated.write_text(json.dumps(current, ensure_ascii=False), encoding="utf-8")
                    updated.replace(folder / "document.json")

    def load(self, doc_id):
        with self._lock:
            item = self.metadata(doc_id)
            self._verified_original(item)
            return item, self._load_index(item)

    def _load_index(self, item):
        doc_id = item["id"]
        try:
            with np.load(self._folder(doc_id) / "index.npz", allow_pickle=False) as saved:
                serialized, vectors = saved["payload"].item(), saved["vectors"]
                if not isinstance(serialized, str) or saved["checksum"].item() != _index_checksum(serialized, vectors):
                    raise ValueError("Index checksum mismatch")
            payload = json.loads(serialized)
            chunks, terms = payload["chunks"], payload["terms"]
            if (not isinstance(chunks, list) or not 1 <= len(chunks) <= MAX_CHUNKS
                    or not all(_valid_chunk(row, doc_id, item["suffix"]) for row in chunks)):
                raise ValueError("Invalid chunk metadata")
            ids = [row["chunk_id"] for row in chunks]
            width = getattr(self.encoder, "embedding_size", 768)
            if (payload["version"] != INDEX_VERSION or payload["revision"] != self.revision
                    or payload["suffix"] != item["suffix"]
                    or ids != payload["ids"] or len(ids) != len(set(ids))
                    or not isinstance(terms, list) or len(terms) != len(chunks) or not any(terms)
                    or not all(isinstance(row, list) and all(isinstance(term, str) and term for term in row)
                               for row in terms)
                    or vectors.shape != (len(chunks), width) or vectors.dtype.kind != "f"
                    or not np.isfinite(vectors).all()
                    or not np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-4)):
                raise ValueError("Incompatible index")
            return RetrievalIndex(chunks, self.encoder, terms=terms, vectors=vectors)
        except (OSError, ValueError, KeyError, TypeError, EOFError, BadZipFile) as exc:
            raise LibraryError(f"Chỉ mục của «{item['name']}» cần cập nhật. Hãy bấm Lập lại chỉ mục.") from exc
