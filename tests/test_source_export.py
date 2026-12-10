"""Exercise the same entry points in a source folder without Git metadata."""

import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import pytest


def test_export_docs_follow_links_and_skip_private_inputs(tmp_path):
    script = Path(__file__).resolve().parents[1] / "tools/check_docs.py"
    readme = tmp_path / "README.md"
    readme.write_text("[Section](docs/guide.md#install)", encoding="utf-8")
    (tmp_path / "docs").mkdir()
    guide = tmp_path / "docs/guide.md"
    guide.write_text("# Setup", encoding="utf-8")
    private = tmp_path / "data/raw/transcript.md"
    private.parent.mkdir(parents=True)
    private.write_text("[Editorial marker](missing)", encoding="utf-8")
    command = [sys.executable, "-X", "utf8", str(script)]
    result = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 1 and "missing anchor" in result.stdout
    guide.write_text("# Install", encoding="utf-8")
    result = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0 and "checked 2 Markdown files" in result.stdout


def test_export_corpus_stays_in_generated_directories(tmp_path, monkeypatch):
    scripts = Path(__file__).resolve().parents[1] / "experiments/external_dataset"
    monkeypatch.syspath_prepend(str(scripts))
    from run_retrieval import checked_corpus_output

    assert checked_corpus_output(tmp_path, Path("data/processed/rebuilt")) == tmp_path / "data/processed/rebuilt"
    with pytest.raises(ValueError, match="Git-ignored"):
        checked_corpus_output(tmp_path, Path("outputs/../data/raw"))
    with pytest.raises(ValueError, match="inside"):
        checked_corpus_output(tmp_path, Path("../outside"))


def test_export_corpus_uses_its_own_output_rules_inside_another_repo(tmp_path, monkeypatch):
    scripts = Path(__file__).resolve().parents[1] / "experiments/external_dataset"
    monkeypatch.syspath_prepend(str(scripts))
    from run_retrieval import checked_corpus_output

    subprocess.run(["git", "init", "--quiet", str(tmp_path)], check=True)
    (tmp_path / ".gitignore").write_text("/source/\n", encoding="utf-8")
    source = tmp_path / "source"
    source.mkdir()

    for output in (Path("data/processed/rebuilt"), Path("outputs/rebuilt")):
        assert checked_corpus_output(source, output) == source / output
    with pytest.raises(ValueError, match="Git-ignored"):
        checked_corpus_output(source, Path("outputs/../data/raw"))


@pytest.mark.parametrize("prepared", [False, True])
def test_submission_verifies_members_and_rejects_modified_ones(tmp_path, prepared, monkeypatch):
    from tools import package_submission
    from tools.package_submission import CORPUS, MANIFEST, TRANSCRIPT, verify

    checked = []
    monkeypatch.setattr(package_submission, "verify_video", lambda stream: checked.append(stream.read()))

    names = ["README.md", "Bao-cao.pdf", "source/README.md", "source/BASE_COMMIT.txt",
             "source/apps/app.py", "source/" + TRANSCRIPT, "source/" + CORPUS]
    if not prepared:
        names.append("Demo.mp4")
    manifest = "".join(f"{sha256(n.encode()).hexdigest()}  {n}\n" for n in names)
    archive = tmp_path / "submission.zip"
    for modified in (False, True):
        with ZipFile(archive, "w") as bundle:
            for name in names:
                payload = "edited" if modified and name == names[-1] else name
                bundle.writestr(name, payload)
            bundle.writestr(MANIFEST, manifest)
        if modified:
            with pytest.raises(ValueError, match="Checksum mismatch"):
                verify(archive, prepared=prepared)
        else:
            assert verify(archive, prepared=prepared) == len(names)
            assert checked == ([] if prepared else [b"Demo.mp4"])
            with pytest.raises(ValueError, match="Missing|Unexpected video"):
                verify(archive, prepared=not prepared)


def test_submission_rejects_text_with_a_video_filename(tmp_path):
    pytest.importorskip("pymediainfo")
    from tools.package_submission import verify_video

    recording = tmp_path / "Demo.mp4"
    recording.write_bytes(b"plain text with an MP4 filename")
    with recording.open("rb") as stream, pytest.raises(ValueError, match="MP4 video track"):
        verify_video(stream)


@pytest.mark.parametrize(("duration", "expected"), [(0, False), (1800000, True), (1800001, False)])
def test_submission_checks_recording_duration(monkeypatch, duration, expected):
    from io import BytesIO
    from types import SimpleNamespace

    media = pytest.importorskip("pymediainfo")
    from tools.package_submission import verify_video

    metadata = SimpleNamespace(
        general_tracks=[SimpleNamespace(format="MPEG-4", format_profile="Base Media",
                                        is_truncated=None, duration=duration)],
        video_tracks=[SimpleNamespace(width=1280, height=720, duration=duration)],
        audio_tracks=[SimpleNamespace(format="AAC", codec_id="mp4a-40-2", channel_s=2,
                                      sampling_rate=48000, duration=duration)],
    )
    monkeypatch.setattr(media.MediaInfo, "parse", lambda stream: metadata)
    if expected:
        verify_video(BytesIO())
        for profile in ("QuickTime", "3GPP Media Release 4"):
            metadata.general_tracks[0].format_profile = profile
            with pytest.raises(ValueError, match="MP4 video track"):
                verify_video(BytesIO())
    else:
        with pytest.raises(ValueError, match="at most 30 minutes"):
            verify_video(BytesIO())


