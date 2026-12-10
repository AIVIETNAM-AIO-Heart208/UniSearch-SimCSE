"""Browser and data contracts for the academic workspace."""
import json
from pathlib import Path
import re

import pytest

from apps.app import create_demo


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def browser():
    api = pytest.importorskip("playwright.sync_api")
    with api.sync_playwright() as engine:
        try:
            chrome = engine.chromium.launch(channel="chrome")
        except api.Error as exc:
            if "distribution 'chrome' is not found" in str(exc):
                pytest.skip("Chrome is required for the academic browser regression")
            raise
        yield chrome
        chrome.close()


@pytest.fixture
def url():
    pytest.importorskip("gradio")
    demo = create_demo(None, weight=0.6, get_d1_index=lambda: None)
    try:
        yield demo.launch(server_name="127.0.0.1", prevent_thread_lock=True, quiet=True)[1]
    finally:
        demo.close()


@pytest.fixture
def offline_replay(tmp_path):
    from apps.academic import offline_html

    html = tmp_path / "offline.html"
    html.write_text(offline_html(), encoding="utf-8")
    return html.as_uri() + "#cach-hoat-dong"


@pytest.fixture
def clocked_replay(browser, offline_replay):
    with browser.new_page(offline=True) as page:
        page.add_init_script("""(() => {
            let nextId = 0;
            const pending = new Map();
            window.requestAnimationFrame = callback => {
                pending.set(++nextId, callback);
                return nextId;
            };
            window.cancelAnimationFrame = id => pending.delete(id);
            window.advanceFrame = now => {
                const callbacks = [...pending.values()];
                pending.clear();
                callbacks.forEach(callback => callback(now));
            };
        })()""")
        page.goto(offline_replay)
        yield page


def test_demo_disables_builtin_analytics_with_default_environment(monkeypatch):
    analytics = pytest.importorskip("gradio.analytics")
    monkeypatch.delenv("GRADIO_ANALYTICS_ENABLED", raising=False)
    monkeypatch.setattr(analytics, "version_check", lambda: None)
    sent = []
    monkeypatch.setattr(analytics, "_do_analytics_request", lambda **kwargs: sent.append(kwargs["topic"]))
    demo = create_demo(None)
    assert demo.analytics_enabled is False
    assert not sent


def test_theme_swap_is_readable_on_the_first_frame(browser, url):
    with browser.new_page(viewport={"width": 1366, "height": 768}, color_scheme="light") as page:
        page.goto(url)
        page.locator("#hcmus-cohort").get_by_role("radio", name="K24").check()
        pairs = page.evaluate("""() => {
            const els = [
                '#hcmus-cohort label:has(input[value=K21])',
                '#hcmus-cohort label:has(input:checked)',
                '.starter-card',
                '#search-button'
            ].map(s => document.querySelector(s));
            const l = c => c.match(/[\\d.]+/g).slice(0, 3).map(v => +v / 255)
                .map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4)
                .reduce((a,v,i) => a + v * [.2126, .7152, .0722][i], 0);
            document.querySelector('#theme-toggle').click();
            return els.map(el => {
                const s = getComputedStyle(el), a = l(s.color), b = l(s.backgroundColor);
                return (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
            });
        }""")
        assert min(pairs) >= 4.5, pairs
        page.reload()
        assert page.locator("html").get_attribute("data-theme") == "dark"


def test_changing_source_clears_previous_announcer(browser, url):
    from playwright.sync_api import expect

    with browser.new_page(viewport={"width": 1440, "height": 900}, color_scheme="light") as page:
        page.goto(url)
        page.locator("#theme-toggle").click()
        announcer = page.locator("#folio-live-announcer")
        expect(announcer).to_have_text("Đã chuyển sang giao diện Tối.")
        page.get_by_role("tab", name="Quy chế UIT (ViRHE4QA)", exact=True).click()
        expect(announcer).to_be_empty()


