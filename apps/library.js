() => {
    const panel = document.getElementById("library-tab");
    if (!panel) return;
    let documentId = null;
    let request = null;

    function setFeedback(message) {
        const feedback = panel.querySelector("#library-feedback");
        if (feedback && feedback.textContent !== message) feedback.textContent = message;
    }
    function invalidate() {
        request = null;
        setFeedback("");
        panel.querySelectorAll(".library-response").forEach(response => { response.hidden = true; });
    }
    new MutationObserver(() => {
        const results = panel.querySelector("#library-results");
        if (!results) return;
        const response = results.querySelector(".library-response");
        const matches = response && request && response.dataset.request === request
            && response.dataset.document === documentId;
        if (response) response.hidden = !matches;
        if (matches) {
            setFeedback("");
        } else if (results.querySelector(".error") && request) {
            setFeedback("Chưa nhận được kết quả. Hãy thử tra cứu lại.");
        }
    }).observe(panel, {childList: true, subtree: true});
    panel.addEventListener("input", event => {
        if (event.target.closest("#library-question")) invalidate();
    });
    function focus(selector) {
        requestAnimationFrame(() => panel.querySelector(selector)?.focus());
    }

    function lockImport(locked) {
        for (const selector of ["#library-upload", "#library-add"]) {
            const control = panel.querySelector(selector);
            if (control) control.inert = locked;
        }
    }
    window.uniSearchLibrary = {
        select(id) {
            if (id === documentId) return;
            documentId = id;
            invalidate();
        },
        focus,
        clearNotice() {
            const notice = panel.querySelector("#library-import-status .library-notice");
            if (notice) notice.hidden = true;
        },
        beginImport() {
            lockImport(true);
        },
        afterImport() {
            lockImport(false);
            const target = panel.querySelector("#library-upload")?.getClientRects().length
                ? "#library-upload input[type=file]" : "#library-question textarea";
            focus(target);
        },
        start(id) {
            invalidate();
            documentId = id;
            request = crypto.randomUUID();
            setFeedback("Đang tra cứu…");
            return request;
        }
    };
}