def test_submission_rejects_missing_or_invalid_audio_track(monkeypatch):
    from io import BytesIO
    from types import SimpleNamespace

    media = pytest.importorskip("pymediainfo")
    from tools.package_submission import verify_video

    def make_meta(audio_tracks, *, video_duration=60000):
        return SimpleNamespace(
            general_tracks=[SimpleNamespace(format="MPEG-4", format_profile="Base Media",
                                            is_truncated=None, duration=60000)],
            video_tracks=[SimpleNamespace(width=1280, height=720, duration=video_duration)],
            audio_tracks=audio_tracks,
        )

    for bad_audio in (
        [],
        [SimpleNamespace(format="AAC", codec_id="mp4a-40-2", channel_s=0, sampling_rate=48000, duration=60000)],
        [SimpleNamespace(format="AAC", codec_id="mp4a-40-2", channel_s=2, sampling_rate=0, duration=60000)],
        [SimpleNamespace(format="AAC", codec_id="mp4a-40-2", channel_s="6 / 2", sampling_rate=48000, duration=60000)],
        [SimpleNamespace(format="AAC", codec_id="mp4a-40-2", channel_s=True, sampling_rate=48000, duration=60000)],
    ):
        monkeypatch.setattr(media.MediaInfo, "parse", lambda stream, m=make_meta(bad_audio): m)
        with pytest.raises(ValueError, match="MP4 audio track"):
            verify_video(BytesIO())

    # Accept positive numeric strings occasionally emitted by MediaInfo wrappers
    str_track = [SimpleNamespace(format="AAC", codec_id="mp4a-40-2", channel_s="2",
                                 sampling_rate="48000", duration="60000")]
    monkeypatch.setattr(media.MediaInfo, "parse", lambda stream, m=make_meta(str_track): m)
    verify_video(BytesIO())

    # Reject zero or overlong track durations even if container header is <= 30 minutes
    for bad_dur in (0, 1800001):
        bad_track = [SimpleNamespace(format="AAC", codec_id="mp4a-40-2", channel_s=2,
                                     sampling_rate=48000, duration=bad_dur)]
        monkeypatch.setattr(media.MediaInfo, "parse", lambda stream, m=make_meta(bad_track): m)
        with pytest.raises(ValueError, match="at most 30 minutes"):
            verify_video(BytesIO())


def test_export_provenance_uses_recorded_base_and_has_no_worktree(tmp_path, monkeypatch):
    from simcse_lab.provenance import base_commit, working_tree_status

    monkeypatch.chdir(tmp_path)
    recorded = tmp_path / "BASE_COMMIT.txt"
    recorded.write_text("f" * 40 + "\n", encoding="ascii")
    assert base_commit() == "f" * 40
    assert working_tree_status([Path("apps/app.py")]) is None
    recorded.write_text("unknown", encoding="ascii")
    with pytest.raises(ValueError, match="Invalid Git base"):
        base_commit()


def test_submission_supports_verified_video_link_and_clean_readme(tmp_path):
    from tools.package_submission import (
        CORPUS, DEFAULT_VIDEO_URL, GUIDE, MANIFEST, TRANSCRIPT, VIDEO_LINK_FILE, verify,
    )

    rendered = GUIDE.format(
        summary="Bài nộp chính thức Lab 03 – Machine Learning (Nhóm 14, Option 1: Practical Application).",
        video_url=DEFAULT_VIDEO_URL,
        media=f"Xem video minh họa tại **{VIDEO_LINK_FILE}** ({DEFAULT_VIDEO_URL}).",
        verify_args='"[Group14].zip"',
        verification_setup="",
    )
    assert "Viết cho:" not in rendered
    assert "Nhóm 14" in rendered
    assert "https://github.com/AIVIETNAM-AIO-Heart208/UniSearch-SimCSE" in rendered
    assert "https://drive.google.com/drive/folders/1ZYuuuSYIx_ofhoVaXpz-S7e1TYIJkI5d" in rendered
    assert DEFAULT_VIDEO_URL in rendered

    members = {
        "README.md": rendered.encode("utf-8"),
        "Bao-cao.pdf": b"%PDF-1.4\n",
        "source/README.md": b"# Source\n",
        "source/BASE_COMMIT.txt": (b"a" * 40) + b"\n",
        "source/apps/app.py": b"# app\n",
        "source/" + TRANSCRIPT: b"# transcript\n",
        "source/" + CORPUS: b"{}\n",
        VIDEO_LINK_FILE: f"Demo Video\n{DEFAULT_VIDEO_URL}\n".encode("utf-8"),
    }
    archive = tmp_path / "group14.zip"
    manifest = "".join(f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(members.items()))
    with ZipFile(archive, "w") as bundle:
        for name, data in members.items():
            bundle.writestr(name, data)
        bundle.writestr(MANIFEST, manifest)
    assert verify(archive, prepared=False) == len(members)
    with pytest.raises(ValueError, match="Unexpected video"):
        verify(archive, prepared=True)

    # Reject invalid/non-HTTPS video link
    members[VIDEO_LINK_FILE] = b"Demo Video\nhttp://insecure.example/video\n"
    manifest = "".join(f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(members.items()))
    with ZipFile(archive, "w") as bundle:
        for name, data in members.items():
            bundle.writestr(name, data)
        bundle.writestr(MANIFEST, manifest)
    with pytest.raises(ValueError, match="exactly one https://"):
        verify(archive, prepared=False)
