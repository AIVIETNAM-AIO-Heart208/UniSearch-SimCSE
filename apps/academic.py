"""Build the academic views from the frozen public research and replay artifacts."""

from __future__ import annotations

import argparse
from html import escape
import json
from math import isfinite
from pathlib import Path
import re
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPOSITORY = "https://github.com/AIVIETNAM-AIO-Heart208/UniSearch-SimCSE"
METHODS = ("bm25", "dense", "hybrid")
METHOD_LABELS = ("BM25", "SimCSE-VN", "Hybrid")
ACADEMIC_NAV = (
    ("cach-hoat-dong", "Cách hoạt động"),
    ("thuc-nghiem", "Thực nghiệm"),
    ("ve-du-an", "Về dự án"),
)


def _number(value) -> bool:
    return ((type(value) is int and abs(value) < 10**15)
            or (type(value) is float and isfinite(value)))


def _digest(value, size: int) -> bool:
    return isinstance(value, str) and re.fullmatch(rf"[0-9a-f]{{{size}}}", value) is not None


def _safe_citation(value) -> bool:
    if not isinstance(value, str):
        return False
    try:
        address = urlsplit(value)
    except ValueError:
        return False
    return not value or (address.scheme == "https" and bool(address.hostname) and not address.username)


def validate_trace(trace: object) -> bool:
    """Accept only the versioned, bounded public HCMUS replay shape."""
    if not isinstance(trace, dict) or type(trace.get("schema_version")) is not int or trace["schema_version"] != 1:
        return False
    meta, config = trace.get("provenance"), trace.get("config")
    if not isinstance(meta, dict) or not isinstance(config, dict):
        return False
    if not (_digest(meta.get("commit"), 40) and _digest(meta.get("corpus_sha256"), 64)
            and _digest(meta.get("model_revision"), 40) and _digest(meta.get("renderer_sha256"), 64)
            and _number(meta.get("capture_ms")) and meta["capture_ms"] >= 0
            and isinstance(meta.get("timing_scope"), str)
            and _number(config.get("weight")) and 0 < config["weight"] < 1
            and _number(config.get("threshold")) and -1 <= config["threshold"] <= 1):
        return False
    query, chunk = trace.get("query"), trace.get("example_chunk")
    if not isinstance(query, dict) or not isinstance(chunk, dict):
        return False
    if not all(isinstance(query.get(k), str) and query[k] for k in ("text", "scope", "normalized")):
        return False
    for key in ("terms", "subwords"):
        tokens = query.get(key)
        if not isinstance(tokens, list) or not 1 <= len(tokens) <= 256 or not all(isinstance(t, str) for t in tokens):
            return False
    matched = query.get("matched_terms")
    if not isinstance(matched, list) or not all(isinstance(t, str) and t in query["terms"] for t in matched):
        return False
    if not all(isinstance(chunk.get(k), str) for k in ("id", "article", "excerpt")):
        return False
    if not (type(chunk.get("start")) is int and type(chunk.get("end")) is int
            and 0 <= chunk["start"] <= chunk["end"]):
        return False
    norm = trace.get("normalization")
    if not isinstance(norm, dict) or type(norm.get("groups")) is not int or norm["groups"] < 1:
        return False
    for key in ("bm25", "dense"):
        limits = norm.get(key)
        if not (isinstance(limits, list) and len(limits) == 2 and all(_number(v) for v in limits)
                and limits[0] <= limits[1]):
            return False
    rows, methods = trace.get("candidates"), trace.get("methods")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 24 or not isinstance(methods, dict) or set(methods) != set(METHODS):
        return False
    for row in rows:
        if not isinstance(row, dict) or not all(isinstance(row.get(k), str) for k in ("article_id", "article")):
            return False
        if type(row.get("in_scope")) is not bool:
            return False
        for m in METHODS:
            entry = row.get(m)
            if not (isinstance(entry, dict) and _number(entry.get("score"))
                    and type(entry.get("rank")) is int and 1 <= entry["rank"] <= norm["groups"]
                    and isinstance(entry.get("chunk"), str)):
                return False
        if not all(_number(row.get(k)) and 0 <= row[k] <= 1 for k in ("bm25_scaled", "dense_scaled")):
            return False
    for method in methods.values():
        if not isinstance(method, dict):
            return False
        text_fields = ("original_id", "selected_id", "original_excerpt", "displayed_excerpt", "citation",
                       "warning", "rule", "original_ref", "selected_ref")
        if not all(isinstance(method.get(k), str) for k in text_fields) or not _safe_citation(method.get("url")):
            return False
        if type(method.get("weak_match")) is not bool or type(method.get("opened")) is not bool:
            return False
    return True


def _read(root: Path, relative: str):
    return json.loads((root / relative).read_text(encoding="utf-8"))