def test_clipboard_failure_cannot_announce_after_leaving_search(browser, url):
    from playwright.sync_api import expect

    from apps.app import _chunk_identifiers

    with browser.new_page() as page:
        page.goto(url)
        page.locator("#ranked-response").evaluate("""(output, html) => {
            output.innerHTML = '<div data-query="public">' + html + '</div>';
            output.querySelector('details').open = true;
            navigator.clipboard.writeText = () => new Promise((_, reject) => {
                window.failClipboard = reject;
            });
        }""", _chunk_identifiers("public:test", "public:test"))
        page.locator(".copy-chunk-id").click()
        page.get_by_role("link", name="Cách hoạt động", exact=True).click()
        page.evaluate("""async () => {
            window.failClipboard(new Error('Clipboard unavailable'));
            await new Promise(requestAnimationFrame);
        }""")
        expect(page.locator("#folio-live-announcer")).to_be_empty()


def test_compact_search_header_keeps_heading_without_a_hidden_tab_stop(browser, url):
    from playwright.sync_api import expect

    with browser.new_page(viewport={"width": 1366, "height": 768}) as page:
        page.goto(url)
        page.locator("#ranked-response").evaluate("output => output.innerHTML = '<div data-query=public></div>'")
        header = page.locator(".hcmus-search-header")
        expect(header.get_by_role("heading", name="Quy chế đào tạo trình độ đại học")).to_have_count(1)
        expect(header.get_by_role("link", name="Tra văn bản khác của Trường", include_hidden=True)).to_be_hidden()
        expect(page.get_by_role("link", name="Văn bản Trường", exact=True)).to_be_visible()


def test_source_tab_measurement_buttons_are_skipped_by_keyboard(browser, url):
    from playwright.sync_api import expect

    with browser.new_page(viewport={"width": 1366, "height": 768}) as page:
        page.goto(url)
        page.locator("#theme-toggle").focus()
        page.keyboard.press("Tab")
        expect(page.get_by_role("tab", name="HCMUS", exact=True)).to_be_focused()


def test_leaving_explorer_pauses_and_preserves_search(browser, url):
    from playwright.sync_api import expect

    with browser.new_page(viewport={"width": 1440, "height": 900}) as page:
        page.goto(url)
        question = page.locator("#question textarea")
        question.fill("Giữ nguyên câu hỏi này")
        page.locator("#hcmus-cohort").get_by_role("radio", name="K24").check()
        nav = page.get_by_role("navigation", name="Điều hướng chính")
        nav.get_by_role("link", name="Cách hoạt động", exact=True).click()
        explorer = page.locator("#cach-hoat-dong")
        expect(explorer.get_by_role("heading", name="Cách hệ thống hoạt động")).to_be_focused()
        explorer.get_by_role("button", name="Phát", exact=True).click()
        expect(explorer.get_by_role("button", name="Tạm dừng", exact=True)).to_be_visible()
        nav.get_by_role("link", name="Tra cứu", exact=True).click()
        expect(question).to_have_value("Giữ nguyên câu hỏi này")
        expect(page.locator("#hcmus-cohort").get_by_role("radio", name="K24")).to_be_checked()
        nav.get_by_role("link", name="Cách hoạt động", exact=True).click()
        expect(explorer.get_by_role("button", name="Phát", exact=True)).to_be_visible()


def test_replay_payload_rejects_missing_fields_and_future_version():
    from apps.academic import validate_trace

    trace = json.loads((ROOT / "apps/academic-traces.json").read_text(encoding="utf-8"))[0]
    assert validate_trace(trace)
    assert not validate_trace({**trace, "schema_version": 2})
    assert not validate_trace({**trace, "normalization": {}})
    assert not validate_trace({**trace, "config": {"weight": float("nan")}})
    assert not validate_trace({**trace, "methods": []})
    assert not validate_trace({**trace, "provenance": {**trace["provenance"], "timing_scope": None}})


