"""Build the private Lab 03 submission, or verify every file in an existing ZIP."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import subprocess
import time
from io import BytesIO
from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile
from typing import BinaryIO
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
DELIVERY = ROOT / "outputs/submission"
ARCHIVE = DELIVERY / "[Group14].zip"
PREPARED = DELIVERY / "Ho-so-cho-video.zip"
TRANSCRIPT = "data/raw/d2/Quy_che_dao_tao_2026_QD3087_verified.md"
CORPUS = "data/processed/d2/corpus.jsonl"
MANIFEST = "SHA256SUMS.txt"
VIDEO_LINK_FILE = "Demo-video-link.txt"
DEFAULT_VIDEO_URL = "https://drive.google.com/file/d/1Fh-TkFURXXgWWJ4wFQjMnbCG-aP4X5t0/view?usp=drive_link"

GUIDE = """# Lab 03 · Nhóm 14 · SimCSE và ứng dụng tra cứu quy chế đào tạo HCMUS

{summary}

- **Thành viên:** Thái Quang Huy (`24127177`), Nguyễn Văn Minh (`24127205`)
- **Mã nguồn (GitHub):** https://github.com/AIVIETNAM-AIO-Heart208/UniSearch-SimCSE
- **Video minh họa (Google Drive):** {video_url}
- **Bộ dữ liệu D2 công khai (Google Drive):** https://drive.google.com/drive/folders/1ZYuuuSYIx_ofhoVaXpz-S7e1TYIJkI5d
- **Bộ dữ liệu D1 (ViRHE4QA trên ViRE @ `60ea715`):** https://github.com/longstnguyen/ViRE/blob/60ea7155134eaa426ab1d0a82d2bbbf327d1b470/data/ViRHE4QA_v2.csv

## Hướng dẫn mở và kiểm tra bài nộp

1. Mở **Bao-cao.pdf** để đọc báo cáo IEEE. {media}
2. Giải nén toàn bộ gói. Trong thư mục **source**, làm theo [hướng dẫn mở ứng dụng](source/apps/README.md#chạy-cục-bộ). Corpus cả hai quy chế đã có sẵn ở `data/processed/d2/corpus.jsonl`. Lần đầu cần cài môi trường và tải checkpoint theo phiên bản đã ghim.
3. Xem [mã nguồn và kết quả thí nghiệm](source/README.md), [dữ liệu D1 theo phiên bản](source/experiments/external_dataset/README.md) và [bộ D2 công khai](source/data/d2/README.md#bộ-d2-công-khai). Thư mục `source` chứa phiên bản mã dùng để bàn giao. `source/BASE_COMMIT.txt` ghi commit nền, `SHA256SUMS.txt` nhận diện nội dung chính xác của từng tệp trong gói.
4. Để đối chiếu toàn bộ tệp với bảng SHA-256, giải nén tại thư mục đang chứa ZIP. {verification_setup}Chạy `python source/tools/package_submission.py verify {verify_args}`.

Bản ChatGPT chép từ scan của QĐ 3087 đã được nhóm hiệu đính theo PDF của Trường. Bản chép cùng corpus đầy đủ được cung cấp riêng trong bài nộp.
"""


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_member(bundle: ZipFile, name: str, source: BinaryIO, size: int, timestamp: tuple,
                 compression: int = ZIP_DEFLATED) -> str:
    # The base commit time gives identical inputs a stable, meaningful archive date.
    entry = ZipInfo(name, date_time=timestamp)
    entry.create_system = 3
    entry.external_attr = 0o100644 << 16
    entry.compress_type = compression
    entry.file_size = size
    checksum = hashlib.sha256()
    with bundle.open(entry, "w") as dest:
        while block := source.read(1024 * 1024):
            dest.write(block)
            checksum.update(block)
    return checksum.hexdigest()


def _positive_number(value) -> bool:
    if value is None or isinstance(value, bool):
        return False
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return False
    return math.isfinite(numeric) and numeric > 0


def _valid_duration(value, *, max_ms: float = 30 * 60 * 1000) -> bool:
    if not _positive_number(value):
        return False
    return float(value) <= max_ms


def verify_video(stream: BinaryIO) -> None:
    """Check the recording's MP4 container, video track, audio track and assignment duration limit."""
    try:
        from pymediainfo import MediaInfo
    except ImportError as exc:
        raise ValueError("Install pymediainfo==7.0.1 to check the final MP4 (see docs/README.md)") from exc
    media = MediaInfo.parse(stream)
    container = next(iter(media.general_tracks), None)
    if (not container or container.format != "MPEG-4" or container.is_truncated == "Yes"
            or (container.format_profile or "").startswith(("QuickTime", "3GPP"))
            or not any(_positive_number(getattr(t, "width", None)) and _positive_number(getattr(t, "height", None))
                       for t in media.video_tracks)):
        raise ValueError("Demo.mp4 must contain an MP4 video track")
    audio_tracks = getattr(media, "audio_tracks", ()) or ()
    has_audio = any(
        _positive_number(getattr(t, "channel_s", None))
        and _positive_number(getattr(t, "sampling_rate", None))
        and (getattr(t, "format", None) or getattr(t, "codec_id", None))
        for t in audio_tracks
    )
    if not has_audio:
        raise ValueError("Demo.mp4 must contain an MP4 audio track")
    if not _valid_duration(container.duration):
        raise ValueError("Demo.mp4 must have a positive duration of at most 30 minutes")
    for track in (*media.video_tracks, *audio_tracks):
        if getattr(track, "duration", None) is not None and not _valid_duration(track.duration):
            raise ValueError("Demo.mp4 must have a positive duration of at most 30 minutes")


def source_paths() -> list[Path]:
    public = ("README.md", "pyproject.toml", ".gitignore", ".gitattributes", "apps", "data",
              "docs", "experiments", "src", "tests", "tools")
    result = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *public], cwd=ROOT)
    paths = [Path(os.fsdecode(entry)) for entry in result.split(b"\0") if entry]
    for path in paths:
        if (path.parts[:2] in {("data", "raw"), ("data", "processed")} or
                path.is_absolute() or not (ROOT / path).resolve().is_relative_to(ROOT)):
            raise ValueError(f"Unexpected source path: {path}")
    return sorted(p for p in paths if (ROOT / p).is_file())