def _panel(id, name, question, units, metric, rows, source, interpretation, *, limit=None, decimals=2):
    if not rows or any(len(row) != len(rows[0]) or len(row) not in (2, 3) or not isinstance(row[0], str)
                       or not all(_number(v) for v in row[1:]) for row in rows):
        raise ValueError(f"Invalid research values in {source}")
    if limit is not None and any(not 0 <= row[1] <= limit or
                                 (len(row) > 2 and not 0 <= row[2] <= 1) for row in rows):
        raise ValueError(f"Research value outside the metric scale in {source}")
    return dict(id=id, name=name, question=question, units=units, metric=metric, rows=rows,
                source=source, interpretation=interpretation, limit=limit, decimals=decimals)


def research_data(root: Path = ROOT) -> list[dict]:
    """Read documented aggregates directly from their canonical evaluation outputs."""
    r_path = "experiments/reproduction/results"
    sts_sources = [f"{r_path}/R{i}/metrics.json" for i in (1, 2, 3)]
    r1, r2, r3 = [_read(root, p) for p in sts_sources]
    sts_names = ["R1 · SimCSE giám sát", "R2 · SimCSE không giám sát", "R3 · BERT-base"]
    poolers = "; ".join(f"R{i} {record['pooler']}" for i, record in enumerate((r1, r2, r3), 1))
    panels = [_panel(
        "sts", "Tái hiện STS", "Checkpoint nào đạt tương quan cao hơn với nhãn độ giống câu?",
        f"7 bộ STS tiếng Anh, test · giao thức all · pooling: {poolers}",
        "Spearman × 100", [[name, record["scores"]["Avg."]] for name, record in zip(sts_names, (r1, r2, r3))],
        sts_sources, "Tương quan thứ hạng cặp câu trong STS. Đây là bài toán khác với truy hồi quy chế tiếng Việt.",
        limit=100,
    )]
    r4_source = f"{r_path}/R4-2026-11-24/metrics.json"
    r4 = _read(root, r4_source)
    comparisons = r4["results"]
    r4_rows = [[label, max(branch["max_abs_diff"] for branch in comparisons[key].values())]
               for key, label in (("cl_forward_float64", "float64"), ("cl_forward_float32", "float32"))]
    panels.append(_panel(
        "r4", "Kiểm InfoNCE", "Sai số lớn nhất so với loss gốc là bao nhiêu?",
        f"Tensor kiểm thử của R4 · seed {r4['seed']} · đối chiếu cl_forward của SimCSE @235f89e",
        "Sai số tuyệt đối lớn nhất", r4_rows, [r4_source],
        "Độ khớp số học của hàm loss nhóm triển khai. Kết quả này không đo chất lượng checkpoint.",
    ))

    dev_source = "experiments/external_dataset/results/D1-dev-tuning/summary.json"
    dev = _read(root, dev_source)
    selected = dev["selected"]
    panels.append(_panel(
        "d1-dev", "Chọn cấu hình", "Cấu hình khóa trên tập phát triển đạt kết quả nào?",
        f"ViRHE4QA D1-dev · {dev['queries']} câu · đơn vị đoạn nguồn · chia theo nhóm đoạn",
        "Hit@1 (%)", [["Hybrid", selected["hit_at_1"] * 100, selected["mrr_at_10"]]], [dev_source],
        f"Trọng số BM25 {selected['weight']:.1f} và ngưỡng cảnh báo {selected['threshold']:.9f} "
        "được chọn trên D1-dev. Tập này phục vụ chọn cấu hình.",
        limit=100,
    ))
    d1_source = "experiments/external_dataset/results/E1/d1-test.json"
    d1 = _read(root, d1_source)
    d2_source = "experiments/application/results/D2/summary.json"
    d2 = _read(root, d2_source)
    for id, label, units, metrics, source, takeaway in (
        ("d1-test", "ViRHE4QA", f"D1-test · {d1['queries']} câu · đơn vị đoạn nguồn", d1["metrics"], d1_source,
         "Đánh giá trên tập test ngoài. Đoạn chuẩn là đoạn được gán nhãn trong ViRHE4QA."),
        ("d2-article", "HCMUS theo Điều", f"D2-test · {d2['overall']['n']} câu trong phạm vi · đơn vị Điều",
         {m: d2["overall"]["metrics"][m]["article"] for m in METHODS}, d2_source,
         "Để đạt Hit@1, Điều đứng đầu phải có trong nhãn. Đối chiếu cùng thiết lập và ngưỡng đã khóa."),
        ("d2-topic", "HCMUS theo chủ đề", f"D2-test · {d2['overall']['n']} câu trong phạm vi · đơn vị chủ đề",
         {m: d2["overall"]["metrics"][m]["topic"] for m in METHODS}, d2_source,
         "Gộp các Điều cùng chủ đề. Hãy đọc song song với kết quả cấp Điều."),
    ):
        rows = [[name, metrics[m]["hit_at_1"] * 100, metrics[m]["mrr_at_10"]]
                for m, name in zip(METHODS, METHOD_LABELS)]
        panels.append(_panel(id, label, "Phương pháp nào đưa căn cứ có nhãn lên đầu thường hơn?",
                             units, "Hit@1 (%)", rows, [source], takeaway, limit=100))
    warning = d2["warnings"]
    panels.append(_panel(
        "warnings", "Cảnh báo", "Có bao nhiêu câu ngoài phạm vi vẫn vượt ngưỡng?",
        "D2-test · các câu được gán nhãn ngoài phạm vi · Hybrid với ngưỡng D1-dev",
        "Số câu", [["Vượt ngưỡng", warning["n_confident_out_of_scope"]],
                   ["Tổng ngoài phạm vi", warning["n_out_of_scope"]]], [d2_source],
        "Cosine phản ánh độ gần nghĩa. Một đoạn liên quan vẫn có thể thiếu căn cứ cho câu hỏi.",
        limit=warning["n_out_of_scope"], decimals=0,
    ))
    pilot_folder = "experiments/application/results/graduation-excerpts"
    pilot_sources = [f"{pilot_folder}/{phase}.json" for phase in ("before", "after")]
    before, after = [_read(root, path) for path in pilot_sources]
    checks = []
    for run in (before, after):
        checks.append({(row["qid"], row["cohort"]): row["correct_open"] for row in run["results"]
                       if not row["qid"].startswith("pilot-") and type(row["correct_open"]) is bool})
    if not checks[0] or checks[0].keys() != checks[1].keys() or any(
        before[k] != after[k] for k in ("weight", "threshold", "pilot_sha256")
    ):
        raise ValueError("Incompatible D-37 development comparisons")
    panels.append(_panel(
        "d37", "Hiển thị theo khóa", "Ưu tiên D-37 có mở đúng Khoản tốt nghiệp ở các ca phát triển?",
        f"HCMUS · {len(checks[0])} ca có nhãn Khoản · Hybrid λ {before['weight']:.1f} · cùng ngưỡng và tập đầu vào",
        "Số ca mở đúng Khoản", [[label, sum(result.values())] for label, result in
                                zip(("Trước D-37", "Sau D-37"), checks)], pilot_sources,
        "Phép kiểm hồi quy cho quy tắc trình bày trên ca phát triển. Hit@1 trên test được báo riêng.",
        limit=len(checks[0]), decimals=0,
    ))
    return panels


