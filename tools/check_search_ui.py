"""Exercise regulation search in Chrome with real app data and controlled response ordering."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from playwright.sync_api import Locator, Page, expect, sync_playwright


TYPO = "Điều kiện xét công nhận tốt bằng tốt nghiệp"
GRADUATION = "Điều kiện xét công nhận tốt nghiệp là gì?"
PILOT_01 = "Em đang đọc quy chế năm 2021. Nếu cả môn dồn vào vài buổi thì một ngày thầy được xếp nhiều nhất mấy giờ cho riêng môn đó?"
PILOT_9542 = "Việc làm KLTN có thể bị dừng giữa chừng không?"
LOADING = "Đang tìm các đoạn trong tài liệu…"


def show_card(card: Locator) -> None:
    disclosure = card.locator(":scope > .topic-panel")
    if disclosure.get_attribute("open") is None:
        disclosure.locator(":scope > summary").press("Enter")


def select_result(container: Locator, rank: int, is_desktop: bool) -> Locator:
    if is_desktop:
        rail_btn = container.locator(f".folio-rail .rail-card[data-rank='{rank}']")
        rail_btn.click()
        expect(rail_btn).to_have_attribute("aria-current", "true")
    card = container.locator(f".folio-stage > .topic[data-rank='{rank}']")
    expect(card).to_be_visible()
    show_card(card)
    return card


def reason(card: Locator, expected: str) -> Locator:
    detail = card.locator(".folio-drawers > .result-reason")
    expect(detail.locator(".drawer-body")).to_be_hidden()
    detail.locator(":scope > summary").press("Enter")
    expect(detail.locator(".drawer-body")).to_be_visible()
    expect(detail).to_contain_text(expected)
    return detail


def assert_unique_ids_and_aria(page: Page) -> None:
    issues = page.evaluate("""() => {
        const seen = new Set();
        const dupes = [];
        for (const el of document.querySelectorAll('#regulations [id]')) {
            if (!el.id) continue;
            if (seen.has(el.id)) dupes.push(el.id);
            seen.add(el.id);
        }
        const badControls = [];
        for (const el of document.querySelectorAll('#regulations [aria-controls]')) {
            const target = el.getAttribute('aria-controls');
            if (target === 'dropdown-options' && el.getAttribute('aria-expanded') === 'false') continue;
            if (target && !document.getElementById(target)) badControls.push(target);
        }
        return {dupes, badControls};
    }""")
    assert not issues["dupes"], f"Duplicate HTML IDs: {issues['dupes']}"
    assert not issues["badControls"], f"Broken aria-controls: {issues['badControls']}"


def save(page, folder, name):
    if folder:
        width = page.viewport_size["width"]
        page.screenshot(path=folder / f"{width}-{name}.png", caret="hide")


def assert_reflow(page: Page) -> None:
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), page.evaluate(
        "() => [innerWidth,document.documentElement.scrollWidth]")


def check_hcmus(page: Page, url: str, screenshots: Path | None) -> None:
    page.goto(url)
    is_desktop = page.viewport_size["width"] >= 1080
    root = page.locator("#regulations")
    picker = root.locator("#hcmus-cohort")
    field = root.locator("#question textarea")
    submit = root.locator("#search-button")
    feedback = root.locator("#search-feedback")
    main = root.get_by_role("tab", name="Kết quả kết hợp (Hybrid)")
    keywords = root.get_by_role("tab", name="Từ khóa (BM25)", exact=True)
    ranked_box = page.locator("#ranked-tab")
    keyword_box = page.locator("#keyword-tab")
    primary_cards = ranked_box.locator(".topic")
    keyword_cards = keyword_box.locator(".topic")
    save(page, screenshots, "trang-dau")
    expect(field).to_be_visible()
    expect(picker.locator("input:checked")).to_have_count(0)
    page.get_by_role("button", name="Khi nào sinh viên được hoãn thi?").click()
    expect(feedback).to_contain_text("Chọn khóa tuyển sinh")
    expect(primary_cards).to_have_count(0)

    picker.get_by_role("radio", name="Trước K21", exact=True).check()
    expect(root.locator("#cohort-unavailable")).to_contain_text("chưa có quy chế nền")
    submit.click()
    expect(primary_cards).to_have_count(0)
    general = picker.get_by_role("radio", name="Tra cứu chung", exact=True)
    general.check()
    general.focus()
    page.keyboard.press("Tab")
    expect(field).to_be_focused()
    expect(field).to_have_css("outline-style", "solid")
    field.fill(PILOT_01)
    field.press("Enter")
    expect(primary_cards).to_have_count(3)
    if is_desktop:
        expect(ranked_box.locator(".folio-rail .rail-card:visible")).to_have_count(3)
        expect(ranked_box.locator(".folio-stage > .topic:visible")).to_have_count(1)
    else:
        expect(ranked_box.locator(".folio-rail")).to_be_hidden()
        expect(ranked_box.locator(".folio-stage > .topic:visible")).to_have_count(3)
    assert_unique_ids_and_aria(page)
    expect(primary_cards.first.locator(".reference")).to_contain_text("Quy chế 2021 · Điều 6")
    expect(primary_cards.locator(".result-reason .rank-badge")).to_have_text(
        ["Điểm Hybrid 0,977", "Điểm Hybrid 0,847", "Điểm Hybrid 0,780"])
    main.press("ArrowRight")
    expect(keywords).to_be_focused()
    expect(keyword_cards.locator(".result-reason .rank-badge")).to_have_text(
        ["Điểm BM25 17,212", "Điểm BM25 16,605", "Điểm BM25 15,404"])
    expect(page.locator("#keyword-tab .match-notice")).to_contain_text("BM25")
    expect(page.locator("#ranked-tab .match-notice")).to_have_count(0)
    keywords.press("Home")
    expect(main).to_have_attribute("aria-selected", "true")
    picker.get_by_role("radio", name="K26 trở đi", exact=True).check()
    field.fill(TYPO)
    field.press("Enter")
    first = select_result(ranked_box, 1, is_desktop)
    expect(first.locator(".reference")).to_have_text("Quy chế 2026 · Điều 19 · Khoản 1")
    expect(first).to_have_attribute("data-chunk", "hcmus-qcdt-2026:dieu-19:0001")
    expect(first.locator(".topic-panel")).to_have_attribute("open", "")
    expect(first.locator(".result-reason .rank-badge")).to_have_text("Điểm Hybrid 0,802")
    for title in ("Chọn Khoản điều kiện", "Đoạn ưu tiên trong cùng Điều", "Bản ChatGPT chép từ scan"):
        expect(first.get_by_text(title, exact=False).first).to_be_visible()
    primary_body = first.locator(".topic-body > .folio-body > .primary-passage")
    expect(primary_body.locator(".printed-points > li")).to_have_count(6)
    assert [text[:2] for text in primary_body.locator(".printed-points > li").all_text_contents()] == [
        "a)", "b)", "c)", "d)", "e)", "f)"]
    expect(primary_body).to_contain_text("Tích lũy đủ số học phần")
    detail_typo = reason(first, "Guarded A2 · G2_statutory_list")
    expect(detail_typo).to_contain_text("hcmus-qcdt-2026:dieu-19:0006")
    orig_drawer = detail_typo.locator("details.original-excerpt")
    orig_drawer.locator("> summary").press("Enter")
    expect(orig_drawer).to_contain_text("Trưởng Ban thư ký")
    orig_drawer.locator("> summary").press("Enter")
    toc_btn = first.locator(".topic-body > .reading-toolbar > .toc-toggle-btn")
    toc = first.locator(".topic-body > .clause-toc")
    toc_btn.press("Enter")
    expect(toc).to_be_visible()
    expect(toc.get_by_role("button", name=re.compile(r"^Khoản "))).to_have_count(5)
    expect(toc.get_by_role("button", name=re.compile(r"^Khoản 5"))).to_contain_text("Có đoạn được tìm thấy")
    toc.get_by_role("button", name=re.compile(r"^Khoản 5")).press("Space")
    panel = first.locator(".topic-body > .folio-body > .clause-panel:visible")
    expect(panel.get_by_role("heading")).to_be_focused()
    expect(panel).to_contain_text("Quy trình, thủ tục xét và công nhận tốt nghiệp")
    expect(first.locator(".topic-body > .clause-quickbar")).to_be_visible()
    expect(panel.get_by_role("link", name="QĐ 3087/QĐ-KHTN")).to_have_attribute(
        "href", re.compile(r"https://www\.hcmus\.edu\.vn/.+QD3087_.+\.pdf$"))
    save(page, screenshots, "khoan-1-tu-khoan-5")
    assert_reflow(page)
    panel.get_by_role("button", name="Về đoạn ưu tiên").press("Enter")
    expect(first.locator(".topic-body > .reading-toolbar .passage-label")).to_be_focused()
    expect(first.locator(".topic-body > .clause-quickbar")).to_be_hidden()
    expect(first).to_have_attribute("data-chunk", "hcmus-qcdt-2026:dieu-19:0001")
    if is_desktop:
        # Verify keyboard ArrowDown switching on Left Rail preserves focus
        rail1 = ranked_box.locator(".folio-rail .rail-card[data-rank='1']")
        rail1.focus()
        page.keyboard.press("ArrowDown")
        expect(ranked_box.locator(".folio-rail .rail-card[data-rank='2']")).to_be_focused()
        page.keyboard.press("ArrowDown")
        expect(ranked_box.locator(".folio-rail .rail-card[data-rank='3']")).to_be_focused()
        related = ranked_box.locator(".folio-stage > .topic[data-rank='3']")
    else:
        related = select_result(ranked_box, 3, False)
    expect(related.locator(".reference")).to_contain_text("Điều 12")
    expect(related.locator(".topic-body > .clause-toc [data-clause]")).not_to_have_count(0)
    related.locator(".related-articles > summary").click()
    expect(related.locator(".edition summary", has_text="Điều 13 · Khoản 4")).to_be_visible()

    picker.get_by_role("radio", name="K24", exact=True).check()
    field.fill("Điểm trung bình tích lũy được tính như thế nào theo quy chế 2026 và xếp loại ra sao?")
    field.press("Enter")
    expect(page.locator("#ranked-tab .sent-query")).to_contain_text("K24 · Quy chế 2021")
    expect(page.locator("#ranked-tab .scope-guidance")).to_contain_text("Trường lựa chọn")
    table_rank = int(primary_cards.filter(has=page.locator(".reference", has_text="Điều 15")).first.get_attribute("data-rank"))
    table_card = select_result(ranked_box, table_rank, is_desktop)
    table_card.locator(".topic-body > .reading-toolbar > .toc-toggle-btn").click()
    table_toc = table_card.locator(".topic-body > .clause-toc")
    table_toc.get_by_role("button", name=re.compile(r"^Khoản 2")).click()
    panel = table_card.locator(".topic-body > .folio-body > .clause-panel:visible")
    expect(panel.locator("math")).to_have_count(1)
    original_tables = panel.locator(":scope > .table-scroll")
    expect(original_tables.locator("table")).to_have_count(2)
    expect(panel.get_by_role("link", name="Xem QĐ 91/QĐ-KHTN")).to_be_visible()
    expect(original_tables.get_by_text("Từ 6 đến cận 7", exact=True)).to_be_visible()
    amendment = panel.locator(":scope > details[data-evidence-kind='amendment']")
    expect(amendment).to_have_count(1)
    amendment.locator("summary").click()
    expect(amendment).to_have_attribute("open", "")
    expect(amendment.get_by_role("table")).to_have_count(1)
    expect(amendment.get_by_role("row", name=re.compile(r"6 đến dưới 7.*Trung bình khá"))).to_be_visible()
    expect(amendment.get_by_role("row", name=re.compile(r"5 đến dưới 6.*Trung bình.*Đạt"))).to_be_visible()
    for table in [*original_tables.all(), *amendment.locator(".table-scroll").all()]:
        table.focus()
        expect(table).to_be_focused()
    save(page, screenshots, "bang-gpa-va-qd91")
    assert_reflow(page)

    page.add_style_tag(content="""
        #regulations * {line-height:1.5!important; letter-spacing:.12em!important;word-spacing:.16em!important;}
        #regulations p {margin-block-end:2em!important;}
        """)
    expect(panel.get_by_text("Từ 6 đến cận 7", exact=True)).to_be_visible()
    assert_reflow(page)
    page.reload()
    picker.get_by_role("radio", name="Tra cứu chung", exact=True).check()
    field.fill("jjjqzxvqqqzz")
    field.press("Enter")
    expect(primary_cards).to_have_count(3)
    keywords.click()
    expect(page.locator("#keyword-tab .empty-keywords")).to_contain_text("Không có từ khóa")
    expect(keyword_cards).to_have_count(0)
    field.fill(" ")
    field.press("Enter")
    expect(feedback).to_contain_text("Nhập câu hỏi")
    expect(primary_cards).to_have_count(0)
    field.fill("sinh viên " * 300)
    field.press("Enter")
    expect(root.locator("#search-status")).to_contain_text("vượt giới hạn")


def check_d1(page: Page, url: str, screenshots: Path | None) -> None:
    page.goto(url)
    is_desktop = page.viewport_size["width"] >= 1080
    hcmus = page.get_by_role("tab", name="HCMUS", exact=True)
    hcmus.press("ArrowRight")
    d1 = page.get_by_role("tab", name="Quy chế UIT (ViRHE4QA)", exact=True)
    expect(d1).to_be_focused()
    expect(d1).to_have_attribute("aria-selected", "true")
    picker = page.locator("#uit-track")
    field = page.locator("#d1-question textarea")
    button = page.locator("#d1-submit")
    feedback = page.locator("#d1-feedback")
    d1_box = page.locator("#d1-results")
    cards = d1_box.locator(".topic")
    expect(field).to_be_visible()
    button.click()
    expect(feedback).to_contain_text("Chọn hệ đào tạo")
    picker.get_by_role("radio", name="Chính quy", exact=True).check()
    button.press("Shift+Tab")
    expect(field).to_be_focused()
    field.fill(GRADUATION.rstrip("?"))
    field.press("Enter")
    # The optional corpus can still be building when the HCMUS form first becomes ready.
    expect(cards).to_have_count(3, timeout=120000)
    first = select_result(d1_box, 1, is_desktop)
    expect(first.locator(".reference")).to_contain_text("Đào tạo đại học chính quy theo học chế tín chỉ · Điều 33 · Khoản 1")
    expect(first.get_by_text("Chọn Khoản điều kiện", exact=False).first).to_be_visible()
    expect(first.locator(".folio-body")).to_contain_text("nghĩa vụ học phí")
    detail = reason(first, "Cosine của tiêu đề Điều truy xuất ban đầu (Điều 33): 0,79.")
    expect(detail).to_contain_text("Guarded A2 · G2_statutory_list")
    expect(detail).to_contain_text("raw_excel/train.xlsx")
    expect(first.locator(".d1-citation")).to_contain_text("Trang PDF 25–26")
    expect(first.get_by_role("link", name="Mở PDF UIT · trang 25–26")).to_be_visible()
    source = first.locator(".d1-source-drawer > summary")
    source.press("Enter")
    expect(first.locator(".d1-source-drawer .d1-text")).to_contain_text("nghĩa vụ học phí")
    source.press("Enter")
    expect(first.locator(".d1-source-drawer .d1-text")).to_be_hidden()
    save(page, screenshots, "uit-chinh-quy")
    picker.get_by_role("radio", name="Từ xa", exact=True).check()
    expect(cards).to_have_count(0)
    field.press("Enter")
    first = select_result(d1_box, 1, is_desktop)
    # Semantic expectation from the pinned ViRHE4QA train.xlsx row 1273.
    expect(first.locator(".reference")).to_contain_text("Đào tạo từ xa trình độ đại học · Điều 19 · Khoản 1")
    expect(first.get_by_text("Chọn Khoản điều kiện", exact=False).first).to_be_visible()
    passage_tx = first.locator(".folio-body .d1-text")
    for condition in (
        "không bị truy cứu trách nhiệm hình sự, không bị kỷ luật từ mức đình chỉ học tập",
        "Hoàn thành nghĩa vụ học phí",
        "Hoàn thành chương trình đào tạo theo quy định",
    ):
        expect(passage_tx).to_contain_text(condition)
    expect(passage_tx).not_to_contain_text("Hiệu trưởng ký quyết định")
    detail_tx = reason(first, "Cosine của tiêu đề Điều truy xuất ban đầu (Điều 19): 0,74.")
    expect(detail_tx).to_contain_text("Guarded A2 · G2_statutory_list")
    expect(detail_tx.locator(".rank-badge")).to_have_text("Điểm Hybrid 0,999")
    original_tx = detail_tx.locator(".original-excerpt")
    original_tx.locator(":scope > summary").press("Enter")
    expect(original_tx).to_have_attribute("open", "")
    expect(original_tx.locator(".d1-text")).to_contain_text("Điều 19. Điều kiện xét tốt nghiệp và công nhận tốt nghiệp")
    expect(first.locator(".d1-citation")).to_contain_text("Chưa đối chiếu được đúng trang PDF")
    expect(first.get_by_role("link", name=re.compile("Mở .*PDF UIT"))).to_have_count(0)
    field.fill(GRADUATION)
    field.press("Enter")
    expect(cards.first).to_have_attribute("data-chunk",
                                          re.compile(r"^f97d7f9759318949.*:0000$"))
    title_match = select_result(d1_box, 1, is_desktop)
    expect(title_match.locator(".heading-note-inline")).to_contain_text("Cosine đo độ gần nghĩa của tiêu đề")
    expect(title_match.locator(".d1-source-drawer")).to_contain_text("Hoàn thành nghĩa vụ học phí")
    expect(title_match.locator(".d1-citation")).to_contain_text("1273")
    picker.get_by_role("radio", name="Tra cứu chung", exact=True).check()
    field.fill(PILOT_9542)
    field.press("Enter")
    expect(cards.locator(".result-reason .rank-badge")).to_have_text(
        ["Điểm Hybrid 0,997", "Điểm Hybrid 0,973", "Điểm Hybrid 0,848"])
    route_pattern = "**/gradio_api/run/search_d1"
    page.route(route_pattern, lambda route: route.abort("internetdisconnected"), times=1)
    field.press("Enter")
    expect(feedback).to_contain_text("Hãy thử lại")
    expect(field).to_have_value(PILOT_9542)
    field.press("Enter")
    expect(cards).to_have_count(3)
    assert_unique_ids_and_aria(page)
    assert_reflow(page)


def check_response_order(page: Page, url: str) -> None:
    page.add_init_script("""
        const realFetch = window.fetch;
        window.searchFinished = [];
        window.fetch = async (resource, options) => {
            if (!String(resource).endsWith("/gradio_api/run/search")) return realFetch(resource, options);
            const {signal, ...request} = options;
            try { return await realFetch(resource, request); }
            finally { window.searchFinished.push(JSON.parse(request.body).data[0]); }
        };
        """)
    page.goto(url)
    field = page.locator("#question textarea")
    notice = page.locator("#search-feedback")
    scope = page.locator("#hcmus-cohort")
    ranked = page.locator("#ranked-response")
    lexical = page.locator("#keyword-response")
    scope.get_by_role("radio", name="K26 trở đi", exact=True).check()
    held = []
    pattern = "**/gradio_api/run/search"
    page.route(pattern, lambda route: held.append(route))
    for i, query in enumerate((TYPO, "Khi nào sinh viên được hoãn thi?", TYPO, TYPO), 1):
        field.fill(query)
        with page.expect_request(lambda req: req.url.endswith("/run/search")):
            field.press("Enter")
        page.wait_for_function("document.querySelector('#regulations').dataset.searchState === 'loading'")
        expect(notice).to_have_text(LOADING)
        assert len(held) == i
    latest = held[-1].fetch()
    held[-1].fulfill(response=latest)
    expect(ranked.locator(".topic").first).to_have_attribute("data-chunk", "hcmus-qcdt-2026:dieu-19:0001")
    visible_before = (ranked.inner_html(), lexical.inner_html())
    assert all(visible_before)
    held[2].abort("internetdisconnected")
    held[1].fulfill(response=held[1].fetch())
    held[0].fulfill(response=held[0].fetch())
    page.wait_for_function("window.searchFinished.length === 4")
    assert visible_before == (ranked.inner_html(), lexical.inner_html())
    expect(notice).to_have_text("Đã tìm thấy các đoạn liên quan.")
    with page.expect_request(lambda req: req.url.endswith("/run/search")):
        field.press("Enter")
    scope.get_by_role("radio", name="K24", exact=True).check()
    held[-1].fulfill(response=held[-1].fetch())
    page.wait_for_function("window.searchFinished.length === 5")
    expect(ranked.locator(".topic")).to_have_count(0)
    expect(notice).to_contain_text("đã thay đổi")
    field.dispatch_event("compositionstart")
    field.dispatch_event("keydown", {"key": "Enter", "isComposing": True})
    field.dispatch_event("compositionend")
    assert len(held) == 5
    uit = page.get_by_role("tab", name="Quy chế UIT (ViRHE4QA)", exact=True)
    if uit.is_visible():
        with page.expect_request(lambda req: req.url.endswith("/run/search")):
            field.press("Enter")
        uit.click()
        page.get_by_role("tab", name="HCMUS", exact=True).click()
        held[-1].fulfill(response=held[-1].fetch())
        page.wait_for_function("window.searchFinished.length === 6")
        expect(ranked.locator(".topic")).to_have_count(0)
    with page.expect_request(lambda req: req.url.endswith("/run/search")):
        field.press("Enter")
    held[-1].fulfill(status=500, content_type="application/json", body='{"error":"Model unavailable"}')
    expect(notice).to_contain_text("Hãy thử lại")
    expect(field).to_have_value(TYPO)
    expect(ranked.locator(".topic")).to_have_count(0)
    page.unroute(pattern)
    field.press("Enter")
    expect(ranked.locator(".topic")).to_have_count(3)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:7860")
    parser.add_argument("--d1", action="store_true", help="Also exercise the ViRHE4QA tab")
    parser.add_argument("--screenshots", type=Path, help="New directory for PNG evidence")
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=False)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        for width, height in ((1440, 900), (1280, 720), (440, 800), (390, 800), (320, 740)):
            page = browser.new_page(viewport={"width": width, "height": height}, locale="vi-VN")
            page.set_default_timeout(15000)
            check_hcmus(page, args.url, args.screenshots)
            if args.d1:
                check_d1(page, args.url, args.screenshots)
            page.close()
            print(f"Chrome {width} x {height}: passed", flush=True)
        page = browser.new_page()
        check_response_order(page, args.url)
        print("Chrome: A/B/A, duplicate send, late failure, stale cohort and IME checks passed", flush=True)
        browser.close()


if __name__ == "__main__":
    main()
