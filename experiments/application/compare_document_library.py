"""Replay the frozen BM25 and Hybrid development comparison on the QĐ 1175 PDF."""

from __future__ import annotations

import argparse
import json
import platform
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

from apps.document_library import render_matches
from experiments.application.compare_clause_scope import EVIDENCE, PILOT, PILOT_SHA256
from simcse_lab.model.encoders import REVISION, SimCSEEncoder, verify_snapshot
from simcse_lab.provenance import base_commit
from simcse_lab.retrieval.library import INDEX_VERSION, MAX_BYTES, DocumentLibrary, read_document
from simcse_lab.retrieval.search import RetrievalIndex

BASELINE = Path("experiments/application/results/workspace-audit/2026-12-04-document-library.json")
BASELINE_SHA256 = "064d2698b5defa1a37e83b0d7785aaf3c5dc2930d743dc39092f13a2fcdd859d"
PDF = Path("data/raw/d2/Quy_che_dao_tao_2021_QD1175.pdf")
PDF_SHA256 = "951eb00d75e0517040291d2e07a6b33f2650bb861fbd313977000943448626dd"
CASE_IDS = ("pilot-01", "pilot-03", "pilot-05", "pilot-15", "pilot-16")
METHODS = ("bm25", "hybrid")
WEIGHT_BM25, TOP_K, THREADS = 0.6, 3, 4
SOURCE_FILES = (
    Path("experiments/application/compare_document_library.py"),
    Path("experiments/application/compare_clause_scope.py"),
    Path("apps/document_library.py"),
    Path("src/simcse_lab/model/encoders.py"),
    *(Path("src/simcse_lab/retrieval") / name for name in ("library.py", "ingest.py", "preprocess.py", "search.py")),
)


def _frozen_cases() -> tuple[dict, list[dict]]:
    pilot_data = PILOT.read_bytes()
    if sha256(pilot_data).hexdigest() != PILOT_SHA256:
        raise ValueError(f"Frozen development questions or labels differ: {PILOT}")
    baseline_data = BASELINE.read_text(encoding="utf-8").encode("utf-8")
    if sha256(baseline_data).hexdigest() != BASELINE_SHA256:
        raise ValueError(f"Frozen baseline differs: {BASELINE}")
    baseline = json.loads(baseline_data)
    rows = [row for row in map(json.loads, pilot_data.splitlines()) if row["qid"] in CASE_IDS]
    if (tuple(row["qid"] for row in rows) != CASE_IDS
            or tuple(row["qid"] for row in baseline["cases"]) != CASE_IDS):
        raise ValueError("The pilot and baseline must contain the five cases in the frozen order")
    expected = {"pdf_sha256": PDF_SHA256, "pilot_sha256": PILOT_SHA256, "model_revision": REVISION,
                "weight_bm25": WEIGHT_BM25, "k": TOP_K, "threads": THREADS, "device": "cpu"}
    if any(baseline[key] != value for key, value in expected.items()):
        raise ValueError("The replay configuration differs from the frozen baseline")
    return baseline, rows


def _reference(hit: dict) -> dict:
    return {field: hit[field] for field in ("article", "clause", "page")}


def _gold_passages(row: dict) -> list[dict]:
    passages = []
    for source in row["checked_passages"]:
        clause_id = source["clause_id"]
        if not clause_id.startswith("hcmus-qcdt-2021:") or clause_id not in row["gold_clause_ids"]:
            continue
        _, article, clause, *_ = clause_id.split(":")
        passages.append({"clause_id": clause_id, "article": int(article.removeprefix("dieu-")),
                         "clause": int(clause.removeprefix("khoan-")), "page": source["pdf_page"]})
    return passages