def navigation(*, include_search: bool = True) -> str:
    pages = (("tra-cuu", "Tra cứu"), *ACADEMIC_NAV) if include_search else ACADEMIC_NAV
    links = "".join(f'<a href="#{id}" data-section="{id}">{label}</a>' for id, label in pages)
    return f'<nav class="app-navigation" aria-label="Điều hướng chính">{links}</nav>'


def _json_for_html(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")


def academic_content(root: Path = ROOT, *, report_link: str = "") -> str:
    template = (HERE / "academic.html").read_text(encoding="utf-8")
    try:
        loaded = _read(root, "apps/academic-traces.json")
        traces = [trace for trace in loaded if validate_trace(trace)] if isinstance(loaded, list) else []
    except (ValueError, OSError):
        traces = []
    try:
        panels = research_data(root)
    except (ValueError, TypeError, KeyError, OSError):
        panels = []
    link = (f'<a href="{escape(report_link, quote=True)}" target="_blank" rel="noopener">Báo cáo IEEE (PDF)</a>'
            if report_link else "")
    return (template.replace("{{REPORT_LINK}}", link)
            + f'<script type="application/json" id="academic-traces">{_json_for_html(traces)}</script>'
            + f'<script type="application/json" id="research-panels">{_json_for_html(panels)}</script>')


def offline_html() -> str:
    css = "\n".join((HERE / name).read_text(encoding="utf-8") for name in ("search.css", "academic.css"))
    script = (HERE / "academic.js").read_text(encoding="utf-8")
    return (
        '<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        '<title>UniSearch-SimCSE · Trình diễn ngoại tuyến</title>'
        f'<style>{css}</style><body><div id="regulations" class="offline-academic">'
        '<header class="app-brand"><strong>UniSearch-SimCSE</strong>'
        f'{navigation(include_search=False)}<span>Trình diễn ngoại tuyến</span></header>'
        f'<main id="main-workspace" tabindex="-1">{academic_content()}</main></div>'
        f'<script>({script})();</script></body></html>'
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Export the interactive academic sections as one offline HTML file.")
    parser.add_argument("--offline", required=True, type=Path)
    args = parser.parse_args()
    with args.offline.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(offline_html())


if __name__ == "__main__":
    main()
