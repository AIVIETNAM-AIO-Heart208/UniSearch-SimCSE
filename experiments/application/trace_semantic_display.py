"""Trace raw HCMUS ranks and display selection for the 25 K24 audit cases."""

import argparse
import json
import re
import subprocess
import sys
from hashlib import sha256
from html import unescape
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

import torch

from apps import app
from experiments.application.compare_clause_scope import parse_primary_passage
from simcse_lab.model.encoders import SimCSEEncoder, verify_snapshot
from simcse_lab.regulation_excerpts import load_article_sources
from simcse_lab.retrieval.preprocess import normalize
from simcse_lab.retrieval.search import _scale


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


def setup(cache_dir=None):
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
        chunks, encoder, cache_dir=cache_dir if cache_dir is not None else ROOT / "outputs/document-library/.index-cache",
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


def _fixed_index(index, signals):
    return SimpleNamespace(score=lambda _: iter([signals]), rank=index.rank, by_chunk=index.by_chunk,
                           chunks=index.chunks, groups=index.groups)


def capture(index, sources, threshold, cases, *, cohort="K24"):
    edition = "hcmus-qcdt-2026" if cohort == "K26 trở đi" else "hcmus-qcdt-2021"
    results = []
    for row in cases:
        question = row["question"]
        signals = next(index.score([question]))
        fixed_index = _fixed_index(index, signals)
        methods = {}
        for method, weight in MODES.items():
            ranked, original_cosine = index.rank(signals, method, weight=weight or 0.0)
            phases = {}
            for name, (priority, guard) in PHASES.items():
                markup, _, notice = app.answer(
                    fixed_index, question, weight, threshold, edition=edition, cohort=cohort,
                    sources=sources, prefer_graduation=priority, guard_evidence=guard,
                )
                phases[name] = display_summary(markup, notice, index.by_chunk)
            methods[method] = {"ranked": ranked, "first_cosine": original_cosine, "phases": phases}
        results.append({"id": row["id"], "question": question, "signals": signals, "methods": methods})
    return results


def _recorded_display(index, result, method, threshold, sources, cohort):
    data = result["methods"][method]
    edition = "hcmus-qcdt-2026" if cohort == "K26 trở đi" else "hcmus-qcdt-2021"
    markup, _, warning = app.answer(
        _fixed_index(index, result["signals"]), result["question"], MODES[method], threshold,
        edition=edition, cohort=cohort, sources=sources,
    )
    match = CARD.search(markup)
    if match is None:
        raise ValueError("Expected a displayed excerpt in the public replay")
    selected_id, card = match.groups()
    selected = index.by_chunk[selected_id]
    original_id = next(row[2] for row in data["ranked"] if row[0] == selected["article_id"])
    original = index.by_chunk[original_id]
    _, visible, _ = parse_primary_passage(card)
    citation = re.search(r'class="citation-loc">([^<]*)</span>', card)
    link = re.search(r'class="citation-cta".*?href="([^"]+)"', card, re.DOTALL)
    a2 = re.search(r'Guarded A2 · (G[12]_[a-z_]+)', card)
    d37 = "Đoạn ưu tiên theo điều kiện tốt nghiệp" in card
    return dict(
        original_id=original_id, selected_id=selected_id,
        original_ref=f'{app._edition(original)} · {app._plain_citation(original)}',
        selected_ref=f'{app._edition(selected)} · {app._plain_citation(selected)}',
        original_excerpt=original["text"], displayed_excerpt=visible,
        opened='class="topic-panel" open' in card, citation=unescape(citation[1]) if citation else "",
        url=unescape(link[1]) if link else "", warning=warning, weak_match='data-weak-match="true"' in markup,
        rule=(f"Guarded A2 · {a2[1]}" if a2 else
              "D-37 · Mở Khoản điều kiện theo khóa" if d37 else "Giữ đoạn truy xuất để đọc"),
    )