def _validate_video_url(url: str) -> str:
    cleaned = url.strip()
    if not cleaned.startswith("https://") or any(ch.isspace() for ch in cleaned) or len(cleaned) <= len("https://"):
        raise ValueError("Video link must be a valid https:// URL")
    return cleaned


def verify_video_link(payload: bytes) -> str:
    lines = [line.strip() for line in payload.decode("utf-8").splitlines() if line.strip()]
    urls = [line for line in lines if line.startswith("https://")]
    if len(urls) != 1:
        raise ValueError(f"{VIDEO_LINK_FILE} must contain exactly one https:// video URL")
    return _validate_video_url(urls[0])


def verify(archive: Path, *, prepared: bool = False) -> int:
    with ZipFile(archive) as bundle:
        names = bundle.namelist()
        required = {"README.md", "Bao-cao.pdf", MANIFEST,
                    "source/README.md", "source/BASE_COMMIT.txt", "source/apps/app.py",
                    "source/" + TRANSCRIPT, "source/" + CORPUS}
        has_mp4 = "Demo.mp4" in names
        has_link = VIDEO_LINK_FILE in names
        if prepared:
            if {"Demo.mp4", "Demo.vi.vtt", VIDEO_LINK_FILE}.intersection(names):
                raise ValueError("Unexpected video or captions in the pre-recording package")
        else:
            if has_mp4 == has_link:
                raise ValueError("Missing or duplicate submission members")
            if "Demo.vi.vtt" in names and not has_mp4:
                raise ValueError("Captions require Demo.mp4 in the submission package")
            required.add("Demo.mp4" if has_mp4 else VIDEO_LINK_FILE)
        if len(names) != len(set(names)) or not required.issubset(names):
            raise ValueError("Missing or duplicate submission members")
        expected = {}
        for line in bundle.read(MANIFEST).decode("utf-8").splitlines():
            checksum, name = line.split("  ", 1)
            path = PurePosixPath(name)
            if name in expected or path.is_absolute() or ".." in path.parts or "\\" in name or ":" in name:
                raise ValueError(f"Invalid manifest path: {name}")
            expected[name] = checksum
        if set(expected) != set(names) - {MANIFEST}:
            raise ValueError("Manifest does not cover the complete submission")
        for name, checksum in expected.items():
            actual = hashlib.sha256()
            with bundle.open(name) as member:
                while block := member.read(1024 * 1024):
                    actual.update(block)
            if actual.hexdigest() != checksum:
                raise ValueError(f"Checksum mismatch: {name}")
        if not prepared:
            if has_mp4:
                with bundle.open("Demo.mp4") as recording:
                    verify_video(recording)
            else:
                verify_video_link(bundle.read(VIDEO_LINK_FILE))
        return len(expected)