def test_research_display_uses_frozen_values():
    from apps.academic import research_data

    panels = {p["id"]: p for p in research_data(ROOT)}
    sts = json.loads((ROOT / "experiments/reproduction/results/R1/metrics.json").read_text(encoding="utf-8"))
    assert panels["sts"]["rows"][0][1] == sts["scores"]["Avg."]
    assert panels["d1-test"]["rows"][-1][1] == pytest.approx(72.46376811594203)
    assert panels["d2-article"]["rows"][-1][1] == pytest.approx(79.06976744186046)
    assert panels["d2-topic"]["rows"][-1][1] == pytest.approx(80.23255813953489)
    assert panels["d37"]["rows"] == [["Trước D-37", 0], ["Sau D-37", 6]]
    assert panels["d37"]["metric"] == "Số ca mở đúng Khoản"


@pytest.mark.parametrize("payload", ["[]", '[{"schema_version":2}]', "{"])
def test_offline_explorer_handles_missing_incompatible_and_malformed_replays(browser, tmp_path, payload):
    from playwright.sync_api import expect

    from apps.academic import offline_html

    broken = re.sub(r'(id="academic-traces">).*?(</script>)',
                    lambda match: match[1] + payload + match[2], offline_html(), count=1, flags=re.DOTALL)
    fallback = tmp_path / "offline.html"
    fallback.write_text(broken, encoding="utf-8")
    with browser.new_page(offline=True) as page:
        page.goto(fallback.as_uri())
        expect(page.locator("#trace-error")).to_contain_text("phiên bản dữ liệu không phù hợp")
        expect(page.locator("#trace-player")).to_be_hidden()
        page.get_by_role("link", name="Thực nghiệm").click()
        expect(page.locator("#research-view")).to_contain_text("81,58")


def test_offline_explorer_recovers_when_one_record_is_incomplete(browser, tmp_path):
    from playwright.sync_api import expect

    from apps.academic import offline_html

    def remove_rule(match):
        traces = json.loads(match[2])
        del traces[0]["methods"]["hybrid"]["rule"]
        return match[1] + json.dumps(traces, ensure_ascii=False) + match[3]

    html = re.sub(r'(id="academic-traces">)(.*?)(</script>)', remove_rule, offline_html(), count=1, flags=re.DOTALL)
    offline = tmp_path / "incomplete.html"
    offline.write_text(html, encoding="utf-8")
    with browser.new_page(offline=True) as page:
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(offline.as_uri() + "#cach-hoat-dong")
        assert not errors, errors
        expect(page.locator("#trace-select option")).to_have_count(1)
        expect(page.locator("#trace-query")).to_contain_text("K26 trở đi")
        page.get_by_role("link", name="Thực nghiệm").click()
        expect(page.locator("#research-view")).to_contain_text("81,58")


def test_recorded_hybrid_scores_use_full_index_domains():
    replays = json.loads((ROOT / "apps/academic-traces.json").read_text(encoding="utf-8"))
    for trace in replays:
        norm = trace["normalization"]
        assert norm["groups"] == 51 and len(trace["candidates"]) < norm["groups"]
        weight = trace["config"]["weight"]
        for article in trace["candidates"]:
            for branch in ("bm25", "dense"):
                low, high = norm[branch]
                raw = article[branch]["score"]
                assert low <= raw <= high
                assert article[f"{branch}_scaled"] == pytest.approx((raw - low) / (high - low), abs=1e-12)
            score = weight * article["bm25_scaled"] + (1 - weight) * article["dense_scaled"]
            assert article["hybrid"]["score"] == pytest.approx(score, abs=1e-12)


def test_studio_slider_and_stage_cross_boundary_together(clocked_replay):
    page = clocked_replay
    seek = page.locator("#replay-seek")
    seek.fill("990")
    page.locator('[data-replay="play"]').evaluate("button => button.click()")
    page.evaluate("advanceFrame(0); advanceFrame(20)")
    assert page.locator("#replay-progress").inner_text() == "1 / 7 bước"
    assert seek.input_value() == "990"
    assert seek.get_attribute("aria-valuetext") == "Bước 1 · Nguồn & chỉ mục"
    page.evaluate("advanceFrame(29)")
    assert page.locator("#replay-progress").inner_text() == "2 / 7 bước"
    assert seek.input_value() == "1000"
    assert seek.get_attribute("aria-valuetext") == "Bước 2 · Câu hỏi"