def explorer_replays(index, sources, threshold):
    """Take two public cases through the same scorer and renderer used by HCMUS search."""
    samples = (
        ("graduation-k24", "Điều kiện xét công nhận tốt nghiệp là gì?", "K24"),
        ("graduation-k26", "Điều kiện xét công nhận tốt bằng tốt nghiệp", "K26 trở đi"),
    )
    records = []
    for id, question, cohort in samples:
        began = perf_counter()
        (result,) = capture(index, sources, threshold, [{"id": id, "question": question}], cohort=cohort)
        displays = {m: _recorded_display(index, result, m, threshold, sources, cohort) for m in MODES}
        elapsed = (perf_counter() - began) * 1000
        rankings = {m: {row[0]: dict(rank=i, score=row[1], chunk=row[2])
                        for i, row in enumerate(section["ranked"], 1)}
                    for m, section in result["methods"].items()}
        lexical_max = [row["score"] for row in rankings["bm25"].values()]
        dense_max = [row["score"] for row in rankings["dense"].values()]
        sparse_scale, dense_scale = _scale(lexical_max), _scale(dense_max)
        shortlist = dict.fromkeys([a for ranks in rankings.values() for a in list(ranks)[:4]] +
                                  [index.by_chunk[d["selected_id"]]["article_id"] for d in displays.values()])
        edition = "hcmus-qcdt-2026" if cohort == "K26 trở đi" else "hcmus-qcdt-2021"
        candidates = []
        for article in shortlist:
            entry = {m: ranks[article] for m, ranks in rankings.items()}
            candidate = index.by_chunk[entry["hybrid"]["chunk"]]
            candidates.append(dict(
                article_id=article, article=f'{app._edition(candidate)} · Điều {candidate["article"]}',
                in_scope=candidate["doc_id"] == edition,
                bm25_scaled=sparse_scale(entry["bm25"]["score"]), dense_scaled=dense_scale(entry["dense"]["score"]),
                **entry,
            ))
        chunk = index.by_chunk[displays["hybrid"]["selected_id"]]
        terms = index._terms(question)
        tokens = index.encoder.tokenizer.convert_ids_to_tokens(index.encoder.token_ids(question))
        records.append(dict(
            schema_version=1,
            provenance=dict(
                commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                corpus_sha256=file_hash(CORPUS), model_revision=app.REVISION,
                renderer_sha256=file_hash(ROOT / "apps/app.py"), capture_ms=round(elapsed, 2),
                timing_scope="CPU · tính tín hiệu một lần và xuất ba phương pháp với các biến thể hiển thị",
            ),
            config=dict(weight=MODES["hybrid"], threshold=threshold),
            query=dict(text=question, scope=cohort, normalized=normalize(question), terms=terms, subwords=tokens,
                       matched_terms=sorted(set(terms).intersection(index._terms(chunk["text"])))),
            example_chunk=dict(id=chunk["chunk_id"], article=displays["hybrid"]["selected_ref"], excerpt=chunk["text"],
                               start=chunk["char_start"], end=chunk["char_end"]),
            normalization=dict(groups=len(index.groups), bm25=[min(lexical_max), max(lexical_max)],
                               dense=[min(dense_max), max(dense_max)]),
            candidates=candidates, methods=displays,
        ))
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="A new JSON evidence file")
    parser.add_argument("--cache-dir", type=Path, help="Use an isolated index cache")
    parser.add_argument("--explorer", action="store_true", help="Export two public cases for the interactive academic view")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a new evidence file")
    index, sources, threshold, snapshot = setup(args.cache_dir)
    if args.explorer:
        from apps.academic import validate_trace

        replays = explorer_replays(index, sources, threshold)
        if not all(validate_trace(replay) for replay in replays):
            raise ValueError("The recorded data failed the Explorer contract")
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(replays, ensure_ascii=False, allow_nan=False, indent=2) + "\n")
        print(f"Recorded {len(replays)} public HCMUS cases against the verified local checkpoint.")
        return
    gold = json.loads(CASES.read_bytes())
    assert len(gold["cases"]) == 25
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
