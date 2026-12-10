() => {
    document.documentElement.lang = "vi";
    const root = document.getElementById("regulations");
    const announcer = document.getElementById("folio-live-announcer");
    let announcementFrame = 0;
    let copyRequest = 0;

    function clearAnnouncement() {
        cancelAnimationFrame(announcementFrame);
        if (!announcer) return;
        announcer.textContent = "";
    }

    function clearContextFeedback() {
        copyRequest++;
        clearAnnouncement();
    }

    function announce(message) {
        clearAnnouncement();
        if (!announcer || !message) return;
        announcementFrame = requestAnimationFrame(() => { announcer.textContent = message; });
    }

    /* ======================================================================
       1. Theme Controller (System Default + Persisted Choice, Zero Flash)
       ====================================================================== */
    const THEME_KEY = "unisearch_theme_v1";
    const systemDarkMq = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
    let themeMode = "system";
    let themeFrame = 0;

    function applyTheme(theme, mode) {
        themeMode = mode;
        const isDark = theme === "dark";
        const html = document.documentElement;
        if (html.dataset.theme !== theme) {
            // Foreground and background tokens change in the same painted frame.
            html.setAttribute("data-theme-changing", "");
            cancelAnimationFrame(themeFrame);
            themeFrame = requestAnimationFrame(() => {
                themeFrame = requestAnimationFrame(() => html.removeAttribute("data-theme-changing"));
            });
        }
        html.dataset.theme = theme;
        html.classList.toggle("dark", isDark);
        document.body.classList.toggle("dark", isDark);
        const btn = document.getElementById("theme-toggle");
        if (btn) {
            btn.setAttribute("aria-pressed", String(isDark));
            const moon = btn.querySelector(".theme-ico-moon");
            const sun = btn.querySelector(".theme-ico-sun");
            const label = btn.querySelector("#theme-label");
            if (moon) moon.toggleAttribute("hidden", isDark);
            if (sun) sun.toggleAttribute("hidden", !isDark);
            if (label) label.textContent = isDark ? "Sáng" : "Tối";
            btn.setAttribute("title", isDark ? "Chuyển sang giao diện Sáng" : "Chuyển sang giao diện Tối");
        }
    }

    (() => {
        let saved = null;
        try { saved = localStorage.getItem(THEME_KEY); } catch {}
        if (saved === "dark" || saved === "light") {
            applyTheme(saved, "manual");
        } else {
            applyTheme(systemDarkMq && systemDarkMq.matches ? "dark" : "light", "system");
        }
    })();

    if (systemDarkMq) {
        const onSystemThemeChange = event => {
            if (themeMode === "system") applyTheme(event.matches ? "dark" : "light", "system");
        };
        if (systemDarkMq.addEventListener) systemDarkMq.addEventListener("change", onSystemThemeChange);
    }

    const themeBtn = document.getElementById("theme-toggle");
    if (themeBtn) {
        themeBtn.addEventListener("click", () => {
            const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
            try { localStorage.setItem(THEME_KEY, next); } catch {}
            applyTheme(next, "manual");
            announce(next === "dark" ? "Đã chuyển sang giao diện Tối." : "Đã chuyển sang giao diện Sáng.");
        });
    }

    /* ======================================================================
       2. Search Request Lifecycle (A/B/A, Stale Invalidation, IME, HTTP 500)
       ====================================================================== */
    function bindSearch({field, button, scope, endpoint, feedback, stateKey, invalidScope,
                         publish, clear, payload = (query, selection) => [query, selection],
                         draftMessage = () => "Bạn đã thay đổi nội dung tra cứu. Nhấn Tra cứu để xem kết quả mới.",
                         isSearchable = () => true,
                         timeoutMs = 120000, slowDelayMs = 0, slowMessage = ""}) {
        const question = root.querySelector(field);
        const submit = root.querySelector(button);
        const note = root.querySelector(feedback);
        let current = null;
        let hasSubmitted = false;
        let composing = false;

        function state(value, message = "") {
            root.dataset[stateKey] = value;
            if (note && note.textContent !== message) note.textContent = message;
        }
        function invalidate(message) {
            current?.abort();
            current = null;
            clear();
            const nextMessage = message === undefined ? draftMessage() : message;
            if (hasSubmitted) state("draft", nextMessage);
            else state("ready", "");
        }
        async function search() {
            invalidate("");
            const query = question.value.trim();
            const selection = scope();
            if (!selection) {
                state("error", typeof invalidScope === "function" ? invalidScope() : invalidScope);
                return;
            }
            if (!query) {
                state("error", "Nhập câu hỏi để tra cứu.");
                return;
            }
            if (isSearchable(selection)) hasSubmitted = true;
            const controller = new AbortController();
            current = controller;
            const timeout = setTimeout(() => controller.abort(), timeoutMs);
            const slowTimer = slowDelayMs && slowMessage
                ? setTimeout(() => { if (current === controller) state("loading", slowMessage); }, slowDelayMs)
                : null;
            state("loading", "Đang tìm các đoạn trong tài liệu…");
            try {
                const response = await fetch(new URL("./gradio_api/run/" + endpoint, location.href), {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({data: payload(query, selection)}),
                    signal: controller.signal
                });
                if (!response.ok) throw new Error("Search request failed");
                const {data} = await response.json();
                if (current !== controller) return;
                if (!Array.isArray(data) || !data.every(value => typeof value === "string")) {
                    throw new Error("Invalid search response");
                }
                const message = publish(data);
                state("ready", message);
            } catch {
                if (current === controller) state("error", "Không thể hoàn tất tra cứu. Hãy thử lại.");
            } finally {
                clearTimeout(timeout);
                if (slowTimer) clearTimeout(slowTimer);
                if (current === controller) current = null;
            }
        }
        question.addEventListener("input", () => invalidate());
        question.addEventListener("compositionstart", () => { composing = true; });
        question.addEventListener("compositionend", () => { composing = false; });
        question.addEventListener("keydown", event => {
            if (event.key !== "Enter" || event.shiftKey) return;
            // Suppress Gradio's submit listener during IME without preventing composition.
            event.stopImmediatePropagation();
            if (event.isComposing || event.keyCode === 229 || composing) return;
            event.preventDefault();
            search();
        }, true);
        submit.addEventListener("click", event => {
            // The named Gradio event remains available to API clients.
            event.stopImmediatePropagation();
            search();
        }, true);
        state("ready");
        return {
            invalidate,
            leave() { if (current) invalidate("Nhấn Tra cứu để gửi lại câu hỏi."); },
            example(text) {
                question.value = text;
                question.dispatchEvent(new Event("input", {bubbles: true}));
                search();
            }
        };
    }

    const hcmusPicker = root.querySelector("#hcmus-cohort");
    const hcmusStatus = root.querySelector("#search-status");
    const ranked = root.querySelector("#ranked-response");
    const lexical = root.querySelector("#keyword-response");
    const hcmus = bindSearch({
        field: "#question textarea", button: "#search-button", endpoint: "search",
        scope: () => hcmusPicker.querySelector("input:checked")?.value,
        feedback: "#search-feedback", stateKey: "searchState",
        invalidScope: "Chọn khóa tuyển sinh trước khi tra cứu.",
        isSearchable: selection => selection !== "Trước K21",
        draftMessage: () => (hcmusPicker.querySelector("input:checked")?.value === "Trước K21"
            ? "" : "Bạn đã thay đổi nội dung tra cứu. Nhấn Tra cứu để xem kết quả mới."),
        clear() {
            ranked.replaceChildren();
            lexical.replaceChildren();
            hcmusStatus.textContent = "";
        },
        publish([primary, keywords, notice]) {
            ranked.innerHTML = primary;
            lexical.innerHTML = keywords;
            hcmusStatus.textContent = primary ? "" : notice;
            return ranked.querySelector(".topic") ? "Đã tìm thấy các đoạn liên quan." : "";
        }
    });
    hcmusPicker.addEventListener("change", () => hcmus.invalidate());
    root.querySelector("#sample-questions")?.addEventListener("click", event => {
        const choice = event.target.closest("button[data-example]");
        if (choice) hcmus.example(choice.dataset.query || choice.textContent.trim());
    });

    const d1Picker = root.querySelector("#uit-track");
    let d1;
    if (d1Picker) {
        const response = root.querySelector("#d1-response");
        d1 = bindSearch({
            field: "#d1-question textarea", button: "#d1-submit", endpoint: "search_d1",
            scope: () => d1Picker.querySelector("input:checked")?.value,
            feedback: "#d1-feedback", stateKey: "d1State",
            invalidScope: "Chọn hệ đào tạo trước khi tra cứu.",
            timeoutMs: 360000,
            slowDelayMs: 5000,
            slowMessage: "Đang khởi tạo chỉ mục ViRHE4QA lần đầu trên CPU (có thể mất vài phút), vui lòng đợi…",
            clear() { response.replaceChildren(); },
            publish([html]) {
                response.innerHTML = html;
                return response.querySelector(".topic") ? "Đã tìm thấy các đoạn liên quan." : "";
            }
        });
        d1Picker.addEventListener("change", () => d1.invalidate());
        root.querySelector("#d1-examples")?.addEventListener("click", event => {
            const choice = event.target.closest("button[data-example]");
            if (choice) d1.example(choice.dataset.query || choice.textContent.trim());
        });
    }

    window.uniSearchBind = bindSearch;

    /* ======================================================================
       3. Folio Split Master-Detail Rail Switching (Zero Scroll Jump & Focus Safe)
       ====================================================================== */
    const desktopMq = window.matchMedia ? window.matchMedia("(min-width: 1080px)") : null;

    function activateFolioRank(workspace, rank, {openPanel = true, focusRail = false, announceChange = true} = {}) {
        const savedY = window.scrollY;
        const targetRank = String(rank);
        workspace.dataset.activeRank = targetRank;
        let targetTitle = "";
        let targetRailBtn = null;

        workspace.querySelectorAll(":scope > .folio-rail > .rail-card").forEach(btn => {
            const active = btn.dataset.rank === targetRank;
            btn.setAttribute("aria-current", String(active));
            btn.tabIndex = active ? 0 : -1;
            if (active) targetRailBtn = btn;
        });

        workspace.querySelectorAll(":scope > .folio-stage > .topic").forEach(section => {
            const active = section.dataset.rank === targetRank;
            section.classList.toggle("is-active-folio", active);
            if (active) {
                const panel = section.querySelector(":scope > .topic-panel");
                if (panel && openPanel && !panel.open) panel.open = true;
                targetTitle = section.querySelector(".topic-title")?.textContent?.trim() || "";
            }
        });

        if (focusRail && targetRailBtn && targetRailBtn.getClientRects().length) {
            targetRailBtn.focus({preventScroll: true});
        }
        window.scrollTo({top: savedY, behavior: "instant"});
        if (announceChange && targetTitle) {
            announce(`Đang xem kết quả hạng ${targetRank}: ${targetTitle}`);
        }
    }

    if (desktopMq && desktopMq.addEventListener) {
        desktopMq.addEventListener("change", event => {
            const activeEl = document.activeElement;
            if (!activeEl || !root.contains(activeEl)) return;
            if (!event.matches) {
                // Narrowed below 1080px: rail hidden; recover focus to active card summary
                const railCard = activeEl.closest(".rail-card");
                if (railCard) {
                    const ws = railCard.closest(".folio-workspace");
                    const rank = railCard.dataset.rank;
                    const summary = ws?.querySelector(`:scope > .folio-stage > .topic[data-rank="${rank}"] > .topic-panel > .topic-summary`);
                    summary?.focus({preventScroll: true});
                }
            } else {
                // Widened to >= 1080px: ensure focused topic is the active desktop folio
                const topic = activeEl.closest(".folio-stage > .topic");
                if (topic && !topic.classList.contains("is-active-folio")) {
                    const ws = topic.closest(".folio-workspace");
                    if (ws && topic.dataset.rank) {
                        activateFolioRank(ws, topic.dataset.rank, {openPanel: false, focusRail: false, announceChange: false});
                    }
                }
            }
        });
    }

    /* ======================================================================
       4. Compact In-Place Clause Navigator (Zero Scroll Jump & Focus Recovery)
       ====================================================================== */
    function getClauseScope(el) {
        return el.closest(".edition") || el.closest(".topic-body");
    }

    function returnToPrimaryExcerpt(scope, focusTarget = "label") {
        const savedY = window.scrollY;
        const primaryPassage = scope.querySelector(":scope > .folio-body > .primary-passage");
        const panels = scope.querySelectorAll(":scope > .folio-body > .clause-panel");
        const toolbar = scope.querySelector(":scope > .reading-toolbar");
        const quickbar = scope.querySelector(":scope > .clause-quickbar");
        const toc = scope.querySelector(":scope > .clause-toc");
        const toggleBtn = toolbar?.querySelector(".toc-toggle-btn");

        panels.forEach(panel => { panel.hidden = true; });
        if (primaryPassage) primaryPassage.hidden = false;
        if (quickbar) quickbar.hidden = true;
        if (toc) toc.hidden = true;
        if (toggleBtn) toggleBtn.setAttribute("aria-expanded", "false");

        scope.querySelectorAll(":scope > .clause-toc button[data-clause], :scope > .clause-quickbar button[data-clause]").forEach(btn => {
            const isPrimary = btn.dataset.primary === "true";
            btn.setAttribute("aria-expanded", "false");
            btn.setAttribute("aria-current", String(isPrimary));
        });

        const labelEl = toolbar?.querySelector(".passage-label") || scope.querySelector(":scope > .folio-body .passage-label");
        const coordEl = toolbar?.querySelector(".reading-status-coord");
        const returnBtn = toolbar?.querySelector(".btn-return");
        if (labelEl) {
            labelEl.textContent = labelEl.dataset.primaryLabel || "Đoạn được tìm thấy";
            labelEl.classList.remove("is-extra");
        }
        if (coordEl) { coordEl.hidden = true; coordEl.textContent = ""; }
        if (returnBtn) returnBtn.hidden = true;

        if (focusTarget === "toggle" && toggleBtn && toggleBtn.getClientRects().length) {
            toggleBtn.focus({preventScroll: true});
        } else if (labelEl && labelEl.getClientRects().length) {
            labelEl.focus({preventScroll: true});
        } else if (toggleBtn) {
            toggleBtn.focus({preventScroll: true});
        }
        window.scrollTo({top: savedY, behavior: "instant"});
    }

    function selectClauseInPlace(scope, clauseKey, sourceControl) {
        const savedY = window.scrollY;
        const primaryPassage = scope.querySelector(":scope > .folio-body > .primary-passage");
        const targetPanel = [...scope.querySelectorAll(":scope > .folio-body > .clause-panel")]
            .find(panel => panel.dataset.clauseBody === clauseKey);
        if (!targetPanel) return;

        const toolbar = scope.querySelector(":scope > .reading-toolbar");
        const quickbar = scope.querySelector(":scope > .clause-quickbar");
        const toc = scope.querySelector(":scope > .clause-toc");
        const toggleBtn = toolbar?.querySelector(".toc-toggle-btn");
        const fromQuickbar = Boolean(sourceControl?.classList.contains("quick-chip"));

        // If user clicks an unnumbered "Đọc toàn Điều" toggle while already open -> return
        if (sourceControl?.classList.contains("toc-toggle-btn") && !targetPanel.hidden) {
            returnToPrimaryExcerpt(scope, "toggle");
            return;
        }

        scope.querySelectorAll(":scope > .folio-body > .clause-panel").forEach(panel => {
            panel.hidden = panel !== targetPanel;
        });
        if (primaryPassage) primaryPassage.hidden = true;
        if (toc) toc.hidden = true;
        if (toggleBtn) {
            toggleBtn.setAttribute("aria-expanded", sourceControl?.classList.contains("toc-toggle-btn") ? "true" : "false");
        }
        if (quickbar) quickbar.hidden = false;

        scope.querySelectorAll(":scope > .clause-toc button[data-clause], :scope > .clause-quickbar button[data-clause]").forEach(btn => {
            const selected = btn.dataset.clause === clauseKey;
            btn.setAttribute("aria-expanded", String(selected));
            btn.setAttribute("aria-current", String(selected));
        });

        const clauseLabel = sourceControl?.dataset.clauseLabel || "";
        const clausePages = sourceControl?.dataset.clausePages || "";
        const labelEl = toolbar?.querySelector(".passage-label");
        const coordEl = toolbar?.querySelector(".reading-status-coord");
        const returnBtn = toolbar?.querySelector(".btn-return");
        if (labelEl && clauseLabel) {
            labelEl.textContent = `Nội dung đọc thêm · ${clauseLabel}`;
            labelEl.classList.add("is-extra");
        }
        if (coordEl && clausePages) {
            coordEl.textContent = `(${clausePages})`;
            coordEl.hidden = false;
        }
        if (returnBtn) returnBtn.hidden = false;

        const heading = targetPanel.querySelector("h3[tabindex='-1']");
        if (fromQuickbar && sourceControl.getClientRects().length) {
            sourceControl.focus({preventScroll: true});
        } else if (heading) {
            heading.focus({preventScroll: true});
        }
        window.scrollTo({top: savedY, behavior: "instant"});
        if (clauseLabel) announce(`Đang đọc nội dung đọc thêm: ${clauseLabel}`);
    }

    root.addEventListener("click", event => {
        // 1. Desktop left-rail card click
        const railCard = event.target.closest(".folio-rail .rail-card");
        if (railCard) {
            const ws = railCard.closest(".folio-workspace");
            if (ws) activateFolioRank(ws, railCard.dataset.rank, {openPanel: true, focusRail: true});
            return;
        }

        // 2. Sync mobile/narrow summary click with workspace active rank; keep active desktop folio open
        const topicSummary = event.target.closest(".folio-stage > .topic > .topic-panel > .topic-summary");
        if (topicSummary) {
            const panel = topicSummary.closest(".topic-panel");
            if (desktopMq?.matches && panel?.open) {
                event.preventDefault();
                return;
            }
            const section = topicSummary.closest(".topic");
            const ws = section?.closest(".folio-workspace");
            if (ws && section?.dataset.rank) {
                ws.dataset.activeRank = section.dataset.rank;
                ws.querySelectorAll(":scope > .folio-rail > .rail-card").forEach(btn => {
                    const active = btn.dataset.rank === section.dataset.rank;
                    btn.setAttribute("aria-current", String(active));
                    btn.tabIndex = active ? 0 : -1;
                });
                ws.querySelectorAll(":scope > .folio-stage > .topic").forEach(item => {
                    item.classList.toggle("is-active-folio", item === section);
                });
            }
            return;
        }

        // 3. Toggle compact 2-column TOC drawer
        const tocToggle = event.target.closest(".toc-toggle-btn[data-action='toggle-toc']");
        if (tocToggle) {
            const scope = getClauseScope(tocToggle);
            const toc = scope?.querySelector(":scope > .clause-toc");
            const quickbar = scope?.querySelector(":scope > .clause-quickbar");
            if (!toc) return;
            const willOpen = toc.hidden;
            const savedY = window.scrollY;
            toc.hidden = !willOpen;
            tocToggle.setAttribute("aria-expanded", String(willOpen));
            if (quickbar) {
                const readingExtra = Boolean(scope.querySelector(":scope > .folio-body > .clause-panel:not([hidden])"));
                quickbar.hidden = willOpen || !readingExtra;
            }
            if (willOpen) {
                const target = toc.querySelector("button[aria-current='true']") || toc.querySelector("button[data-clause]");
                target?.focus({preventScroll: true});
            } else {
                tocToggle.focus({preventScroll: true});
            }
            window.scrollTo({top: savedY, behavior: "instant"});
            return;
        }

        // 4. Select clause (from TOC drawer, quickbar, or unnumbered full-article button)
        const clauseBtn = event.target.closest("button[data-clause]");
        if (clauseBtn) {
            const scope = getClauseScope(clauseBtn);
            if (scope) selectClauseInPlace(scope, clauseBtn.dataset.clause, clauseBtn);
            return;
        }

        // 5. Return to matched / prioritized excerpt
        const returnBtn = event.target.closest(".return-to-excerpt");
        if (returnBtn) {
            const scope = getClauseScope(returnBtn);
            if (scope) {
                returnToPrimaryExcerpt(scope, "label");
                const primaryLabel = scope.querySelector(":scope > .reading-toolbar .passage-label")?.dataset.primaryLabel;
                announce(primaryLabel?.startsWith("Đoạn ưu tiên")
                    ? "Đã quay về đoạn ưu tiên." : "Đã quay về đoạn được tìm thấy.");
            }
        }
    });

    /* ======================================================================
       5. Overflow Menus, Tab-Leave Guards & Complete Keyboard Navigation
       ====================================================================== */
    function bindOverflow(tabs, label) {
        const menu = tabs?.querySelector(":scope > .tab-wrapper > .overflow-menu");
        const toggle = menu?.querySelector(":scope > button");
        const options = menu?.querySelector(":scope > .overflow-dropdown");
        if (!toggle || !options) return;
        options.id = tabs.id + "-overflow";
        toggle.setAttribute("aria-label", label);
        toggle.setAttribute("aria-controls", options.id);
        function update() {
            const expanded = !menu.classList.contains("hide") && !options.classList.contains("hide");
            toggle.setAttribute("aria-expanded", String(expanded));
        }
        new MutationObserver(update).observe(menu, {
            attributes: true, subtree: true, attributeFilter: ["class"]
        });
        options.addEventListener("click", () => {
            if (options.contains(document.activeElement)) toggle.focus();
        });
        menu.addEventListener("keydown", event => {
            if (event.key !== "Escape" || options.classList.contains("hide")) return;
            event.preventDefault();
            toggle.click();
            toggle.focus();
        });
        update();
    }
    const sourceTabs = root.querySelector("#source-tabs");
    sourceTabs?.querySelector('[role="tablist"]')?.setAttribute("aria-label", "Nguồn tra cứu");
    root.querySelector('#search-results [role="tablist"]')?.setAttribute("aria-label", "Phương pháp tra cứu");
    bindOverflow(sourceTabs, "Các nguồn tra cứu khác");
    bindOverflow(root.querySelector("#search-results"), "Các phương pháp tra cứu khác");
    if (sourceTabs) {
        const sources = sourceTabs.querySelector(":scope > .tab-wrapper");
        const active = () => sources.querySelector('[role="tab"][aria-selected="true"]')?.textContent.trim();
        const headerLink = root.querySelector(".app-brand .header-link");
        const syncHeaderLink = selected => {
            if (headerLink) headerLink.hidden = Boolean(selected && selected !== "HCMUS");
        };
        let previous = active();
        syncHeaderLink(previous);
        new MutationObserver(() => {
            const selected = active();
            if (!selected || selected === previous) return;
            clearContextFeedback();
            if (previous === "HCMUS") hcmus.leave();
            else if (previous === "Quy chế UIT (ViRHE4QA)") d1?.leave();
            else window.uniSearchLibrary?.leaveSearch();
            previous = selected;
            syncHeaderLink(selected);
        }).observe(sources, {subtree: true, attributes: true, attributeFilter: ["aria-selected"]});
    }

    root.addEventListener("unisearch:sectionchange", clearContextFeedback);
    root.addEventListener("click", async event => {
        const button = event.target.closest(".copy-chunk-id");
        if (!button) return;
        const code = button.parentElement.querySelector("code");
        if (!code) return;
        const request = ++copyRequest;
        let copied;
        try {
            await navigator.clipboard.writeText(code.textContent);
            copied = true;
        } catch {
            copied = false;
        }
        if (request !== copyRequest || !button.getClientRects().length) return;
        if (copied) {
            announce("Đã sao chép mã đoạn.");
            return;
        }
        const range = document.createRange();
        range.selectNodeContents(code);
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        announce("Đã chọn mã đoạn. Bạn có thể sao chép bằng phím tắt.");
    });

    root.addEventListener("keydown", event => {
        if (event.altKey || event.ctrlKey || event.metaKey) return;

        // Escape inside compact TOC drawer closes it and returns focus to toggle button
        if (event.key === "Escape") {
            const openToc = event.target.closest(".clause-toc:not([hidden])");
            if (openToc) {
                event.preventDefault();
                const scope = getClauseScope(openToc);
                const toggleBtn = scope?.querySelector(":scope > .reading-toolbar > .toc-toggle-btn");
                const quickbar = scope?.querySelector(":scope > .clause-quickbar");
                openToc.hidden = true;
                if (toggleBtn) {
                    toggleBtn.setAttribute("aria-expanded", "false");
                    toggleBtn.focus({preventScroll: true});
                }
                if (quickbar) {
                    const readingExtra = Boolean(scope.querySelector(":scope > .folio-body > .clause-panel:not([hidden])"));
                    quickbar.hidden = !readingExtra;
                }
                return;
            }
        }

        // Desktop Left Rail ArrowUp/ArrowDown/Home/End navigation
        const railCard = event.target.closest(".folio-rail .rail-card");
        if (railCard) {
            const rail = railCard.closest(".folio-rail");
            const items = [...rail.querySelectorAll(":scope > .rail-card")].filter(el => el.getClientRects().length);
            const idx = items.indexOf(railCard);
            let next = null;
            if (event.key === "ArrowDown") next = (idx + 1) % items.length;
            else if (event.key === "ArrowUp") next = (idx + items.length - 1) % items.length;
            else if (event.key === "Home") next = 0;
            else if (event.key === "End") next = items.length - 1;
            if (next !== null && items[next]) {
                event.preventDefault();
                const ws = rail.closest(".folio-workspace");
                if (ws) activateFolioRank(ws, items[next].dataset.rank, {openPanel: true, focusRail: true});
            }
            return;
        }

        // Clause TOC Grid & Quickbar Arrow navigation
        const clauseNavBtn = event.target.closest(".clause-item-btn, .quick-chip");
        if (clauseNavBtn) {
            const cls = clauseNavBtn.classList.contains("clause-item-btn") ? ".clause-item-btn" : ".quick-chip";
            const container = clauseNavBtn.closest(".clause-toc, .clause-quickbar");
            const items = [...container.querySelectorAll(cls)].filter(el => el.getClientRects().length);
            const idx = items.indexOf(clauseNavBtn);
            let next = null;
            if (event.key === "ArrowRight" || event.key === "ArrowDown") next = (idx + 1) % items.length;
            else if (event.key === "ArrowLeft" || event.key === "ArrowUp") next = (idx + items.length - 1) % items.length;
            else if (event.key === "Home") next = 0;
            else if (event.key === "End") next = items.length - 1;
            if (next !== null && items[next]) {
                event.preventDefault();
                items[next].focus({preventScroll: true});
            }
            return;
        }

        // Source Tabs & Method Tabs ArrowRight/ArrowLeft/Home/End navigation
        const tab = event.target.closest('[role="tab"]');
        if (!tab) return;
        const tabs = [...tab.closest('[role="tablist"]').querySelectorAll('[role="tab"]:not(:disabled)')]
            .filter(candidate => candidate.getClientRects().length);
        const index = tabs.indexOf(tab);
        let next;
        switch (event.key) {
            case "ArrowRight": next = (index + 1) % tabs.length; break;
            case "ArrowLeft": next = (index + tabs.length - 1) % tabs.length; break;
            case "Home": next = 0; break;
            case "End": next = tabs.length - 1; break;
            default: return;
        }
        event.preventDefault();
        tabs[next]?.focus();
        tabs[next]?.click();
    });
}
