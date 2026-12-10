"""Record HCMUS K24 release behavior in Chrome against the frozen audit inputs."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from time import perf_counter

import torch
from playwright.sync_api import expect, sync_playwright

from apps import app
from simcse_lab import __file__ as simcse_path
from simcse_lab.model.encoders import SimCSEEncoder, verify_snapshot
from tools.check_search_ui import show_card


ORACLE = Path("data/development/semantic-display-audit.json")
CORPUS = Path("data/processed/d2/corpus.jsonl")
MODEL = Path("outputs/d1-model")
THRESHOLD = 0.6201629042625427
METHODS = {"bm25": 1.0, "dense": None, "hybrid": 0.6}
LABELS = {"bm25": "BM25", "dense": "SimCSE-VN", "hybrid": "Hybrid"}
K24_EDITION = "hcmus-qcdt-2021"
SCREENSHOTS = {"02", "05", "06", "08", "09", "14", "22", "23", "24", "25"}


class ObservedIndex:
    """Observe the real callback's scores and ranks without replacing its computation."""

    def __init__(self, index):
        self.index = index
        self.reset()

    def reset(self):
        self.question = None
        self.scores = None
        self.ranked = {}

    def __getattr__(self, name):
        return getattr(self.index, name)

    def score(self, questions):
        for question, scores in zip(questions, self.index.score(questions), strict=True):
            self.question, self.scores = question, scores
            yield scores

    def rank(self, scores, method, *args, **kwargs):
        ranked, top_cosine = self.index.rank(scores, method, *args, **kwargs)
        self.ranked[method] = ranked
        return ranked, top_cosine


class FolioCoordinates(HTMLParser):
    """Read machine coordinates from ablation HTML, independently of Chrome evidence."""

    def __init__(self, html):
        super().__init__()
        self.ids = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "section" and "topic" in attrs.get("class", "").split() and "data-chunk" in attrs:
            self.ids.append(attrs["data-chunk"])


SNAPSHOT = r"""node => {
    const shown = el => {
        if (!el.getClientRects().length || getComputedStyle(el).visibility !== "visible") return false;
        for (let child = el, parent = el.parentElement; parent; child = parent, parent = parent.parentElement) {
            if (parent.hidden) return false;
            if (parent.matches("details:not([open])") && child !== parent.querySelector(":scope > summary")) {
                return false;
            }
        }
        return true;
    };
    const clean = value => value.replace(/\s+/gu, " ").trim();
    return {
        text: clean(node.innerText),
        links: [...node.querySelectorAll("a[href]")].filter(shown).map(a => ({
            label: clean(a.innerText), href: a.getAttribute("href")
        })),
        tables: [...node.querySelectorAll("table")].filter(shown).map(table =>
            [...table.rows].map(row => [...row.cells].map(cell => clean(cell.innerText)))
        ),
        formulae: [...node.querySelectorAll("math")].filter(shown).map(math => ({
            label: math.getAttribute("aria-label"), text: clean(math.textContent)
        })),
        amendments: [...node.querySelectorAll(".amendment")].filter(shown).map(el => clean(el.innerText)),
        limitations: [...node.querySelectorAll(".scope-guidance,.fallback-source-note,.low-conf-cue")]
            .filter(shown).map(el => clean(el.innerText)),
        evidence: [...node.querySelectorAll("[data-evidence-kind]")].filter(shown).map(el => ({
            kind: el.dataset.evidenceKind, text: clean(el.innerText),
            open: el instanceof HTMLDetailsElement ? el.open : null
        }))
    };
}"""


def capture(locator):
    if locator.count() and locator.first.is_visible():
        return locator.first.evaluate(SNAPSHOT)
    return None


def open_disclosure(details):
    if not details.count() or not details.is_visible():
        return 0
    if details.get_attribute("open") is not None:
        return 0
    details.locator(":scope > summary").click()
    expect(details).to_have_attribute("open", "")
    return 1


