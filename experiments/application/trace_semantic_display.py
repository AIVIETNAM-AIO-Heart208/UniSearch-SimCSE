"""Trace raw HCMUS ranks and display selection for the 25 K24 audit cases."""

import argparse
import json
import re
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import torch

from apps import app
from simcse_lab.model.encoders import SimCSEEncoder, verify_snapshot
from simcse_lab.regulation_excerpts import load_article_sources


ROOT = Path(__file__).resolve().parents[2]
CASES = ROOT / "data/development/semantic-display-audit.json"
CORPUS = ROOT / "data/processed/d2/corpus.jsonl"
MODEL = ROOT / "outputs/d1-model"
FROZEN = ROOT / "experiments/external_dataset/results/D1-dev-tuning/summary.json"
MODES = {"bm25": 1.0, "dense": None, "hybrid": 0.6}
PHASES = {"ordinary": (False, False), "d37": (True, False), "live": (True, True)}
CARD = re.compile(r'<section aria-label="Kết quả \d+"[^>]+data-chunk="([^"]+)">(.*?)</section>', re.S)


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def setup():
    manifest = json.loads((ROOT / "experiments/application/results/D2/summary.json").read_bytes())
    assert file_hash(CORPUS) == manifest["inputs"]["corpus"]["sha256"]
    assert file_hash(FROZEN) == manifest["inputs"]["config"]["sha256"]
    selected = json.loads(FROZEN.read_bytes())["selected"]
    assert selected["weight"] == MODES["hybrid"]
    torch.set_num_threads(4)
    snapshot = verify_snapshot(MODEL)
    encoder = SimCSEEncoder(str(MODEL), "cpu")
    chunks = [json.loads(line) for line in CORPUS.read_bytes().splitlines() if line]
    index, _ = app._cached_retrieval_index(
        chunks, encoder, cache_dir=ROOT / "outputs/document-library/.index-cache",
        name="hcmus", snapshot=snapshot,
    )
    sources = load_article_sources(ROOT, {chunk["doc_id"] for chunk in chunks})
    assert len(sources) == 51
    return index, sources, selected["threshold"], snapshot


def display_summary(markup, warning, catalog):
    cards = []
    for chunk_id, card in CARD.findall(markup):
        selected = catalog[chunk_id]
        cards.append({
            "article": selected["article_id"], "clause": selected.get("clause_id"),
            "chunk": chunk_id, "opened": 'class="topic-panel" open' in card,
            "a2": "Guarded A2" in card, "d37": "Đoạn ưu tiên theo điều kiện tốt nghiệp" in card,
        })
    return {"visible_cards": cards, "notice": warning}


def capture(index, sources, threshold, cases):
    results = []
    for row in cases:
        question = row["question"]
        signals = next(index.score([question]))
        fixed_index = SimpleNamespace(score=lambda _: iter([signals]), rank=index.rank, by_chunk=index.by_chunk,
                                      chunks=index.chunks, groups=index.groups)
        methods = {}
        for method, weight in MODES.items():
            ranked, original_cosine = index.rank(signals, method, weight=weight or 0.0)
            phases = {}
            for name, (priority, guard) in PHASES.items():
                markup, _, notice = app.answer(
                    fixed_index, question, weight, threshold, edition="hcmus-qcdt-2021", cohort="K24",
                    sources=sources, prefer_graduation=priority, guard_evidence=guard,
                )
                phases[name] = display_summary(markup, notice, index.by_chunk)
            methods[method] = {"ranked": ranked, "first_cosine": original_cosine, "phases": phases}
        results.append({"id": row["id"], "question": question, "signals": signals, "methods": methods})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="A new JSON evidence file")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a new evidence file")
    gold = json.loads(CASES.read_bytes())
    assert len(gold["cases"]) == 25
    index, sources, threshold, snapshot = setup()
    result = {
        "git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "python": sys.version.split()[0], "torch": torch.__version__,
        "cohort": "K24", "threshold": threshold, "weight": MODES["hybrid"],
        "oracle_sha256": file_hash(CASES), "corpus_sha256": file_hash(CORPUS),
        "checkpoint_sha256": snapshot, "app_sha256": file_hash(ROOT / "apps/app.py"),
        "selector_sha256": file_hash(ROOT / "apps/evidence_selection.py"),
        "chunk_order": [chunk["chunk_id"] for chunk in index.chunks],
        "results": capture(index, sources, threshold, gold["cases"]),
    }
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False)
        stream.write("\n")
    print(f"Captured {len(result['results'])} queries, {len(MODES)} methods and {len(PHASES)} display phases.")


if __name__ == "__main__":
    main()