def compare_case(item: dict, index: RetrievalIndex, row: dict, baseline: dict) -> dict:
    """Retrieve using only the question, then compare citations and required evidence."""
    qid, scope = row["qid"], row["scope"]
    in_scope = scope == "in"
    gold = _gold_passages(row)
    phrases = EVIDENCE.get(qid, ())
    if (qid != baseline["qid"] or scope != baseline["scope"]
            or [p["clause_id"] for p in gold] != baseline["gold_in_document"]
            or bool(gold) != in_scope or bool(phrases) != in_scope):
        raise ValueError(f"Baseline, labels or evidence phrases do not agree for {qid}")
    references = [_reference(p) for p in gold]
    report = {"qid": qid, "question": row["question"], "scope": scope,
              "gold_passages": gold, "required_phrases": phrases}
    scores = next(index.score([row["question"].strip()]))
    for method in METHODS:
        ranked, _ = index.rank(scores, method, weight=WEIGHT_BM25, k=TOP_K, scale_degenerate_excerpt_scores=True)
        if len(ranked) != TOP_K:
            raise ValueError(f"{qid}: {method} did not return {TOP_K} results")
        top3 = []
        for _, score, chunk_id in ranked:
            hit = index.by_chunk[chunk_id]
            top3.append(dict(_reference(hit), chunk_id=chunk_id, score=float(score), excerpt=hit["text"]))
        previous = baseline[method]
        wrong_reference = _reference(top3[0]) not in references
        text = " ".join(top3[0]["excerpt"].casefold().split())
        missing = [phrase for phrase in phrases if phrase not in text]
        before = after = None
        reasons = []
        if in_scope:
            before = (_reference(previous["top3"][0]) in references
                      and previous["all_expected_phrases_in_first_excerpt"])
            after = not wrong_reference and not missing
            if before and not after:
                if wrong_reference:
                    reasons.append("wrong_article_clause_or_page")
                if missing:
                    reasons.append("missing_evidence_phrases")
        report[method] = {"top3_before": previous["top3"], "top3_after": top3,
                          "full_evidence_at_1_before": before, "full_evidence_at_1_after": after,
                          "missing_phrases_at_1_after": missing, "regression_reasons": reasons}
        if not in_scope and method == "hybrid":
            report["out_of_scope_html"] = render_matches(item, index, ranked, f"./library-pdf/{item['id']}")
    return report


def run(pdf: Path, model_path: Path, output: Path) -> dict:
    """Compare a fresh local import with the baseline and write a new JSON file."""
    if output.exists():
        raise FileExistsError(f"Choose a new output file: {output}")
    with pdf.open("rb") as stream:
        if sha256(stream.read(MAX_BYTES + 1)).hexdigest() != PDF_SHA256:
            raise ValueError(f"PDF SHA-256 does not match QĐ 1175: {pdf}")
    baseline, rows = _frozen_cases()
    snapshot = verify_snapshot(model_path)
    document = read_document(pdf, PDF.name)
    if document.id != PDF_SHA256:
        raise ValueError("PDF changed during import")
    import torch

    torch.set_num_threads(THREADS)
    encoder = SimCSEEncoder(str(model_path), "cpu")
    with TemporaryDirectory(prefix="document-library-replay-") as temp:
        library = DocumentLibrary(Path(temp), encoder)
        library.add(document)
        item, index = library.load(document.id)
        cases = [compare_case(item, index, row, old) for row, old in zip(rows, baseline["cases"])]
    report = {
        "split": "hcmus-development/document-library",
        "base_commit": base_commit(),
        "baseline": {"path": BASELINE.as_posix(), "sha256_lf": BASELINE_SHA256, "commit": baseline["commit"]},
        "inputs": {"pdf": {"name": PDF.name, "sha256": PDF_SHA256},
                   "pilot": {"path": PILOT.as_posix(), "sha256": PILOT_SHA256}},
        "config": {"model_revision": REVISION, "snapshot_sha256": snapshot, "device": "cpu", "threads": THREADS,
                   "weight_bm25": WEIGHT_BM25, "top_k": TOP_K, "index_version": INDEX_VERSION,
                   "scale_degenerate_excerpt_scores": True},
        "environment": {"python": platform.python_version(),
                        "packages": {name: version(name) for name in
                                     ("numpy", "pypdf", "pyvi", "rank-bm25", "torch", "transformers")}},
        "source_sha256": {path.as_posix(): sha256(path.read_bytes()).hexdigest() for path in SOURCE_FILES},
        "summary": {"planned": len(CASE_IDS), "completed": len(cases),
                    "in_scope": sum(case["scope"] == "in" for case in cases),
                    "full_evidence_at_1": {
                        method: {when: sum(case[method][f"full_evidence_at_1_{when}"] is True for case in cases)
                                 for when in ("before", "after")} for method in METHODS}},
        "cases": cases,
    }
    serialized = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(serialized)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, default=PDF, help="Local PDF of QĐ 1175")
    parser.add_argument("--model-path", type=Path, default=Path("outputs/d1-model"), help="Local frozen checkpoint")
    parser.add_argument("--output", type=Path, required=True, help="New JSON file in an existing directory")
    args = parser.parse_args()
    try:
        report = run(args.pdf, args.model_path, args.output)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Compared {report['summary']['completed']} development cases: {args.output}")


if __name__ == "__main__":
    main()
