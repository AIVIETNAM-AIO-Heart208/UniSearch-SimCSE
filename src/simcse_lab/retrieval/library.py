"""Read local documents and persist reusable retrieval indexes."""

from __future__ import annotations

import json
import re
from bisect import bisect_right
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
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
INDEX_VERSION = 3
_ID = re.compile(r"[a-f0-9]{64}")
_ARTICLE = re.compile(r"Điều\s+(\d+)([a-z])?(?:\s*[.:–—-]\s*(.*))?", re.IGNORECASE)
_SECTION = re.compile(
    r"(?:Chương\s+(?:\d+|[IVXLCDM]+)|Phụ\s+lục(?:\s+(?:\d+|[IVXLCDM]+|[A-Z]))?)"
    r"(?:\s*[.:–—-]\s*.*)?",
    re.IGNORECASE,
)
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

    @property
    def page_info(self):
        if self.suffix == ".pdf":
            return f"{sum(bool(page.strip()) for page in self.sections)}/{len(self.sections)} trang có chữ"
        return f"{len(self.sections[0].splitlines())} dòng"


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
            for page in reader.pages:
                body = page.extract_text() or ""
                characters += len(body)
                if characters > MAX_CHARACTERS:
                    raise LibraryError("Văn bản vượt 500.000 ký tự. Hãy chia tài liệu rồi nhập lại.")
                pages.append(body)
            sections = tuple(pages)
        except LibraryError:
            raise
        except (PyPdfError, OSError, ValueError, TypeError, RecursionError) as exc:
            raise LibraryError("Không đọc được PDF. Hãy kiểm tra tệp rồi thử lại.") from exc
    if not any(section.strip() for section in sections):
        raise LibraryError("Tài liệu chưa có lớp chữ đọc được. Hãy chọn bản có thể sao chép văn bản.")
    if sum(map(len, sections)) > MAX_CHARACTERS:
        raise LibraryError("Văn bản vượt 500.000 ký tự. Hãy chia tài liệu rồi nhập lại.")
    return Document(sha256(raw).hexdigest(), filename, suffix, raw, sections)


def document_chunks(document, count_tokens):
    chunks = []
    article_id = None
    article = None
    title = ""
    clause = None
    for page, text in enumerate(document.sections, 1):
        # Recognize structure on normalized lines while keeping offsets in the original text.
        boundaries = [(0, article_id, article, title, clause)]
        line_starts = []
        offset = 0
        for line in text.splitlines(keepends=True):
            line_starts.append(offset)
            start = offset
            offset += len(line)
            label = normalize("NFC", line.strip())
            heading = _ARTICLE.fullmatch(label)
            if heading is not None:
                article_id = f"{document.id}:{page}:{start}"
                article = f"{heading[1]}{heading[2].lower()}" if heading[2] else int(heading[1])
                title = heading[3] or ""
                clause = None
            elif _SECTION.fullmatch(label) or _UNKNOWN_ARTICLE.fullmatch(label):
                article_id, article, title, clause = None, None, "", None
            elif article_id and (number := _CLAUSE.match(label)):
                clause = int(number[1])
            elif not article_id and not label:
                start = offset
            else:
                continue
            boundaries.append((start, article_id, article, title, clause))

        ends = [boundary[0] for boundary in boundaries[1:]] + [len(text)]
        for (start, group, number, heading, subnumber), end in zip(boundaries, ends):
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
        np.savez_compressed(destination, payload=json.dumps(payload, ensure_ascii=False), vectors=index.vectors)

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
                if current["suffix"] != metadata["suffix"] or current["name"] == metadata["name"]:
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
                self._verified_original(self.metadata(doc_id))
                fresh.replace(folder / "index.npz")

    def load(self, doc_id):
        with self._lock:
            item = self.metadata(doc_id)
            self._verified_original(item)
            return item, self._load_index(item)

    def _load_index(self, item):
        doc_id = item["id"]
        try:
            with np.load(self._folder(doc_id) / "index.npz", allow_pickle=False) as saved:
                payload, vectors = json.loads(saved["payload"].item()), saved["vectors"]
            chunks, terms = payload["chunks"], payload["terms"]
            required = {"chunk_id", "article_id", "article", "clause", "text", "page", "line_start", "line_end"}
            if any(not isinstance(row, dict) or not required <= row.keys() for row in chunks):
                raise ValueError("Invalid chunk metadata")
            ids = [row["chunk_id"] for row in chunks]
            width = getattr(self.encoder, "embedding_size", 768)
            if (payload["version"] != INDEX_VERSION or payload["revision"] != self.revision
                    or payload["suffix"] != item["suffix"]
                    or not ids or ids != payload["ids"] or len(ids) != len(set(ids))
                    or any(not isinstance(key, str) or not key.startswith(doc_id + ":") for key in ids)
                    or len(terms) != len(chunks) or not all(isinstance(t, list) for t in terms)
                    or vectors.shape != (len(chunks), width) or vectors.dtype.kind != "f"
                    or not np.isfinite(vectors).all()
                    or not np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-4)):
                raise ValueError("Incompatible index")
            return RetrievalIndex(chunks, self.encoder, terms=terms, vectors=vectors)
        except (OSError, ValueError, KeyError, TypeError, EOFError, BadZipFile) as exc:
            raise LibraryError(f"Chỉ mục của «{item['name']}» cần cập nhật. Hãy bấm Lập lại chỉ mục.") from exc
