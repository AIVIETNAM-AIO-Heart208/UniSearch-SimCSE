() => {
    const root = document.getElementById("regulations");
    const navigation = root?.querySelector(".app-navigation");
    const explorer = root?.querySelector("#cach-hoat-dong");
    if (!navigation || !explorer) return;

    const get = id => document.getElementById(id);
    const number = (value, digits = 3) => new Intl.NumberFormat("vi-VN", {
        minimumFractionDigits: digits, maximumFractionDigits: digits
    }).format(value);
    const node = (tag, text, cls) => {
        const element = document.createElement(tag);
        if (text != null) element.textContent = text;
        if (cls) element.className = cls;
        return element;
    };
    function read(id) {
        try {
            const data = JSON.parse(get(id)?.textContent ?? "[]");
            return Array.isArray(data) ? data : [];
        } catch {
            return [];
        }
    }
    const methodNames = {bm25: "BM25", dense: "SimCSE-VN", hybrid: "Hybrid"};
    const stepNames = ["Nguồn & chỉ mục", "Câu hỏi", "Tách từ", "Chấm điểm",
        "Xếp hạng", "Phạm vi & căn cứ", "Đọc nguồn"];
    const traceSelect = get("trace-select");
    const methodSelect = get("trace-method");
    const steps = get("replay-steps");
    const inspector = get("step-inspector");
    const player = get("trace-player");
    const seek = get("replay-seek");
    const map = get("studio-map");
    const studioData = get("studio-data");
    const seekStep = 10;
    const stageSize = 1000;
    const stageDuration = 2800;
    const replayEnd = stepNames.length * stageSize;
    const edges = new Map([...map.querySelectorAll("[data-edge]")].map(path => [path.dataset.edge, path]));
    const geometryByEdge = new WeakMap();
    const packets = [...map.querySelectorAll("[data-packet]")].map(element => ({
        element, key: element.dataset.packet, label: element.querySelector(".packet-label")
    }));
    const playButton = explorer.querySelector('[data-replay="play"]');
    const presentationButton = get("presentation-toggle");
    const fullscreenButton = get("presentation-fullscreen");
    const presentationStatus = get("presentation-status");
    const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
    const traces = read("academic-traces");
    const academicSource = "https://github.com/AIVIETNAM-AIO-Heart208/UniSearch-SimCSE/blob/main/";
    let step = 0;
    let cursor = 0;
    let activeSection = "";
    let playing = false;
    let frameId = 0;
    let previousFrame = null;
    let flow = [];
    let fusionBars = [];
    let animations = [];
    let lastSearchFocus = null;
    let presentation = false;
    let presentationOrigin = 0;

    const visits = new Map();
    const pages = new Map([...navigation.querySelectorAll("[data-section]")].map(link => [
        link.dataset.section, {link, panel: get(link.dataset.section)}
    ]).filter(([, view]) => view.panel));

    function selectPage(id, {focus = true} = {}) {
        if (!pages.has(id)) id = pages.keys().next().value;
        if (activeSection === id) return;
        if (activeSection) visits.set(activeSection, scrollY);
        pause();
        if (id !== explorer.id) setPresentation(false);
        activeSection = id;
        for (const [name, {link, panel}] of pages) {
            panel.hidden = name !== id;
            if (name === id) link.setAttribute("aria-current", "page");
            else link.removeAttribute("aria-current");
        }
        const academicContent = get("academic-content");
        if (academicContent) academicContent.hidden = id === "tra-cuu";
        const panel = pages.get(id).panel;
        if (focus) {
            const target = id === "tra-cuu"
                ? (lastSearchFocus?.getClientRects().length ? lastSearchFocus : panel)
                : panel.querySelector("h1");
            target?.focus({preventScroll: true});
            scrollTo(0, visits.get(id) || 0);
        }
        root.dispatchEvent(new CustomEvent("unisearch:sectionchange"));
    }

    const workspace = get("main-workspace");
    if (workspace && workspace.tagName !== "MAIN") {
        workspace.setAttribute("role", workspace.closest("main") ? "region" : "main");
        workspace.setAttribute("aria-label", "Nội dung UniSearch-SimCSE");
        workspace.tabIndex = -1;
    }
    const searchPanel = get("tra-cuu");
    if (searchPanel) searchPanel.tabIndex = -1;
    searchPanel?.addEventListener("focusin", event => { lastSearchFocus = event.target; });
    root.querySelector(".skip-link")?.addEventListener("click", event => {
        event.preventDefault();
        workspace?.focus();
    });
    navigation.addEventListener("click", event => {
        const link = event.target.closest("[data-section]");
        if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        const id = link.dataset.section;
        if (location.hash !== link.hash) history.pushState(null, "", link.hash);
        selectPage(id);
    });
    function fromLocation() { selectPage(location.hash.slice(1)); }
    addEventListener("popstate", fromLocation);
    addEventListener("hashchange", fromLocation);

    function setPresentation(value, {restoreFocus = false} = {}) {
        if (presentation === value) return;
        presentation = value;
        explorer.classList.toggle("is-presentation", value);
        presentationButton.setAttribute("aria-pressed", String(value));
        presentationButton.textContent = value ? "Thoát trình chiếu" : "Trình chiếu";
        fullscreenButton.hidden = !value;
        presentationStatus.textContent = "";
        if (value) {
            presentationOrigin = scrollY;
            if (!player.hidden) playButton.focus({preventScroll: true});
        } else {
            if (document.fullscreenElement === explorer) void closeFullscreen();
            if (restoreFocus && activeSection === explorer.id) {
                presentationButton.focus({preventScroll: true});
                scrollTo(0, presentationOrigin);
            }
        }
    }
    async function closeFullscreen() {
        try {
            await document.exitFullscreen();
        } catch {
            if (document.fullscreenElement === explorer) {
                presentationStatus.textContent = "Nhấn Esc để đóng toàn màn hình trong trình duyệt.";
            }
        }
    }
    presentationButton.addEventListener("click", () => setPresentation(!presentation, {restoreFocus: true}));
    fullscreenButton.addEventListener("click", async () => {
        if (document.fullscreenElement === explorer) return closeFullscreen();
        try {
            await explorer.requestFullscreen();
            if (!presentation || activeSection !== explorer.id) await closeFullscreen();
        } catch {
            if (presentation) presentationStatus.textContent = "Không mở được toàn màn hình. Đang dùng chế độ trình chiếu.";
        }
    });
    document.addEventListener("fullscreenchange", () => {
        const wasFullscreen = fullscreenButton.getAttribute("aria-pressed") === "true";
        const fullscreen = document.fullscreenElement === explorer;
        fullscreenButton.setAttribute("aria-pressed", String(fullscreen));
        fullscreenButton.textContent = fullscreen ? "Thoát toàn màn hình" : "Toàn màn hình";
        if (fullscreen) {
            if (!presentation || activeSection !== explorer.id) void closeFullscreen();
            else presentationStatus.textContent = "";
        } else if (wasFullscreen) {
            setPresentation(false, {restoreFocus: true});
        }
    });
    explorer.addEventListener("keydown", event => {
        if (event.key === "Escape" && presentation) {
            event.preventDefault();
            if (document.fullscreenElement === explorer) void closeFullscreen();
            else setPresentation(false, {restoreFocus: true});
        }
    });

    function validTrace(trace) {
        const norm = trace?.normalization;
        const query = trace?.query;
        const example = trace?.example_chunk;
        const provenance = trace?.provenance;
        const displayFields = ["original_id", "selected_id", "original_ref", "selected_ref",
            "original_excerpt", "displayed_excerpt", "warning", "rule", "citation", "url"];
        const words = list => Array.isArray(list) && list.every(value => typeof value === "string");
        const range = list => Array.isArray(list) && list.length === 2 && list.every(Number.isFinite) && list[0] <= list[1];
        return trace?.schema_version === 1 && typeof trace.query?.text === "string"
            && typeof query.scope === "string" && typeof query.normalized === "string"
            && words(query.terms) && words(query.matched_terms) && words(query.subwords)
            && ["id", "article", "excerpt"].every(field => typeof example?.[field] === "string")
            && Number.isInteger(example.start) && Number.isInteger(example.end)
            && ["commit", "renderer_sha256", "model_revision", "corpus_sha256", "timing_scope"]
                .every(field => typeof provenance?.[field] === "string")
            && Number.isFinite(provenance.capture_ms)
            && Number.isFinite(trace.config?.weight) && trace.config.weight >= 0 && trace.config.weight <= 1
            && Number.isFinite(trace.config?.threshold)
            && range(norm?.bm25) && range(norm?.dense) && Number.isInteger(norm.groups) && norm.groups > 0
            && Array.isArray(trace.candidates) && trace.candidates.length > 0
            && trace.candidates.every(row => typeof row?.article_id === "string" && typeof row.article === "string"
                && typeof row.in_scope === "boolean"
                && Number.isFinite(row.bm25_scaled) && Number.isFinite(row.dense_scaled))
            && Object.keys(methodNames).every(key => {
                const display = trace.methods?.[key];
                return displayFields.every(field => typeof display?.[field] === "string")
                    && typeof display.opened === "boolean" && typeof display.weak_match === "boolean"
                    && trace.candidates.every(row => Number.isInteger(row[key]?.rank) && row[key].rank > 0
                        && Number.isFinite(row[key].score) && typeof row[key].chunk === "string");
            });
    }
    const selectedTrace = () => traces[Number(traceSelect.value)];
    for (const [id, trace] of traces.entries()) {
        if (!validTrace(trace)) continue;
        const rule = trace.methods.hybrid.rule.split(" · ")[0];
        const option = node("option", trace.query.scope + " · " + rule);
        option.title = trace.query.text;
        option.value = id;
        traceSelect.add(option);
    }

    function action(label, text) {
        const region = node("div", null, "inspector-item");
        region.append(node("h4", label), node("p", text));
        return region;
    }
    function link(path, label) {
        const a = node("a", label);
        a.href = academicSource + path;
        a.target = "_blank";
        a.rel = "noopener";
        return a;
    }
    function table(headers, rows, captionText) {
        const element = node("table", null, "academic-table");
        element.append(node("caption", captionText, "sr-only"));
        const header = element.createTHead().insertRow();
        for (const name of headers) {
            const th = node("th", name);
            th.scope = "col";
            header.append(th);
        }
        const body = element.createTBody();
        for (const cells of rows) {
            const row = body.insertRow();
            cells.forEach((cell, index) => {
                const item = node(index === 0 ? "th" : "td");
                if (!index) item.scope = "row";
                if (cell instanceof Node) item.append(cell);
                else item.textContent = cell;
                row.append(item);
            });
        }
        const scroller = node("div", null, "academic-table-scroll");
        scroller.setAttribute("role", "region");
        scroller.setAttribute("aria-label", captionText);
        scroller.tabIndex = 0;
        scroller.append(element);
        return scroller;
    }

    function rankedTable(trace, by, detailed) {
        const records = [...trace.candidates].sort((a, b) => a[by].rank - b[by].rank);
        const rows = records.map(row => [
            row.article,
            String(row.bm25.rank), number(row.bm25.score),
            String(row.dense.rank), number(row.dense.score),
            String(row.hybrid.rank), number(row.hybrid.score),
            row.in_scope ? "Có" : "Ngoài khóa"
        ]);
        const built = table(["Điều", "Hạng BM25", "Điểm", "Hạng Dense", "Cosine", "Hạng Hybrid", "Điểm", "Trong phạm vi"],
            rows, "So sánh thứ hạng gốc trên toàn chỉ mục");
        built.querySelectorAll("tbody tr").forEach((tr, index) => {
            tr.dataset.article = records[index].article_id;
            tr.classList.toggle("is-top-rank", records[index][by].rank === 1);
        });
        if (!detailed) return built;
        const maxima = records.map(row => [
            row.article, row.bm25.chunk, row.dense.chunk, number(row.bm25_scaled, 5), number(row.dense_scaled, 5),
            row.hybrid.chunk
        ]);
        return table(["Điều", "Đoạn cực đại BM25", "Đoạn cực đại cosine", "BM25 đã chuẩn hóa",
            "Dense đã chuẩn hóa", "Đoạn Hybrid"], maxima, "Cực đại từng nhánh và đoạn Hybrid");
    }

    function tokenList(tokens, matched = []) {
        const list = node("ul", null, "query-tokens");
        const words = new Set(matched);
        for (const token of tokens) {
            const item = node("li", token, words.has(token) ? "has-match" : "");
            if (words.has(token)) item.setAttribute("aria-label", token + ", có trong đoạn mẫu");
            list.append(item);
        }
        return list;
    }

    function stepContent(trace, by) {
        const query = trace.query;
        const final = trace.methods[by];
        const example = trace.example_chunk;
        const method = methodNames[by];
        switch (step) {
        case 0: {
            const sample = node("div");
            sample.append(node("p", example.article + " · " + example.id, "academic-caption"),
                node("blockquote", example.excerpt));
            return {why: "Chỉ mục lưu đoạn và vị trí nguồn để tìm lại được văn bản.",
                input: "Corpus HCMUS gồm quy chế 2021 và 2026.",
                output: trace.normalization.groups + " Điều trong chỉ mục đã chuẩn bị.",
                sample, module: "src/simcse_lab/retrieval/ingest.py",
                details: "Đoạn mẫu trong corpus dùng offset ký tự [" + example.start + ", " + example.end + "). "
                    + "Căn cứ QĐ 3087 là bản ChatGPT chép từ scan đã hiệu đính."};
        }
        case 1:
            return {why: "Một câu hỏi được gắn với khóa trước khi chuyển tới bộ chấm điểm.",
                input: query.text, output: "Phạm vi " + query.scope + " · " + method,
                details: "Ứng dụng giữ khóa để lọc sau khi xếp hạng chỉ mục HCMUS. Tra cứu UIT chọn hệ; thư viện chọn một tài liệu.",
                module: "apps/app.py"};
        case 2: {
            const sample = node("div", null, "inspector-pair");
            const sparse = action("Từ khóa · BM25", "Từ có dấu nhấn xuất hiện trong đoạn mẫu.");
            sparse.classList.add("sparse-branch");
            sparse.append(tokenList(query.terms, query.matched_terms));
            const dense = action("Gần nghĩa · SimCSE-VN", "Subword PhoBERT và token đặc biệt.");
            dense.classList.add("dense-branch");
            dense.append(tokenList(query.subwords));
            sample.append(sparse, dense);
            return {why: "Hai nhánh tiếp nhận các dạng biểu diễn khác nhau của cùng câu hỏi.",
                input: query.text, output: query.normalized, sample,
                details: "Unicode được chuẩn hóa rồi tách từ bằng PyVi. BM25 dùng từ đã tách; PhoBERT tiếp tục tokenize subword. "
                    + "Encoder dùng pooler_output và chuẩn L2. Bản ghi này lưu token và điểm đã tính.",
                module: "src/simcse_lab/model/encoders.py"};
        }
        case 3:
            return {why: "BM25 chấm tín hiệu từ khóa. Dense dùng tích vô hướng của hai vector đã chuẩn L2, bằng cosine.",
                input: "Từ khóa, vector câu hỏi và chỉ mục đoạn.", output: "Mỗi Điều có điểm cực đại của từng nhánh.",
                sample: rankedTable(trace, by, false),
                detailedTable: rankedTable(trace, by, true),
                details: "Hai cực đại của một Điều có thể đến từ các đoạn khác nhau. Bảng chỉ hiện ứng viên được trích từ bản ghi.",
                module: "src/simcse_lab/retrieval/search.py"};
        case 4:
            return {why: by === "hybrid" ? "Hybrid đưa hai nhánh về cùng thang điểm trước khi kết hợp."
                : method + " xếp Điều theo điểm cực đại của nhánh đang dùng.",
                input: "Điểm cực đại trong mỗi Điều, trên toàn bộ " + trace.normalization.groups + " Điều.",
                output: by === "hybrid" ? "Điểm Hybrid cấp Điều và thứ hạng trước khi lọc theo khóa."
                    : "Thứ hạng " + method + " trước khi lọc theo khóa.",
                sample: rankedTable(trace, by, false),
                detailedTable: rankedTable(trace, by, true),
                details: "Chuẩn hóa theo (điểm − min) / (max − min). Khi hai biên trùng nhau, nhánh cho giá trị 0. "
                    + "Miền tính từ toàn chỉ mục · BM25 [" + trace.normalization.bm25.map(v => number(v, 4)).join(" — ")
                    + "] · Dense [" + trace.normalization.dense.map(v => number(v, 4)).join(" — ")
                    + "]. BM25 và SimCSE-VN có thứ hạng riêng. Hybrid chọn đoạn theo hai điểm của cùng đoạn.",
                module: "src/simcse_lab/retrieval/search.py"};
        case 5: {
            const sample = node("div", null, "inspector-pair");
            for (const [label, ref, excerpt] of [["Đoạn truy xuất ban đầu", final.original_ref, final.original_excerpt],
                ["Đoạn trong phần đọc", final.selected_ref, final.displayed_excerpt]]) {
                const box = action(label, ref);
                box.append(node("blockquote", excerpt));
                sample.append(box);
            }
            if (final.warning) sample.append(node("p", final.warning, "studio-warning"));
            return {why: "Sau xếp hạng, ứng dụng xét khóa, gộp chủ đề và chọn căn cứ đọc.",
                input: method + " · " + query.scope + " · danh sách Điều đã xếp.",
                output: final.rule, sample,
                details: "D-37 ưu tiên danh sách điều kiện tốt nghiệp khi câu hỏi phù hợp. Guarded A2 có thể đổi đoạn trong cùng Điều "
                    + "theo quy tắc đã kiểm. Mã truy xuất " + final.original_id + " · mã đoạn hiển thị " + final.selected_id + ".",
                module: "apps/evidence_selection.py"};
        }
        default: {
            const sample = node("div", null, "verified-replay-source");
            sample.append(node("h4", "Căn cứ đang đọc"), node("p", final.selected_ref),
                node("blockquote", final.displayed_excerpt), node("p", final.citation));
            if (final.url?.startsWith("https://")) {
                const a = node("a", "Mở PDF nguồn");
                a.href = final.url;
                a.target = "_blank";
                a.rel = "noopener";
                sample.append(a);
            }
            if (final.warning) sample.append(node("p", final.warning, final.weak_match ? "studio-warning" : "academic-caption"));
            return {why: "Tọa độ giúp đối chiếu phần đang đọc trực tiếp với văn bản.",
                input: final.selected_ref,
                output: final.opened ? "Đoạn đầu được mở trong lượt đã ghi." : "Đoạn đầu cần mở để đối chiếu.",
                sample, details: "Cosine đo độ gần nghĩa. Điểm Hybrid sắp thứ hạng. Cảnh báo dùng ngưỡng "
                    + number(trace.config.threshold, 6) + " với đoạn tương ứng và quy tắc hiện hành.",
                module: "apps/app.py"};
        }
        }
    }

    function edgeGeometry(path) {
        if (!geometryByEdge.has(path)) {
            // The d attribute is static. A detached copy keeps geometric reads off the visible SVG.
            let geometry = path.cloneNode(false);
            let length;
            try {
                length = geometry.getTotalLength();
                if (!(length > 0)) geometry = path;
            } catch {
                geometry = path;
            }
            if (geometry === path) length = path.getTotalLength();
            geometryByEdge.set(path, {geometry, length});
        }
        return geometryByEdge.get(path);
    }

    function configureFlow(trace, by, candidate) {
        const {query, methods, normalization} = trace;
        const final = methods[by];
        const toRank = (branch, label) => ({edge: branch + "-rank", label, packet: branch});
        const score = branch => number(candidate[branch].score);
        const source = final.selected_ref.split(" · ").at(-1);
        const tracks = [
            [{edge: "index-sparse", label: "BM25 index", packet: "sparse"},
                {edge: "index-dense", label: "Vector đoạn", packet: "dense"}],
            [{edge: "query-prep", label: query.scope, packet: "main"}],
            [{edge: "prep-sparse", label: query.terms.length + " từ", packet: "sparse"},
                {edge: "prep-dense", label: query.subwords.length + " token", packet: "dense"}],
            [toRank("sparse", "BM25 " + score("bm25")), toRank("dense", "Cos " + score("dense"))]
        ];
        // The two recorded signals are computed before ranking. Only the chosen method feeds the rank.
        if (by === "hybrid") {
            tracks.push([toRank("sparse", "BM25 " + number(candidate.bm25_scaled)),
                toRank("dense", "Dense " + number(candidate.dense_scaled)),
                {edge: "rank-rules", label: "Hybrid " + number(candidate.hybrid.score), packet: "main", start: .7}]);
        } else {
            const branch = by === "bm25" ? "sparse" : "dense";
            tracks.push([toRank(branch, "#" + candidate[by].rank + " · " + score(by))]);
        }
        tracks.push([{edge: "rank-rules", label: query.scope, packet: "main"}],
            [{edge: "rules-source", label: source, packet: "main"}]);
        const currentTracks = tracks[step];
        for (const [key, path] of edges) {
            const context = (by === "bm25" && key === "dense-rank") || (by === "dense" && key === "sparse-rank");
            const stage = tracks.findIndex(items => items.some(track => track.edge === key));
            path.dataset.context = String(context);
            path.classList.toggle("is-active", currentTracks.some(track => track.edge === key));
            path.classList.toggle("is-complete", stage < step);
        }
        for (const button of map.querySelectorAll("[data-node]")) {
            const stage = Number(button.dataset.stage);
            button.classList.toggle("is-complete", stage < step);
            if (stage === step) button.setAttribute("aria-current", "step");
            else button.removeAttribute("aria-current");
            if (button.dataset.branch) {
                const sparse = button.dataset.branch === "sparse";
                const context = sparse ? by === "dense" : by === "bm25";
                button.dataset.context = String(context);
                button.querySelector("small").textContent = sparse
                    ? (context ? "Đối chiếu điểm" : "Tín hiệu từ khóa")
                    : (context ? "Hỗ trợ cảnh báo" : "Độ gần cosine");
            }
        }
        const route = {
            hybrid: "BM25 + SimCSE-VN → chuẩn hóa → Hybrid",
            bm25: "BM25 xếp hạng. Cosine hỗ trợ hiển thị và cảnh báo.",
            dense: "Cosine xếp hạng. Điểm BM25 thuộc nhánh đối chiếu."
        }[by];
        get("studio-route").textContent = route;
        get("studio-scope").textContent = query.scope;
        get("studio-rank-mode").textContent = methodNames[by] + " · Điều";
        const indexed = map.querySelector('[data-node="index"] small');
        indexed.textContent = normalization.groups + " Điều có sẵn";
        const mergeAt = currentTracks.find(track => track.start)?.start ?? 1;
        flow = packets.map(packet => {
            const track = currentTracks.find(item => item.packet === packet.key);
            packet.label.querySelector("text").textContent = track?.label ?? "";
            if (!track) return {packet};
            const path = edges.get(track.edge);
            const {labelY, labelLeft, labelRight, labelOffset} = path.dataset;
            return {
                packet, ...edgeGeometry(path), start: track.start ?? 0, end: track.start ? 1 : mergeAt,
                labelY: Number(labelY), left: Number(labelLeft ?? 64), right: Number(labelRight ?? 1136),
                offset: Number(labelOffset ?? 0)
            };
        });
    }

    const ease = progress => progress * progress * (3 - 2 * progress);
    const stepLabel = () => "Bước " + (step + 1) + " · " + stepNames[step];
    function drawFrame() {
        const progress = Math.min(1, cursor / stageSize - step);
        const thumb = Math.floor(cursor / seekStep) * seekStep;
        if (seek.valueAsNumber !== thumb) seek.value = String(thumb);
        for (const track of flow) {
            const {packet, geometry, length, start, end} = track;
            const visible = Boolean(geometry) && !reducedMotion.matches && progress > start && progress < end;
            packet.element.toggleAttribute("hidden", !visible);
            if (!visible) continue;
            const point = geometry.getPointAtLength(length * ease((progress - start) / (end - start)));
            const labelX = Math.min(track.right, Math.max(track.left, point.x + track.offset));
            packet.element.setAttribute("transform", "translate(" + point.x + " " + point.y + ")");
            packet.label.setAttribute("transform", "translate(" + (labelX - point.x) + " " + (track.labelY - point.y) + ")");
        }
        for (const bar of fusionBars) {
            const reach = reducedMotion.matches ? 1 : Math.min(1, Math.max(0, (progress - bar.start) * 3.5));
            bar.element.style.transform = "scaleX(" + (bar.from + (bar.value - bar.from) * ease(reach)) + ")";
        }
    }

    function fusionExample(trace, candidate) {
        const view = node("div", null, "fusion-example");
        view.id = "fusion-example";
        const weight = trace.config.weight;
        const grid = node("div", null, "fusion-grid");
        view.append(node("h4", "Từ điểm Điều đến điểm Hybrid"),
            node("p", candidate.article + " · Miền min–max trên toàn bộ " + trace.normalization.groups + " Điều", "academic-caption"), grid);
        const values = [["bm25", "BM25", "sparse", weight], ["dense", "SimCSE-VN", "dense", 1 - weight]];
        for (const [key, label, branch, factor] of values) {
            const [min, max] = trace.normalization[key];
            const scaled = candidate[key + "_scaled"];
            const panel = node("div", null, "fusion-branch");
            panel.dataset.branch = branch;
            const track = node("div", null, "fusion-track");
            const bar = node("span");
            track.setAttribute("aria-hidden", "true");
            track.append(bar);
            const rawEnd = key === "bm25" ? max : 1;
            const rawStart = key === "bm25" ? Math.min(0, min) : -1;
            const rawPosition = rawEnd === rawStart ? 0 : (candidate[key].score - rawStart) / (rawEnd - rawStart);
            fusionBars.push({element: bar, from: rawPosition, value: scaled, start: .16});
            panel.append(node("strong", label),
                node("p", "Cực đại " + number(candidate[key].score, 4) + " · miền [" + number(min, 4) + "; " + number(max, 4) + "]"),
                node("p", "Chuẩn hóa " + number(scaled, 4)), track,
                node("p", number(factor, 1) + " × " + number(scaled, 4) + " ≈ " + number(factor * scaled, 4), "fusion-weight"));
            grid.append(panel);
        }
        const total = node("div", null, "fusion-total");
        const track = node("div", null, "fusion-track");
        const bar = node("span");
        track.setAttribute("aria-hidden", "true");
        track.append(bar);
        fusionBars.push({element: bar, from: 0, value: candidate.hybrid.score, start: .55});
        total.append(node("strong", "Điểm Hybrid"), node("p", number(candidate.hybrid.score, 4), "fusion-number"), track,
            node("p", "Hạng " + candidate.hybrid.rank + " trước lọc"));
        grid.append(total);
        const same = candidate.bm25.chunk === candidate.dense.chunk;
        view.append(node("p", same ? "Hai cực đại của Điều này đến từ cùng một đoạn."
            : "Hai cực đại của Điều này đến từ hai đoạn khác nhau. Mở chi tiết để xem mã đoạn.", "academic-caption"),
        node("p", "Thanh điểm chuyển từ trục gốc (BM25, cosine) sang thang 0–1. Các nhãn ghi giá trị ở hai đầu phép chuyển.", "academic-caption"));
        return view;
    }

    function stopAnimations() {
        for (const animation of animations) animation.cancel();
        animations = [];
    }
    function pause() {
        cancelAnimationFrame(frameId);
        frameId = 0;
        previousFrame = null;
        playing = false;
        playButton.textContent = "Phát";
        stopAnimations();
    }
    for (const [index, name] of stepNames.entries()) {
        const item = node("li");
        const button = node("button", name);
        button.type = "button";
        button.dataset.step = index;
        item.append(button);
        steps.append(item);
    }

    function render({announce = false, reorder = false} = {}) {
        const trace = selectedTrace();
        const error = get("trace-error");
        const usable = validTrace(trace);
        error.hidden = usable;
        error.textContent = usable ? "" : "Bản ghi chưa có hoặc phiên bản dữ liệu không phù hợp. Bạn vẫn có thể đọc các phần học thuật.";
        player.hidden = !usable;
        get("trace-inputs").hidden = !usable;
        if (!usable) {
            pause();
            return;
        }
        const by = methodSelect.value;
        get("trace-query").textContent = trace.query.text + " · " + trace.query.scope;
        const oldRows = reorder && !reducedMotion.matches && activeSection === explorer.id
            ? new Map([...studioData.querySelectorAll("[data-article]")].map(row => [row.dataset.article, row.offsetTop]))
            : null;
        stopAnimations();
        fusionBars = [];
        const ordered = [...trace.candidates].sort((a, b) => a[by].rank - b[by].rank);
        const explanatoryExample = by === "hybrid" && (step === 3 || step === 4)
            ? ordered.find(row => row.in_scope && row.bm25.chunk !== row.dense.chunk) : null;
        const candidate = explanatoryExample || ordered[0];
        configureFlow(trace, by, candidate);
        const technicalOpen = inspector.querySelector(".technical-step")?.open || false;
        const content = stepContent(trace, by);
        const title = node("h3", stepNames[step]);
        const io = node("div", null, "inspector-pair");
        io.append(action("Đầu vào", content.input), action("Đầu ra", content.output));
        const detail = node("details", null, "academic-disclosure technical-step");
        detail.open = technicalOpen;
        detail.append(node("summary", "Chi tiết kỹ thuật"), node("p", content.details),
            link(content.module, "Mở mã liên quan"));
        inspector.replaceChildren(title, node("p", content.why, "inspector-why"), io);
        inspector.append(detail);
        studioData.replaceChildren();
        if (step === 4 && by === "hybrid") studioData.append(fusionExample(trace, candidate));
        if (step === 3) studioData.append(node("p", "Điểm trên sơ đồ thuộc " + candidate.article + ".", "academic-caption"));
        if (content.sample) studioData.append(content.sample);
        if (content.detailedTable) {
            const maxima = node("details", null, "academic-disclosure");
            maxima.append(node("summary", "Đoạn tạo điểm cực đại và đoạn Hybrid"), content.detailedTable);
            studioData.append(maxima);
        }

        for (const [index, button] of [...steps.querySelectorAll("button")].entries()) {
            button.tabIndex = index === step ? 0 : -1;
            if (index === step) button.setAttribute("aria-current", "step");
            else button.removeAttribute("aria-current");
            button.closest("li").classList.toggle("is-complete", index < step);
        }
        get("replay-progress").textContent = (step + 1) + " / " + stepNames.length + " bước";
        seek.setAttribute("aria-valuetext", stepLabel());
        playButton.textContent = playing ? "Tạm dừng" : "Phát";
        explorer.querySelector('[data-replay="prev"]').disabled = step === 0;
        explorer.querySelector('[data-replay="next"]').disabled = step === stepNames.length - 1;
        if (announce) get("replay-announcement").textContent = stepLabel();

        if (oldRows?.size) {
            for (const row of studioData.querySelectorAll("[data-article]")) {
                const top = oldRows.get(row.dataset.article);
                if (top === undefined) continue;
                const shift = top - row.offsetTop;
                if (shift) animations.push(row.animate(
                    [{transform: "translateY(" + shift + "px)"}, {transform: "translateY(0)"}],
                    {duration: 320, easing: "cubic-bezier(.2,.7,.3,1)"}));
            }
        }
        drawFrame();
    }

    function metadata() {
        const trace = selectedTrace();
        if (!validTrace(trace)) return;
        const p = trace.provenance;
        const list = node("dl", null, "trace-metadata");
        for (const [key, val] of [
            ["Commit nền", p.commit], ["SHA-256 mã render lúc ghi", p.renderer_sha256],
            ["Revision checkpoint", p.model_revision], ["SHA-256 corpus", p.corpus_sha256],
            ["Cấu hình", "λ " + trace.config.weight + " · ngưỡng " + trace.config.threshold],
            ["Thời gian đo", number(p.capture_ms, 1) + " ms · " + p.timing_scope],
            ["Phạm vi", "Corpus HCMUS. Bảng ứng viên rút gọn, miền chuẩn hóa tính trên toàn chỉ mục. "
                + "Thời lượng phát là thời gian trình bày. Bản ghi lưu điểm và đoạn nguồn, không có toàn bộ vector hoặc thời gian từng bước."]
        ]) list.append(node("dt", key), node("dd", val));
        get("trace-metadata").replaceChildren(list);
    }
    function showAt(value, {announce = false, refresh = false} = {}) {
        cursor = Math.min(replayEnd, Math.max(0, value));
        const next = Math.min(stepNames.length - 1, Math.floor(cursor / stageSize));
        if (step === next && !refresh) return drawFrame();
        step = next;
        render({announce});
    }
    function tick(now) {
        if (!playing || activeSection !== explorer.id || document.hidden) return pause();
        const delta = previousFrame === null ? 0 : now - previousFrame;
        previousFrame = now;
        const speed = Number(get("replay-speed").value);
        showAt(cursor + delta * speed * stageSize / stageDuration, {announce: true});
        if (cursor >= replayEnd) return pause();
        frameId = requestAnimationFrame(tick);
    }
    function play(fromStart = false) {
        if (fromStart || cursor === replayEnd) {
            pause();
            showAt(0, {announce: true});
        }
        playing = true;
        playButton.textContent = "Tạm dừng";
        seek.setAttribute("aria-valuetext", stepLabel());
        frameId = requestAnimationFrame(tick);
    }
    function go(next, focus = false) {
        pause();
        showAt(Math.min(Math.max(0, next), stepNames.length - 1) * stageSize, {announce: true, refresh: true});
        if (focus) steps.querySelector('[aria-current="step"]').focus();
    }
    seek.max = String(replayEnd);
    seek.step = String(seekStep);
    seek.addEventListener("input", () => {
        pause();
        showAt(Number(seek.value), {announce: true});
        const percent = Math.round((cursor / stageSize - step) * 100);
        seek.setAttribute("aria-valuetext", stepLabel() + " · " + percent + "%");
    });
    // Step changes replace these nodes. Pause while keyboard focus is in them.
    inspector.addEventListener("focusin", pause);
    studioData.addEventListener("focusin", pause);
    map.addEventListener("click", event => {
        const button = event.target.closest("[data-node]");
        if (button) go(Number(button.dataset.stage));
    });
    map.addEventListener("focusin", event => {
        const button = event.target.closest("[data-node]");
        if (!button) return;
        const scroller = map.parentElement;
        const frame = scroller.getBoundingClientRect();
        const target = button.getBoundingClientRect();
        const ring = 4;
        if (target.left < frame.left + ring) scroller.scrollLeft += target.left - frame.left - ring;
        else if (target.right > frame.right - ring) scroller.scrollLeft += target.right - frame.right + ring;
    });
    steps.addEventListener("click", event => {
        const button = event.target.closest("button[data-step]");
        if (button) go(Number(button.dataset.step));
    });
    steps.addEventListener("keydown", event => {
        if (!event.target.matches("button[data-step]")) return;
        const values = {ArrowLeft: step - 1, ArrowRight: step + 1, Home: 0, End: stepNames.length - 1};
        if (!(event.key in values)) return;
        event.preventDefault();
        go(values[event.key], true);
    });
    explorer.querySelector(".replay-controls").addEventListener("click", event => {
        const control = event.target.closest("button[data-replay]")?.dataset.replay;
        if (control === "prev") go(step - 1);
        if (control === "next") go(step + 1);
        if (control === "reset") go(0);
        if (control === "replay") play(true);
        if (control === "play") playing ? pause() : play();
    });
    traceSelect.addEventListener("change", () => {
        go(0);
        metadata();
        embedding();
    });
    methodSelect.addEventListener("change", () => {
        pause();
        // Keep the position so changing methods compares the same stage and candidate table.
        render({announce: true, reorder: true});
    });
    reducedMotion.addEventListener("change", () => {
        stopAnimations();
        drawFrame();
    });
    document.addEventListener("visibilitychange", () => { if (document.hidden) pause(); });
    addEventListener("pagehide", pause);

    function cosine() {
        const degrees = Number(get("cosine-angle").value);
        const x = Math.cos(degrees * Math.PI / 180);
        const y = Math.sin(degrees * Math.PI / 180);
        const endpointX = 90 + 62 * x, endpointY = 90 - 62 * y;
        get("cosine-vector").setAttribute("x2", endpointX);
        get("cosine-vector").setAttribute("y2", endpointY);
        const projection = get("cosine-projection");
        projection.setAttribute("x1", endpointX);
        projection.setAttribute("x2", endpointX);
        projection.setAttribute("y2", endpointY);
        get("cosine-vector-label").setAttribute("x", endpointX + 4);
        get("cosine-vector-label").setAttribute("y", degrees < 12 ? 106 : endpointY - 5);
        get("cosine-arc").setAttribute("d", degrees ? "M119 90A29 29 0 0 0 " + (90 + 29 * x) + " " + (90 - 29 * y) : "");
        get("cosine-degrees").value = degrees + "°";
        const dot = Math.abs(x) < 1e-12 ? 0 : x;
        get("cosine-value").value = number(dot);
        get("cosine-components").textContent = "cos(A, B) = A·B / (‖A‖ × ‖B‖). Tích vô hướng A·B = "
            + number(dot) + ". Hai chuẩn đều bằng 1.";
        get("cosine-interpretation").textContent = degrees === 90 ? "Vuông góc · cosine bằng 0."
            : degrees < 90 ? "Góc nhỏ hơn 90° · cosine dương." : "Góc lớn hơn 90° · cosine âm.";
    }

    const similarityMatrix = [[.8, .4, .2], [.15, .9, .3]];
    const matrixRows = similarityMatrix.map((values, i) => {
        const row = node("tr");
        const label = node("th", "Neo " + "AB"[i]);
        label.scope = "row";
        row.append(label, ...values.map((value, col) => {
            const cell = node("td", number(value, 2) + (i === col ? " (+)" : ""), "matrix-value");
            cell.style.setProperty("--similarity", (value * 100) + "%");
            cell.classList.toggle("matrix-positive", i === col);
            return cell;
        }));
        return row;
    });
    get("infonce-matrix").replaceChildren(...matrixRows);
    const probabilityRows = similarityMatrix[0].map(() => {
        const row = node("tr");
        const label = node("th");
        label.scope = "row";
        const cosine = node("td"), logit = node("td"), cell = node("td");
        const bar = node("span", null, "probability-cell");
        cell.append(bar);
        row.append(label, cosine, logit, cell);
        return {row, label, cosine, logit, bar};
    });
    get("infonce-values").replaceChildren(...probabilityRows.map(({row}) => row));

    function infoNCE() {
        const t = Number(get("temperature").value);
        const anchor = Number(get("infonce-anchor").value);
        const similarities = similarityMatrix[anchor];
        const logits = similarities.map(s => s / t);
        const max = Math.max(...logits);
        const weights = logits.map(x => Math.exp(x - max));
        const sum = weights.reduce((a, b) => a + b, 0);
        probabilityRows.forEach(({row, label, cosine, logit, bar}, i) => {
            const probability = weights[i] / sum;
            label.textContent = "ABC"[i] + " · " + (i === anchor ? "Dương" : "Âm");
            cosine.textContent = number(similarities[i]);
            logit.textContent = number(logits[i]);
            bar.textContent = number(probability);
            bar.style.setProperty("--probability", String(probability));
            row.classList.toggle("is-top-rank", i === anchor);
        });
        matrixRows.forEach((row, i) => row.classList.toggle("is-top-rank", i === anchor));
        get("temperature-value").value = number(t, 2);
        const loss = Math.log(sum) + max - logits[anchor];
        get("infonce-loss").value = number(loss, 4);
        get("infonce-loss").dataset.loss = String(loss);
    }

    const examples = [
        ["A", "nộp hồ_sơ tốt_nghiệp hồ_sơ"],
        ["B", "hồ_sơ nhập_học gồm đơn đăng_ký giấy chứng_nhận và ảnh"],
        ["C", "tốt_nghiệp được công_nhận tại hội_đồng tốt_nghiệp"]
    ].map(([id, text]) => ({id, terms: text.split(" ")}));

    function bm25() {
        const query = get("bm25-query").value.split(" ");
        const b = Number(get("bm25-length").value);
        const k = 1.5;
        const avg = examples.reduce((total, doc) => total + doc.terms.length, 0) / examples.length;
        const idf = query.map(term => {
            const df = examples.filter(doc => doc.terms.includes(term)).length;
            return Math.log1p((examples.length - df + .5) / (df + .5));
        });
        const records = examples.map(doc => {
            const factor = k * (1 - b + b * doc.terms.length / avg);
            const counts = query.map(term => doc.terms.filter(word => word === term).length);
            const parts = counts.map((tf, i) => idf[i] * tf * (k + 1) / (tf + factor));
            return {...doc, score: parts.reduce((total, value) => total + value, 0), counts, parts};
        }).sort((a, b) => b.score - a.score);
        const weights = query.map((term, i) => term + " " + number(idf[i])).join(" · ");
        const scale = records[0].score || 1;
        const rows = records.map(doc => {
            const text = node("span", null, "keyword-example");
            for (const term of doc.terms) text.append(query.includes(term) ? node("mark", term) : term, " ");
            const score = node("span", number(doc.score));
            score.dataset.bm25Score = String(doc.score);
            const track = node("span", null, "bm25-track");
            track.setAttribute("aria-hidden", "true");
            doc.parts.forEach((value, i) => {
                const part = node("span", null, i ? "bm25-other-term" : "");
                part.style.width = (value / scale * 100) + "%";
                track.append(part);
            });
            const breakdown = doc.parts.map((value, i) => query[i] + " " + number(value)).join(" · ");
            score.append(track, node("span", "Đóng góp theo từ: " + breakdown, "sr-only"));
            const rank = 1 + records.filter(other => other.score > doc.score).length;
            return [rank + " · " + doc.id, text, String(doc.terms.length), doc.counts.join(" / "), score];
        });
        const result = table(["Hạng · Đoạn", "Từ trong đoạn", "Độ dài", "TF", "Điểm"], rows, "Điểm BM25 minh họa");
        [...result.querySelectorAll("tbody tr")].forEach((row, i) => { row.dataset.bm25Doc = records[i].id; });
        get("bm25-b-value").value = number(b, 2);
        get("bm25-demo").replaceChildren(node("p", "IDF " + weights + " · Độ dài TB " + number(avg, 2), "academic-caption"),
            result, node("p", "Mỗi màu ứng với một từ theo thứ tự từ khóa. Thanh dài nhất ứng với điểm cao nhất trong ví dụ.", "academic-caption"));
    }

    function embedding() {
        const trace = selectedTrace();
        const view = get("embedding-readout");
        const stage = Number(get("embedding-stages").querySelector('[aria-pressed="true"]').dataset.embedding);
        const phases = [
            ["Chuẩn hóa Unicode và tách từ bằng PyVi", "Câu hỏi chuẩn hóa được chuyển đến tokenizer."],
            ["Tokenizer PhoBERT", "Token và subword từ lượt tra cứu đã ghi, gồm cả token đặc biệt."],
            ["Dãy biểu diễn theo vị trí", "PhoBERT tạo biểu diễn phụ thuộc ngữ cảnh cho từng vị trí token. Bản ghi không lưu hidden states hay attention."],
            ["Một biểu diễn cho cả câu", "Ứng dụng lấy pooler_output của checkpoint. Đại lượng này khác dãy biểu diễn từng token."],
            ["Vector câu sau chuẩn L2", "Vector truy vấn và vector đoạn được đưa về chuẩn 1 trước khi tính tích vô hướng. Bản ghi lưu cosine, không lưu tọa độ các vector."]
        ];
        const [title, text] = phases[stage];
        view.replaceChildren(node("h4", title), node("p", text));
        if (stage > 1) return;
        if (!validTrace(trace)) return view.append(node("p", "Chưa có token hoặc câu hỏi đã ghi cho bản này."));
        view.append(stage === 0 ? node("blockquote", trace.query.normalized) : tokenList(trace.query.subwords));
    }

    function contrastivePairs() {
        const supervised = get("contrastive-kind").value === "supervised";
        const pairs = supervised
            ? [["N · Câu neo", "Sinh viên nộp hồ sơ trực tuyến."],
                ["+ · Câu suy diễn", "Hồ sơ được nộp qua mạng."],
                ["− · Câu mâu thuẫn", "Sinh viên chỉ có thể nộp hồ sơ trực tiếp."]]
            : [["N · Câu neo", "Sinh viên nộp hồ sơ trực tuyến. · dropout lượt 1"],
                ["+ · Cùng câu", "Sinh viên nộp hồ sơ trực tuyến. · dropout lượt 2"],
                ["− · Câu khác trong batch", "Thư viện đóng cửa lúc 17 giờ."]];
        const list = node("dl", null, "contrastive-legend");
        for (const [label, text] of pairs) list.append(node("dt", label), node("dd", text));
        get("contrastive-pairs").replaceChildren(list);
    }
    function contrastivePosition() {
        const progress = Number(get("contrastive-stage").value) / 100;
        for (const [kind, x, y] of [["positive", 142 - 69 * progress, 39 + 16 * progress],
            ["negative", 103 + 74 * progress, 89 + 12 * progress]]) {
            get("contrastive-" + kind).setAttribute("transform", "translate(" + x + " " + y + ")");
            const guide = get("contrastive-guide-" + kind);
            guide.setAttribute("x2", x);
            guide.setAttribute("y2", y);
        }
    }

    const passages = [
        ["Điều 1 · Khoản 1", "Sinh viên đọc thông báo nộp hồ sơ theo từng đợt.", 1],
        ["Điều 1 · Khoản 2", "Đơn vị tiếp nhận kiểm tra giấy tờ và xác nhận kết quả.", 2]
    ].map(([title, text, line]) => ({title, words: text.split(" "), line}));

    function chunking() {
        const size = Number(get("chunk-size").value);
        const overlap = get("chunk-overlap").checked ? 2 : 0;
        const chunks = [];
        const list = get("chunk-windows");
        list.replaceChildren();
        for (const passage of passages) {
            for (let start = 0; start < passage.words.length; start += size - overlap) {
                const end = Math.min(start + size, passage.words.length);
                const button = node("button", passage.words.slice(start, end).join(" "), "academic-button");
                button.type = "button";
                button.dataset.chunk = chunks.length;
                const item = node("li");
                item.append(button);
                list.append(item);
                chunks.push({passage, start, end, button});
                if (end === passage.words.length) break;
            }
        }
        function showChunk(selected) {
            const blocks = passages.map(passage => {
                const block = node("section");
                const content = node("p");
                passage.words.forEach((word, i) => {
                    const active = passage === selected.passage && i >= selected.start && i < selected.end;
                    const shared = active && selected.start > 0 && i < selected.start + overlap;
                    content.append(active ? node("mark", word, shared ? "chunk-shared" : "") : word, " ");
                });
                block.append(node("h4", passage.title), content);
                return block;
            });
            get("chunk-source").replaceChildren(...blocks);
            for (const chunk of chunks) chunk.button.setAttribute("aria-pressed", String(chunk === selected));
            const location = get("chunk-format").value === "pdf" ? "trang 1" : "dòng " + selected.passage.line;
            const shared = selected.start > 0 && overlap ? " · " + overlap + " từ đầu trùng đoạn trước" : "";
            get("chunk-selection").textContent = selected.passage.title + " · " + location + " · từ "
                + (selected.start + 1) + " đến " + selected.end + shared + " · vị trí minh họa";
        }
        list.onclick = event => {
            const button = event.target.closest("[data-chunk]");
            if (button) showChunk(chunks[Number(button.dataset.chunk)]);
        };
        showChunk(chunks[0]);
    }
    get("cosine-angle").addEventListener("input", cosine);
    get("temperature").addEventListener("input", infoNCE);
    get("infonce-anchor").addEventListener("change", infoNCE);
    get("bm25-length").addEventListener("input", bm25);
    get("bm25-query").addEventListener("change", bm25);
    get("embedding-stages").addEventListener("click", event => {
        const choice = event.target.closest("[data-embedding]");
        if (!choice) return;
        for (const button of get("embedding-stages").querySelectorAll("button")) button.setAttribute("aria-pressed", String(button === choice));
        embedding();
    });
    get("contrastive-kind").addEventListener("change", contrastivePairs);
    get("contrastive-stage").addEventListener("input", contrastivePosition);
    get("chunk-format").addEventListener("change", chunking);
    get("chunk-size").addEventListener("change", chunking);
    get("chunk-overlap").addEventListener("change", chunking);

    const research = read("research-panels").filter(panel => panel && typeof panel.name === "string"
        && typeof panel.question === "string" && typeof panel.metric === "string"
        && typeof panel.units === "string" && typeof panel.interpretation === "string"
        && Array.isArray(panel.source) && panel.source.every(path => typeof path === "string")
        && (panel.limit === null || (Number.isFinite(panel.limit) && panel.limit > 0))
        && Array.isArray(panel.rows) && panel.rows.length && panel.rows.every(row => Array.isArray(row)
            && row.length >= 2 && row.length <= 3 && typeof row[0] === "string" && Number.isFinite(row[1])
            && (!panel.limit || (row[1] >= 0 && row[1] <= panel.limit))
            && (row.length === 2 || (Number.isFinite(row[2]) && row[2] >= 0 && row[2] <= 1))));
    const researchSelect = get("research-select");
    for (const [index, panel] of research.entries()) {
        const option = node("option", panel.name);
        option.value = index;
        researchSelect.add(option);
    }
    function researchBar(position, label, color, dot = false) {
        const track = node("span", null, "research-track");
        track.setAttribute("aria-hidden", "true");
        const bar = node("span", null, "research-bar");
        if (color) bar.dataset.branch = color;
        if (dot) {
            bar.classList.add("is-dot");
            bar.style.left = (position * 100) + "%";
        } else bar.style.width = (position * 100) + "%";
        track.append(bar);
        const chart = node("span", null, "research-cell");
        chart.append(track, node("span", label, "research-number"));
        return chart;
    }

    function showResearch() {
        const view = get("research-view");
        const reading = get("research-reading");
        const panel = research[Number(researchSelect.value)];
        if (!panel) {
            researchSelect.disabled = true;
            view.replaceChildren(node("p", "Dữ liệu thực nghiệm không sẵn sàng trong bản này.", "academic-error"));
            reading.replaceChildren();
            reading.hidden = true;
            return;
        }
        const hasMRR = panel.rows[0].length === 3;
        const logErrors = panel.id === "r4" && panel.rows.every(row => row[1] > 0);
        const exponents = logErrors ? panel.rows.map(row => Math.log10(row[1])) : [];
        const logMin = logErrors ? Math.floor(Math.min(...exponents)) : 0;
        const logSpan = logErrors ? Math.max(1, Math.ceil(Math.max(...exponents)) - logMin) : 1;
        const source = node("ul", null, "academic-caption research-source");
        for (const file of panel.source) {
            const item = node("li");
            item.append(link(file, file.split("/").slice(-2).join("/")));
            source.append(item);
        }
        const chartCap = logErrors ? "Trục log₁₀ từ 10^" + logMin + " đến 10^" + (logMin + logSpan)
            : panel.limit ? "Thang cột " + panel.metric + " [0–" + panel.limit + "]"
                + (hasMRR ? " · MRR@10 [0–1]" : "") : "Giá trị ghi theo đơn vị của phép kiểm";
        const rows = panel.rows.map(([name, value, mrr]) => {
            const color = name === "BM25" ? "sparse" : name === "SimCSE-VN" ? "dense" : null;
            const exact = panel.id === "r4" ? value.toExponential(4) : number(value, panel.decimals ?? 2);
            const metric = logErrors ? researchBar((Math.log10(value) - logMin) / logSpan, exact, color, true)
                : panel.limit ? researchBar(value / panel.limit, exact, color) : node("span", exact, "research-number");
            return hasMRR ? [name, metric, researchBar(mrr, number(mrr, 4), color)] : [name, metric];
        });
        const headers = ["Phương pháp / nhóm", panel.metric];
        if (hasMRR) headers.push("MRR@10");
        view.replaceChildren(node("h2", panel.question), node("p", panel.units, "academic-caption"),
            table(headers, rows, panel.name), node("p", chartCap, "academic-caption"));
        const sorted = [...panel.rows].sort((a, b) => b[1] - a[1]);
        const [leader, second] = sorted;
        const lead = (hasMRR || panel.id === "sts") && second && leader[1] > second[1] ? node("p", leader[0] + " cao nhất theo "
            + panel.metric + " trong bảng này, chênh " + number(leader[1] - second[1], 2) + (hasMRR ? " điểm phần trăm." : " điểm Spearman × 100.")) : null;
        reading.replaceChildren(node("h2", "Đọc kết quả"));
        if (lead) reading.append(lead);
        reading.append(node("p", panel.interpretation), node("h3", "Nguồn số liệu"), source);
    }
    researchSelect.addEventListener("change", showResearch);
    cosine();
    infoNCE();
    bm25();
    embedding();
    contrastivePairs();
    contrastivePosition();
    chunking();
    showResearch();
    render();
    metadata();
    selectPage(location.hash.slice(1), {focus: Boolean(location.hash)});
}