def test_studio_pauses_to_keep_focused_step_details(clocked_replay):
    page = clocked_replay
    seek = page.locator("#replay-seek")
    play = page.locator('[data-replay="play"]')
    seek.fill("2990")
    play.evaluate("button => button.click()")
    page.evaluate("advanceFrame(0)")
    page.locator("#step-inspector summary").focus()
    page.evaluate("advanceFrame(40)")
    assert page.locator("#step-inspector summary").evaluate("el => document.activeElement === el")
    assert play.inner_text() == "Phát"
    assert seek.input_value() == "2990"
    assert page.locator("#replay-progress").inner_text() == "3 / 7 bước"


def test_offline_bm25_table_scrolls_inside_the_page(browser, offline_replay):
    with browser.new_page(offline=True, viewport={"width": 320, "height": 740}) as page:
        page.goto(offline_replay)
        assert page.evaluate("document.documentElement.scrollWidth") == 320
        scroll = page.locator("#bm25-demo .academic-table-scroll")
        assert scroll.evaluate("table => table.scrollWidth > table.clientWidth")
        scroll.focus()
        page.keyboard.press("ArrowRight")
        page.wait_for_function("document.querySelector('#bm25-demo .academic-table-scroll').scrollLeft > 0")


def test_studio_scrub_moves_recorded_data_and_freezes_on_exit(browser, url):
    from playwright.sync_api import expect

    with browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="no-preference") as page:
        page.goto(url + "#cach-hoat-dong")
        seek = page.locator("#replay-seek")
        player = page.locator("#trace-player")
        packet = page.locator('#studio-map [data-packet="sparse"]')
        expect(seek).to_be_visible(timeout=2500)
        seek.fill("2200")
        expect(player.locator("#replay-progress")).to_have_text("3 / 7 bước")
        expect(packet).to_be_visible()
        earlier = packet.get_attribute("transform")
        seek.fill("2650")
        assert packet.get_attribute("transform") != earlier
        player.get_by_role("button", name="Phát", exact=True).click()
        expect(player.get_by_role("button", name="Tạm dừng", exact=True)).to_be_visible()
        page.get_by_role("link", name="Về dự án", exact=True).click()
        frozen = seek.input_value()
        page.get_by_role("link", name="Cách hoạt động", exact=True).click()
        expect(player.get_by_role("button", name="Phát", exact=True)).to_be_visible()
        expect(seek).to_have_value(frozen)
        page.locator('[data-node="rank"]').click()
        expect(player.locator("#replay-progress")).to_have_text("5 / 7 bước")
        expect(player.locator("#fusion-example")).to_contain_text("51 Điều")
        page.locator("#trace-method").select_option("bm25")
        expect(page.locator('#studio-map [data-edge="dense-rank"]')).to_have_attribute("data-context", "true")
        expect(player.locator("#fusion-example")).to_be_hidden()


def test_studio_reduced_motion_keeps_recorded_comparison(browser, url):
    from playwright.sync_api import expect

    with browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce") as page:
        page.goto(url + "#cach-hoat-dong")
        page.locator("#replay-seek").fill("4400", timeout=2500)
        expect(page.locator("#fusion-example")).to_be_visible()
        expect(page.locator("#studio-map [data-packet]:visible")).to_have_count(0)
        expect(page.get_by_role("table", name=re.compile("So sánh thứ hạng"))).to_contain_text("Hạng Hybrid")
        page.locator("#trace-select").select_option(index=1)
        expect(page.locator("#replay-seek")).to_have_value("0")
        expect(page.locator("#trace-query")).to_contain_text("K26")
        page.set_viewport_size({"width": 680, "height": 860})
        page.locator('[data-node="source"]').evaluate("el => el.focus({preventScroll: true})")
        assert page.locator(".studio-map-scroll").evaluate("el => el.scrollLeft") > 0


