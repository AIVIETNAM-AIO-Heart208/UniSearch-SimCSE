import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

import pytest

from data.prepare_virhe4qa import prepare, source_record
from experiments.external_dataset.evaluate_d1_test import PUBLISHED_E1, saved_test_queries
from experiments.external_dataset.run_dense_dev import write_rows
from simcse_lab.evaluation.metrics import query_metrics
from simcse_lab.evaluation.stats import _rr_at_10
from simcse_lab.retrieval.ingest import article_chunks
from simcse_lab.retrieval.preprocess import normalize
from simcse_lab.retrieval.search import maxp


def test_legacy_and_current_e1_queries_use_verified_hashes(tmp_path):
    published = json.loads(PUBLISHED_E1.read_bytes())
    record = published["verification"]["inputs"]["queries.jsonl"]
    assert saved_test_queries(PUBLISHED_E1, published) == record
    old = {"dataset": published["dataset"]}
    assert saved_test_queries(tmp_path / "summary.json", old) == {
        "path": (tmp_path / "inputs/queries.jsonl").as_posix(), "sha256": record["sha256"],
    }
    with pytest.raises(ValueError, match="dataset differs"):
        saved_test_queries(tmp_path / "summary.json", {"dataset": {}})


@pytest.mark.parametrize("entry", [
    ["-m", "experiments.external_dataset.run_retrieval"],
    ["experiments/external_dataset/run_retrieval.py"],
])
def test_retrieval_cli_entry_points(entry, monkeypatch):
    root = Path(__file__).resolve().parents[1]
    monkeypatch.setenv("PYTHONPATH", str(root / "src"))
    result = subprocess.run([sys.executable, *entry, "--help"], cwd=root, check=True, capture_output=True)
    assert b"verify-d1-dev" in result.stdout


def test_run_jsonl_uses_lf(tmp_path: Path) -> None:
    output = tmp_path / "runs" / "dense.jsonl"
    write_rows(output, [{"qid": "q1"}, {"qid": "q2"}])

    assert output.read_bytes() == b'{"qid": "q1"}\n{"qid": "q2"}\n'


@pytest.mark.parametrize("directory", [False, True])
def test_dense_runner_rejects_existing_output_before_loading_inputs(tmp_path, monkeypatch, capsys, directory):
    from experiments.external_dataset import run_dense_dev

    output = tmp_path / "existing"
    if directory:
        output.mkdir()
    sentinel = output / "metrics.json" if directory else output
    sentinel.write_bytes(b"preserve this experiment")
    monkeypatch.setattr(sys, "argv", ["run_dense_dev", "--model-path", str(tmp_path / "missing-model"),
                                    "--data", str(tmp_path / "missing-data"), "--output", str(output)])

    with pytest.raises(SystemExit) as exc:
        run_dense_dev.main()

    assert exc.value.code == 2
    assert "Use a new output directory" in capsys.readouterr().err
    assert sentinel.read_bytes() == b"preserve this experiment"