def capture_excerpt(scope):
    return {
        "label": capture(scope.locator(":scope > .reading-toolbar .passage-label")),
        "source": capture(scope.locator(":scope > .folio-masthead-extra .citation-strip")),
        "passage": capture(scope.locator(":scope > .folio-body > .primary-passage")),
    }


def explore_extra_readings(passage, clicks):
    readings = []
    for detail in passage.locator("details").all():
        if not detail.is_visible():
            continue
        summary = detail.locator(":scope > summary")
        label = capture(summary)
        open_disclosure(detail)
        depth = detail.evaluate("""node => {
            let depth = 1;
            for (let parent = node.parentElement;
                 parent && !parent.matches(".primary-passage,.clause-panel");
                 parent = parent.parentElement) {
                if (parent.tagName === "DETAILS") depth++;
            }
            return depth;
        }""")
        readings.append({"label": label, "clicks": clicks + depth,
                         "kind": detail.get_attribute("data-evidence-kind"), **capture(detail)})
    return readings


def read_clause(active, clicks, include_details):
    result = {"id": active.get_attribute("data-clause-body"), "clicks": clicks, **capture(active)}
    if include_details:
        result["additional_readings"] = explore_extra_readings(active, clicks)
    return result


def explore_clauses(scope, clicks, include_details):
    button = scope.locator(":scope > .reading-toolbar > .toc-toggle-btn")
    if not button.count() or not button.is_visible():
        return []
    button.click()
    clicks += 1
    panels = scope.locator(":scope > .folio-body > .clause-panel")
    active = scope.locator(":scope > .folio-body > .clause-panel:visible")
    drawer = scope.locator(":scope > .clause-toc")
    if not drawer.count():
        expect(active).to_have_count(1)
        return [read_clause(active, clicks, include_details)]
    expect(drawer).to_be_visible()
    entries = drawer.locator("button[data-clause]").all()
    if not entries:
        return []
    entries[0].click()
    expect(active).to_have_count(1)
    hits = [read_clause(active, clicks + 1, include_details)]
    quick = scope.locator(":scope > .clause-quickbar button[data-clause]")
    if quick.count() != panels.count():
        raise AssertionError("The chapter navigator did not expose each clause panel")
    for chip in quick.all()[1:]:
        chip.click()
        expect(active).to_have_count(1)
        if active.get_attribute("data-clause-body") != chip.get_attribute("data-clause"):
            raise AssertionError("The active clause panel does not match the chosen clause")
        hits.append(read_clause(active, clicks + 2, include_details))
    return hits


def read_card(box, rank, index, include_details):
    clicks = 0
    card = box.locator(f".folio-stage > .topic[data-rank='{rank}']")
    rail = box.locator(f".folio-rail .rail-card[data-rank='{rank}']")
    if not card.is_visible():
        rail.click()
        expect(rail).to_have_attribute("aria-current", "true")
        clicks += 1
    if card.locator(":scope > .topic-panel").get_attribute("open") is None:
        show_card(card)
        clicks += 1
    title = capture(card.locator(":scope > .topic-panel > .topic-summary"))
    topic_body = card.locator(":scope > .topic-panel > .topic-body")
    chunk = index.by_chunk[card.get_attribute("data-chunk")]
    record = {
        "rank": rank, "title": title, "display_clicks": clicks,
        "chunk": chunk["chunk_id"], "article": chunk["article_id"], "clause": chunk["clause"],
        **capture_excerpt(topic_body),
    }
    if include_details:
        record["additional_readings"] = explore_extra_readings(
            topic_body.locator(":scope > .folio-body > .primary-passage"), clicks
        )
    drawers = topic_body.locator(":scope > .folio-drawers")
    reason = drawers.locator(":scope > .result-reason")
    open_disclosure(reason)
    record["reason"] = capture(reason)
    record["metrics"] = {
        row.locator(".metric-label").inner_text(): row.locator(".metric-val").inner_text()
        for row in reason.locator(".metric-tile:visible").all()
    }
    original = reason.locator(".original-excerpt")
    open_disclosure(original)
    record["original"] = capture(original)

    related = drawers.locator(":scope > .related-articles")
    related_click = open_disclosure(related)
    record["related"] = []
    if related.count() and related.is_visible():
        for edition in related.locator(":scope > .drawer-body > .edition").all():
            related_title = capture(edition.locator(":scope > summary"))
            related_steps = clicks + related_click + open_disclosure(edition)
            entry = {"title": related_title, "display_clicks": related_steps, **capture_excerpt(edition)}
            if include_details:
                entry["additional_readings"] = explore_extra_readings(
                    edition.locator(":scope > .folio-body > .primary-passage"), related_steps
                )
            entry["explanation"] = capture(edition.locator(":scope > .tech-meta-line"))
            alternate_original = edition.locator(":scope > .original-excerpt")
            open_disclosure(alternate_original)
            entry["original"] = capture(alternate_original)
            entry["clauses"] = explore_clauses(edition, related_steps, include_details)
            record["related"].append(entry)
            edition.locator(":scope > summary").click()
    record["clauses"] = explore_clauses(topic_body, clicks, include_details)
    return record


