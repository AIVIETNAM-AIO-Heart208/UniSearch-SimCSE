"""Compare frozen retrieval scores and measure evidence reachable in the HCMUS renderer."""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

from apps import app
from experiments.application.check_graduation_excerpts import PROBES
from experiments.application.compare_clause_scope import parse_primary_passage
from simcse_lab.model.encoders import SimCSEEncoder, verify_snapshot
from simcse_lab.regulation_excerpts import load_article_sources, source_window
from simcse_lab.retrieval.search import RetrievalIndex


ROOT = Path.cwd()
RUN = ROOT / "outputs/development/pre-deadline-display"
CORPUS = ROOT / "data/processed/d2/corpus.jsonl"
MODEL = ROOT / "outputs/d1-model"
LABELS = ROOT / "data/development/retrieval-display.jsonl"
D2 = ROOT / "data/d2/queries_d2.jsonl"
D2_RUN = ROOT / "outputs/d2-test/runs/hybrid.jsonl"
METHODS = ("bm25", "dense", "hybrid")


def read_rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines() if line]


def hash_file(path):
    return sha256(path.read_bytes()).hexdigest()


def case_results(index, scores, sources, row, config):
    query, cohort, gold = row["question"], row["cohort"], row["clause_ids"]
    edition = None if cohort == app.ALL else ("hcmus-qcdt-2026" if cohort == "K26 trở đi" else "hcmus-qcdt-2021")
    options = dict(weight=config["weight"], threshold=config["threshold"], edition=edition, cohort=cohort,
                   sources=sources)
    scored = SimpleNamespace(score=lambda _: iter([scores]), rank=index.rank, by_chunk=index.by_chunk,
                             chunks=index.chunks, groups=index.groups)
    result = {}
    for variant, priority in (("A", True), ("B", False)):
        start = perf_counter()
        primary, keyword, _ = app.answer(scored, query, prefer_graduation=priority, **options)
        elapsed = perf_counter() - start
        for method, html in (("hybrid", primary), ("bm25", keyword)):
            cards = html.split('<section aria-label="Kết quả ')[1:]
            records = []
            for card in cards:
                leader = re.search(r'data-chunk="([^"]+)"', card)[1]
                chunk = index.by_chunk[leader]
                opened = 'class="topic-panel" open' in card
                same_article = card.partition('<details class="read-more related-articles">')[0]
                readers = re.findall(r'data-clause-body="([^"]+)"', same_article)
                immediate = False
                if opened and chunk["clause_id"] in gold:
                    _, visible_raw, has_details = parse_primary_passage(same_article)
                    visible = " ".join(visible_raw.split())
                    immediate = (not has_details
                                 and all(phrase in visible for phrase in row.get("evidence", [])))
                reachable = any(cid in gold for cid in readers)
                records.append(dict(chunk=leader, open=opened, immediate=immediate, reachable=reachable,
                                    clicks=(0 if immediate else (2 if opened else 3) if reachable else None)))
            minimum = min((card["clicks"] for card in records if card["clicks"] is not None), default=None)
            result[f"{variant}_{method}"] = dict(top=records[0] if records else None, cards=records,
                                                evidence_clicks=minimum,
                                                priority="Đoạn ưu tiên theo điều kiện tốt nghiệp" in html,
                                                warning=('data-weak-match="true"' in html
                                                         or "Độ tin cậy thấp" in html),
                                                render_seconds=elapsed)
    return {**row, "display": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a new evidence file")
    import torch

    before = RUN / "baseline-pilot"
    after = RUN / "after-pilot"
    old_manifest, new_manifest = [json.loads((folder / "summary.json").read_bytes()) for folder in (before, after)]
    old_rows, new_rows = [read_rows(folder / "predictions.jsonl") for folder in (before, after)]
    if (len(old_rows) != 16 or len(new_rows) != 16 or old_manifest["inputs"] != new_manifest["inputs"]
            or old_manifest["snapshot_sha256"] != new_manifest["snapshot_sha256"]
            or old_manifest["raw_score_chunk_order"] != new_manifest["raw_score_chunk_order"]
            or old_manifest["config"] != new_manifest["config"]):
        raise ValueError("Expected identical non-empty pilot inputs and execution settings")
    chunks = read_rows(CORPUS)
    assert len(chunks) == 273
    ids = {row["doc_id"] for row in chunks}
    sources = load_article_sources(ROOT, ids)
    assert len(sources) == 51 and all(source_window(chunk, sources[chunk["article_id"]]) is not None for chunk in chunks)
    config = new_manifest["config"]
    settings = new_manifest["run"]
    assert verify_snapshot(MODEL) == new_manifest["snapshot_sha256"]
    torch.set_num_threads(settings["threads"])
    torch.manual_seed(settings["seed"])
    index = RetrievalIndex(chunks, SimCSEEncoder(str(MODEL), "cpu"), settings["corpus_batch_size"])
    comparison = {}
    for old, new in zip(old_rows, new_rows):
        assert old["qid"] == new["qid"] and old["question"] == new["question"]
        before_scores = old["raw_bm25"], old["raw_cosine"]
        after_scores = new["raw_bm25"], new["raw_cosine"]
        assert before_scores == after_scores
        comparison[old["qid"]] = {}
        for method in METHODS:
            original = index.rank(before_scores, method, weight=config["weight"])
            current = index.rank(after_scores, method, weight=config["weight"])
            assert original == current and len(current[0]) == 51
            comparison[old["qid"]][method] = current

    cases = read_rows(LABELS)
    for qid, question, conditions in PROBES:
        for cohort, cid in (("K24", "hcmus-qcdt-2021:dieu-17:khoan-3"),
                            ("K26 trở đi", "hcmus-qcdt-2026:dieu-19:khoan-1")):
            cases.append(dict(qid=qid, question=question, cohort=cohort, clause_ids=[cid] if conditions else [],
                              evidence=["Tích lũy đủ"] if conditions else []))
    cases.append(dict(qid="typo", question="Điều kiện xét công nhận tốt bằng tốt nghiệp",
                      cohort="K26 trở đi", clause_ids=["hcmus-qcdt-2026:dieu-19:khoan-1"],
                      evidence=["Tích lũy đủ", "Thỏa các quy định tại quy chế này"]))
    pilot_probes = {"pilot-01", "pilot-03", "pilot-05", "pilot-06", "pilot-13"}
    cases.extend(dict(qid=row["qid"], question=row["question"], cohort=app.ALL, clause_ids=row["gold_clause_ids"])
                 for row in old_rows if row["qid"] in pilot_probes)
    explicit_d2 = {"d2-huy-review-047", "d2-huy-review-052", "d2-huy-review-029", "d2-huy-review-016"}
    cases.extend(dict(qid=row["qid"], question=row["question"], cohort=app.ALL, clause_ids=row["gold_clause_ids"])
                 for row in read_rows(D2) if row["qid"] in explicit_d2)
    results = [case_results(index, next(index.score([row["question"]])), sources, row, config) for row in cases]

    # Frozen D2 predictions are only used to test discoverability, never to tune presentation or retrieval.
    frozen = json.loads((ROOT / "experiments/application/results/D2/summary.json").read_bytes())
    assert hash_file(D2) == frozen["inputs"]["queries"]["sha256"]
    run_rows = read_rows(D2_RUN)
    labels = {row["qid"]: row for row in read_rows(D2)}
    d2_opportunities = []
    for row in run_rows:
        gold = labels[row["qid"]]
        article, _, chunk_id = row["ranked"][0]
        primary = index.by_chunk[chunk_id]
        if article in gold["gold_article_ids"] and gold["gold_clause_ids"] and primary["clause_id"] not in gold["gold_clause_ids"]:
            source = sources[article]
            matched = [cid for cid in gold["gold_clause_ids"] if cid in source.clauses]
            assert matched
            body = app.render_groups([[(primary, row["ranked"][0][1])]], index, sources=sources)
            assert all(f'data-clause="{cid}"' in body for cid in matched)
            d2_opportunities.append(dict(qid=row["qid"], article=article, chunk=chunk_id, reachable=matched))
    summary = {
        "baseline_commit": old_manifest["run"]["git_commit"], "settings": settings,
        "config": config, "checkpoint_sha256": new_manifest["snapshot_sha256"],
        "inputs": {path.relative_to(ROOT).as_posix(): hash_file(path) for path in (LABELS, CORPUS, D2, D2_RUN)},
        "pilot_queries": len(comparison), "ranks_compared": len(comparison) * len(METHODS) * 51,
        "exact_chunk_scores_compared_per_signal": len(comparison) * len(chunks),
        "verified_source_articles": len(sources), "verified_chunk_spans": len(chunks),
        "verified_numbered_clauses": sum(sum(cid is not None for cid in source.clauses) for source in sources.values()),
        "d2_opportunities": d2_opportunities, "results": results, "rankings": comparison,
    }
    assert len(d2_opportunities) == 9
    args.output.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    counts = Counter((kind, value["evidence_clicks"]) for row in results if row["clause_ids"]
                     for kind, value in row["display"].items())
    print(f"Exact retrieval parity for {len(comparison)} pilot queries and {summary['ranks_compared']} ranks.")
    print(f"Verified {len(sources)} articles and {len(d2_opportunities)} D2 reading paths.")
    print(dict(counts))


if __name__ == "__main__":
    main()