@pytest.mark.parametrize("fail_metadata", [False, True])
def test_dense_runner_keeps_its_corpus_and_publishes_only_complete_runs(tmp_path, monkeypatch, fail_metadata):
    import numpy as np
    from experiments.external_dataset import run_dense_dev

    class Encoder:
        def __init__(self, *args):
            pass

        def count_tokens(self, text):
            return len(text.split()) + 2

        def encode(self, texts, batch_size):
            return np.tile(np.array([[1.0, 0.0]], dtype=np.float32), (len(texts), 1))

    data = tmp_path / "data"
    corpus = [source_record(f"Article {i} body") for i in range(25)]
    gold = min(row["article_id"] for row in corpus)
    run_dense_dev.write_rows(data / "corpus.jsonl", corpus)
    run_dense_dev.write_rows(data / "queries.jsonl", [
        {"qid": qid, "question": "example question", "gold_article_ids": [gold],
         "source": "virhe4qa", "split": "dev", "in_scope": True}
        for qid in ("9542", "9512", "9538", "9539")
    ])
    (data / "split.json").write_text(json.dumps({"dev": {"queries": 4}, "contexts": 25}), encoding="utf-8")
    shared = data / "dense/corpus.jsonl"
    shared.parent.mkdir()
    shared.write_bytes(b"preserve the earlier corpus")
    output = tmp_path / "new-run"
    monkeypatch.setattr(sys, "argv", ["run_dense_dev", "--model-path", "unused",
                                    "--data", str(data), "--output", str(output)])
    monkeypatch.setattr(run_dense_dev, "SimCSEEncoder", Encoder)
    monkeypatch.setattr(run_dense_dev, "verify_snapshot", lambda path: {"model.safetensors": "fake"})
    monkeypatch.setattr(run_dense_dev, "base_commit", lambda: "a" * 40)

    def package_version(name):
        if fail_metadata:
            raise RuntimeError("metadata unavailable")
        return "test"

    monkeypatch.setattr(run_dense_dev, "version", package_version)
    if fail_metadata:
        with pytest.raises(RuntimeError, match="metadata unavailable"):
            run_dense_dev.main()
        assert not output.exists()
    else:
        run_dense_dev.main()
        summary = json.loads((output / "metrics.json").read_bytes())
        chunk_file = output / "inputs/corpus.jsonl"
        assert summary["corpus"] == {"path": chunk_file.as_posix(), "sha256": sha256(chunk_file.read_bytes()).hexdigest()}
        assert len(run_dense_dev.read_rows(chunk_file)) == 25
        rankings = run_dense_dev.read_rows(output / "runs/dense.jsonl")
        assert len(rankings) == 4 and all(row["ranked"][0][0] == gold for row in rankings)
        assert summary["metrics"] == {"hit_at_1": 1.0, "hit_at_3": 1.0, "mrr_at_10": 1.0}
    assert shared.read_bytes() == b"preserve the earlier corpus"
    assert {path.name for path in tmp_path.iterdir()} == ({"data"} if fail_metadata else {"data", "new-run"})


def test_d1_dev_manifest_hashes_match_rankings() -> None:
    root = Path(__file__).resolve().parents[1]
    manifest_path = root / "experiments/external_dataset/results/D1-dev-retrieval-check/manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    for method, entry in manifest["runs"].items():
        ranking_path = manifest_path.parent / entry["path"]
        assert sha256(ranking_path.read_bytes()).hexdigest() == entry["sha256"], method


@pytest.mark.parametrize("rank, expected", [
    (1, (1, 1, 1.0)), (2, (0, 1, 0.5)), (10, (0, 0, 0.1)), (11, (0, 0, 0.0)),
])
def test_metrics(rank, expected):
    ranked = list(range(1, 21))
    scores = query_metrics(ranked, {rank})
    assert tuple(scores.values()) == expected
    assert scores["mrr_at_10"] == _rr_at_10(ranked, {rank})


def test_maxp_before_truncation_and_ties():
    chunks = [
        {"article_id": a, "chunk_id": c}
        for a, c in (("b", "b2"), ("b", "b1"), ("b", "b3"), ("a", "a1"))
    ]
    assert maxp(chunks, [0.9, 0.9, 0.85, 0.85], 2) == [
        ["b", 0.9, "b1"], ["a", 0.85, "a1"],
    ]
    assert maxp(chunks, [0.9] * 4, 1) == [["a", 0.9, "a1"]]


def test_chunk_windows_keep_source_offsets():
    text = "Điều 6. Ví dụ\n1. Một hai ba bốn năm sáu\n2. Hai ba."
    chunks = article_chunks(source_record(text), lambda s: len(s.split()) + 2, limit=6, overlap=1)
    assert {row["clause"] for row in chunks} == {None, 1, 2}
    assert "sáu" in " ".join(row["text"] for row in chunks)
    for row in chunks:
        assert row["text"] == text[row["char_start"]:row["char_end"]]
        assert len(row["text"].split()) + 2 <= 6


def test_duplicate_question_with_different_gold_fails():
    with pytest.raises(ValueError, match="10, 20"):
        prepare([
            {"index": "10", "question": "Câu hỏi?", "context": "A"},
            {"index": "20", "question": "Câu hỏi?", "context": "B"},
        ])


def test_normalization_preserves_internal_tone():
    assert normalize("khoà khoá qua cạo quán quản quý") == "khòa khóa qua cạo quán quản quý"
    assert normalize("kho\u0301a khoá") == "khóa khóa"