def raw_rows(index, ranked, scores):
    return [
        {"rank": rank, "article": article, "score": score, "chunk": original,
         "cosine": app._chunk_cosine(index, scores, index.by_chunk[original])}
        for rank, (article, score, original) in enumerate(ranked, 1)
    ]


def ablations(index, ranked, scores, query, method, weight, sources):
    citations = app._graduation_citations(index) if app._asks_graduation_conditions(query) else {}
    outputs = {}
    for name, guard, cited in (
        ("neither", False, {}), ("guard_only", True, {}),
        ("d37_only", False, citations), ("both", True, citations),
    ):
        html, warning = app._method_results(
            index, ranked, cited, scores, method=LABELS[method], edition=K24_EDITION, cohort="K24",
            question=query, threshold=THRESHOLD, show_reasons=True, sources=sources,
            method_weight=weight, guard_evidence=guard,
        )
        outputs[name] = {"chunks": FolioCoordinates(html).ids, "notice": warning}
    return outputs


def read_case(page, observed, method, weight, case, evidence_folder, phase, sources, include_details):
    query = case["question"].strip()
    observed.reset()
    field = page.locator("#question textarea")
    field.fill(query)
    started = perf_counter()
    field.press("Enter")
    box = page.locator("#ranked-response")
    expect(box.locator("[data-scope='K24'] .sent-query")).to_contain_text(query, timeout=25000)
    query_duration = perf_counter() - started
    if observed.question != query or method not in observed.ranked:
        raise AssertionError("Chrome results did not match the observed retrieval")
    first = box.locator(".folio-stage > .topic[data-rank='1'].is-active-folio")
    primary = first.locator(":scope > .topic-panel > .topic-body")
    record = {
        "id": case["id"], "question": query, "method": method, "cohort": "K24",
        "submit_to_published_ms": round(1000 * query_duration, 1),
        "default": {
            "scope": capture(box.locator(".sent-query")),
            "scope_guidance": capture(box.locator(".scope-guidance")),
            "rail": capture(box.locator(".folio-rail")),
            "summary": capture(first.locator(":scope > .topic-panel > summary")),
            "open": bool(primary.count() and primary.is_visible()),
            "warning": capture(box.locator(".match-notice")),
            "empty": capture(box.locator(".empty-keywords")),
            "status": capture(page.locator("#search-status")),
            **capture_excerpt(primary),
        },
    }
    if case["id"] in SCREENSHOTS and evidence_folder:
        path = evidence_folder / f"{phase}-{method}-{case['id']}.png"
        page.screenshot(path=path)
        record["default"]["screenshot"] = path.as_posix()
    record["cards"] = [
        read_card(box, rank, observed, include_details)
        for rank in range(1, box.locator(".folio-stage > .topic").count() + 1)
    ]
    ranked, scores = observed.ranked[method], observed.scores
    record["raw_rank"] = raw_rows(observed, ranked, scores)
    record["raw_k24"] = [row for row in record["raw_rank"] if observed.by_chunk[row["chunk"]]["doc_id"] == K24_EDITION]
    record["ablations"] = ablations(observed, ranked, scores, query, method, weight, sources)
    if record["ablations"]["both"]["chunks"] != [card["chunk"] for card in record["cards"]]:
        raise AssertionError("The live selected chunks differ from the same-score replay")
    return record