def build(video: Path | None = None, captions: Path | None = None, *, video_url: str | None = None) -> None:
    import yaml

    if video is not None and video_url is not None:
        raise ValueError("Specify either --video or --video-url, not both")
    documents = yaml.safe_load((ROOT / "data/d2/documents.yaml").read_bytes())["documents"]
    signed = next(d for d in documents if d["doc_id"] == "hcmus-qcdt-2026")
    measured = json.loads((ROOT / "experiments/application/results/E4/latency.json").read_bytes())
    if (signed["file"] != TRANSCRIPT or digest((ROOT / TRANSCRIPT).read_bytes()) != signed["sha256"]
            or digest((ROOT / CORPUS).read_bytes()) != measured["corpus_sha256"]):
        raise ValueError("Submission inputs differ from the verified regulation or measured corpus")
    files = {f"source/{p.as_posix()}": ROOT / p for p in source_paths()}
    files.update({"source/" + name: ROOT / name for name in (TRANSCRIPT, CORPUS)})
    files["Bao-cao.pdf"] = ROOT / "docs/report/build/main.pdf"
    extra_bytes: dict[str, bytes] = {}
    if video is None and video_url is None:
        if captions is not None:
            raise ValueError("Captions require a recorded video")
        archive = PREPARED
        guide = GUIDE.format(
            summary="Hồ sơ chuẩn bị bài nộp Lab 03 (Nhóm 14), đang chờ bản ghi video chính thức của Minh.",
            video_url=DEFAULT_VIDEO_URL,
            media="Đây là hồ sơ chờ Minh quay video.",
            verify_args=f'--prepared "{archive.name}"',
            verification_setup="",
        )
    elif video_url is not None:
        if captions is not None:
            raise ValueError("Captions require a local MP4 recording (--video)")
        cleaned_url = _validate_video_url(video_url)
        archive = ARCHIVE
        extra_bytes[VIDEO_LINK_FILE] = (
            "Lab 03 – Group 14 (UniSearch-SimCSE) Demonstration Video\n"
            f"{cleaned_url}\n"
        ).encode("utf-8")
        media = (
            f"Xem video minh họa tại **{VIDEO_LINK_FILE}** "
            f"({cleaned_url})."
        )
        guide = GUIDE.format(
            summary="Bài nộp chính thức Lab 03 – Machine Learning (Nhóm 14, Option 1: Practical Application).",
            video_url=cleaned_url,
            media=media,
            verify_args=f'"{archive.name}"',
            verification_setup="",
        )
    else:
        if video.suffix.lower() != ".mp4" or not video.stat().st_size:
            raise ValueError("Expected a nonempty MP4 recording")
        archive = ARCHIVE
        files["Demo.mp4"] = video
        media = "Mở **Demo.mp4** để xem phần tra cứu và so sánh với BM25."
        if captions is not None:
            if not captions.read_text(encoding="utf-8-sig").startswith("WEBVTT"):
                raise ValueError("Expected WebVTT captions for this recording")
            files["Demo.vi.vtt"] = captions
            media += " Trình phát hỗ trợ WebVTT có thể nạp phụ đề **Demo.vi.vtt**."
        guide = GUIDE.format(
            summary="Bài nộp chính thức Lab 03 – Machine Learning (Nhóm 14, Option 1: Practical Application).",
            video_url=DEFAULT_VIDEO_URL,
            media=media,
            verify_args=f'"{archive.name}"',
            verification_setup="Cài bộ đọc thông tin video bằng `python -m pip install pymediainfo==7.0.1`. ",
        )
    revision, epoch = subprocess.check_output(["git", "show", "-s", "--format=%H%n%ct", "HEAD"], cwd=ROOT).splitlines()
    timestamp = time.gmtime(int(epoch))[:6]
    DELIVERY.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=DELIVERY, suffix=".part", delete=False) as tmp:
        pending = Path(tmp.name)
    try:
        hashes = {}
        with ZipFile(pending, "w", compression=ZIP_DEFLATED) as bundle:
            for name, path in sorted(files.items()):
                compression = ZIP_STORED if path.suffix.lower() in {".mp4", ".pdf", ".png"} else ZIP_DEFLATED
                with path.open("rb") as source:
                    hashes[name] = write_member(bundle, name, source, os.fstat(source.fileno()).st_size, timestamp, compression)
            for name, data in (("README.md", guide.encode("utf-8")), ("source/BASE_COMMIT.txt", revision + b"\n"), *extra_bytes.items()):
                hashes[name] = write_member(bundle, name, BytesIO(data), len(data), timestamp)
            manifest = "".join(f"{h}  {n}\n" for n, h in sorted(hashes.items()))
            data = manifest.encode("utf-8")
            write_member(bundle, MANIFEST, BytesIO(data), len(data), timestamp)
        count = verify(pending, prepared=(video is None and video_url is None))
        pending.replace(archive)
        print(f"{archive.name}: {count} file checksums verified")
    finally:
        pending.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("prepare", help="Prepare the report and sources before the demo is recorded")
    final = commands.add_parser("build", help="Build the submission with the selected recording or Drive link")
    media_group = final.add_mutually_exclusive_group(required=True)
    media_group.add_argument("--video", type=Path, help="Local MP4 recording")
    media_group.add_argument("--video-url", type=str, help="Public https:// link to the demonstration video")
    final.add_argument("--captions", type=Path, help="Optional WebVTT for this recording")
    verifier = commands.add_parser("verify", help="Check all members against SHA256SUMS.txt")
    verifier.add_argument("archive", type=Path)
    verifier.add_argument("--prepared", action="store_true", help="Verify the pre-recording package")
    args = parser.parse_args()
    if args.action == "prepare":
        build()
    elif args.action == "build":
        build(args.video, args.captions, video_url=args.video_url)
    else:
        print(f"{args.archive.name}: {verify(args.archive, prepared=args.prepared)} file checksums verified")