def test_playground_calculates_bm25_cosine_and_temperature(browser, url):
    from math import exp, log
    from playwright.sync_api import expect

    with browser.new_page(viewport={"width": 1440, "height": 900}) as page:
        page.goto(url + "#cach-hoat-dong")
        page.locator("#bm25-query").select_option("hồ_sơ", timeout=2500)
        page.locator("#bm25-length").fill("0")
        first = page.locator('[data-bm25-doc="A"] [data-bm25-score]')
        assert float(first.get_attribute("data-bm25-score")) == pytest.approx(log(1 + 1.5 / 2.5) * 5 / 3.5)
        page.locator("#cosine-angle").fill("180")
        expect(page.locator("#cosine-value")).to_have_text("-1,000")
        page.locator("#temperature").fill("1")
        loss = page.locator("#infonce-loss")
        assert float(loss.get_attribute("data-loss")) == pytest.approx(log(1 + exp(-.4) + exp(-.6)))
        page.locator("#infonce-anchor").select_option("1")
        assert float(loss.get_attribute("data-loss")) == pytest.approx(log(1 + exp(-.75) + exp(-.6)))


def test_playground_marks_chunk_boundaries_and_recorded_tokens(browser, url):
    from playwright.sync_api import expect

    with browser.new_page(viewport={"width": 1440, "height": 900}) as page:
        page.goto(url + "#cach-hoat-dong")
        page.locator(".chunk-demo summary").click(timeout=2500)
        windows = page.locator("#chunk-windows button")
        windows.nth(1).click()
        expect(page.locator("#chunk-source mark")).to_have_count(6)
        start = page.locator("#chunk-selection").inner_text()
        page.locator("#chunk-format").select_option("txt")
        expect(page.locator("#chunk-selection")).to_contain_text("dòng")
        assert page.locator("#chunk-selection").inner_text() != start
        page.locator("#embedding-stages button").nth(1).click()
        expect(page.locator("#embedding-readout")).to_contain_text("PhoBERT")
        tokens = page.locator("#embedding-readout li")
        trace = json.loads((ROOT / "apps/academic-traces.json").read_text(encoding="utf-8"))[0]
        assert tokens.all_text_contents() == trace["query"]["subwords"]


def test_presentation_packets_leave_node_labels_visible(browser, url):
    with browser.new_page(viewport={"width": 1366, "height": 768}, reduced_motion="no-preference") as page:
        page.goto(url + "#cach-hoat-dong")
        page.locator("#presentation-toggle").click()
        seek = page.locator("#replay-seek")
        for position in (2400, 3520, 4640, 4870, 5350):
            seek.fill(str(position))
            collisions = page.locator("#studio-map").evaluate("""map => {
                const nodes = [...map.querySelectorAll('[data-node]')];
                const labels = [...map.querySelectorAll('[data-packet]:not([hidden]) rect')];
                return labels.flatMap(label => nodes.filter(node => {
                    const a = label.getBoundingClientRect(), b = node.getBoundingClientRect();
                    return Math.min(a.right, b.right) - Math.max(a.left, b.left) > 2
                        && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 2;
                }).map(node => node.dataset.node));
            }""")
            assert not collisions, (position, collisions)


def test_fullscreen_rejection_keeps_presentation_and_replay_position(browser, url):
    from playwright.sync_api import expect

    with browser.new_page(viewport={"width": 1280, "height": 720}) as page:
        page.goto(url + "#cach-hoat-dong")
        seek = page.locator("#replay-seek")
        seek.fill("5420")
        page.locator("#presentation-toggle").click()
        page.evaluate("""() => {
            document.querySelector('#cach-hoat-dong').requestFullscreen = () =>
                Promise.reject(new TypeError('Fullscreen denied by the browser'));
        }""")
        page.get_by_role("button", name="Toàn màn hình", exact=True).click(timeout=2500)
        expect(page.locator("#presentation-status")).to_contain_text("Đang dùng chế độ trình chiếu")
        expect(seek).to_have_value("5420")
        page.keyboard.press("Escape")
        expect(page.locator("#presentation-toggle")).to_be_focused()
        expect(seek).to_have_value("5420")