def dump_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def verify_imports():
    checkout = Path("src/simcse_lab").resolve()
    imported = Path(simcse_path).resolve().parent
    if imported != checkout:
        for original in sorted(checkout.rglob("*.py")):
            copy = imported / original.relative_to(checkout)
            if not copy.is_file() or copy.read_text(encoding="utf-8") != original.read_text(encoding="utf-8"):
                raise RuntimeError(f"Stale installed source for {original.name}. Run with PYTHONPATH=src without -E.")
    return "checkout" if imported == checkout else "verified install"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--oracle", type=Path, default=ORACLE)
    parser.add_argument("--oracle-sha256", required=True)
    parser.add_argument("--cache", type=Path, default=Path("outputs/document-library/.index-cache"))
    parser.add_argument("--screenshots", type=Path)
    parser.add_argument("--include-details", action="store_true",
                        help="Also open and record additional readings inside the primary passage")
    parser.add_argument("--methods", nargs="+", choices=METHODS, default=list(METHODS))
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output path")
    oracle = args.oracle.read_bytes()
    if hashlib.sha256(oracle).hexdigest() != args.oracle_sha256:
        parser.error("The audit oracle does not match the frozen SHA-256")
    cases = json.loads(oracle)["cases"]
    if [item["id"] for item in cases] != [f"{number:02}" for number in range(1, 26)]:
        parser.error("Expected the complete frozen suite of 25 K24 cases")
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    package = verify_imports()
    os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"
    corpus = CORPUS.read_bytes()
    chunks = [json.loads(line) for line in corpus.splitlines() if line]
    torch.set_num_threads(4)
    snapshot = verify_snapshot(MODEL)
    encoder = SimCSEEncoder(str(MODEL), "cpu")
    index, cached = app._cached_retrieval_index(chunks, encoder, cache_dir=args.cache, name="hcmus", snapshot=snapshot)
    sources = app.load_article_sources(Path.cwd(), {c["doc_id"] for c in chunks})
    observed = ObservedIndex(index)
    result = {
        "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "diff_sha256": hashlib.sha256(subprocess.check_output(["git", "diff", "HEAD", "--", "apps", "src"])).hexdigest(),
        "oracle_sha256": args.oracle_sha256, "corpus_sha256": hashlib.sha256(corpus).hexdigest(),
        "checkpoint": snapshot, "cpu_cached": cached, "threshold": THRESHOLD, "package": package,
        "weights": {method: METHODS[method] for method in args.methods},
        "chrome": None, "page_errors": [], "runs": {},
    }
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        result["chrome"] = browser.version
        for method, weight in result["weights"].items():
            demo = app.create_demo(observed, weight, THRESHOLD, sources=sources)
            try:
                _, url, _ = demo.launch(server_name="127.0.0.1", share=False, prevent_thread_lock=True, quiet=True)
                page = browser.new_page(viewport={"width": 1440, "height": 900}, locale="vi-VN")
                page.set_default_timeout(7000)
                page.on("pageerror", lambda error: result["page_errors"].append(str(error)))
                page.goto(url)
                page.locator("#hcmus-cohort").get_by_role("radio", name="K24", exact=True).check()
                result["runs"][method] = []
                for case in cases:
                    row = read_case(
                        page, observed, method, weight, case, args.screenshots, args.output.stem, sources,
                        args.include_details,
                    )
                    result["runs"][method].append(row)
                    refs = ", ".join(card["chunk"] for card in row["cards"])
                    print(f"{method} {case['id']} {refs}", flush=True)
                    dump_json(args.output, result)
                page.close()
            finally:
                demo.close()
        browser.close()
    if result["page_errors"]:
        raise AssertionError(f"Chrome reported {len(result['page_errors'])} page errors")


if __name__ == "__main__":
    main()
