() => {
    const panel = document.getElementById("library-tab");
    if (!panel) return;
    let documentId = null;
    let request = null;
    let importPending = false;

    function setFeedback(message, selector = "#library-feedback") {
        const feedback = panel.querySelector(selector);
        if (feedback && feedback.textContent !== message) feedback.textContent = message;
    }
    function clearImportFeedback() {
        setFeedback("", "#library-import-feedback");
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
        for (const button of panel.querySelectorAll("#library-index, #library-cancel")) {
            if (button.getClientRects().length) button.disabled = locked;
        }
    }
    function afterImport(failed) {
        if (!importPending) return;
        importPending = false;
        lockImport(false);
        if (failed) {
            const notice = panel.querySelector("#library-import-status .library-notice");
            if (notice) notice.hidden = true;
            setFeedback("Không nhận được kết quả lập chỉ mục. Kiểm tra kết nối rồi nhấn Lập chỉ mục để thử lại.",
                "#library-import-feedback");
            focus("#library-index");
            return;
        }
        const target = panel.querySelector("#library-upload")?.getClientRects().length
            ? "#library-upload input[type=file]" : "#library-question textarea";
        focus(target);
    }

    // Gradio 5.49.1 keeps a broken queue stream marked open until it sees close_stream.
    const queueFailure = 'data: {"msg":"unexpected_error","message":"Không nhận được kết quả lập chỉ mục."}\n\n' +
        'data: {"msg":"close_stream"}\n\n';
    const eventHeaders = {"Content-Type": "text/event-stream"};

    function observeQueueBody(body, signal) {
        const reader = body.pipeThrough(new TextDecoderStream()).getReader();
        const encoder = new TextEncoder();
        let buffered = "";
        return new Response(new ReadableStream({
            async pull(controller) {
                try {
                    for (;;) {
                        const {done, value} = await reader.read();
                        if (done) {
                            if (buffered) controller.enqueue(encoder.encode(buffered));
                            controller.close();
                            return;
                        }
                        buffered += value;
                        const boundary = buffered.lastIndexOf("\n\n");
                        if (boundary < 0) continue;
                        controller.enqueue(encoder.encode(buffered.slice(0, boundary + 2)));
                        buffered = buffered.slice(boundary + 2);
                        return;
                    }
                } catch (error) {
                    if (!importPending || signal?.aborted) throw error;
                    // A partial event must never be sent back to Gradio's JSON parser.
                    controller.enqueue(encoder.encode(queueFailure));
                    controller.close();
                }
            },
            cancel(reason) { return reader.cancel(reason); }
        }), {headers: eventHeaders});
    }

    const fetchRequest = window.fetch.bind(window);
    window.fetch = async (input, options) => {
        if (!importPending) return fetchRequest(input, options);
        const request = input instanceof Request ? input : null;
        const url = new URL(request?.url ?? input, location.href);
        const queueStream = url.origin === location.origin && url.pathname.endsWith("/gradio_api/queue/data");
        if (!queueStream) return fetchRequest(input, options);
        const signal = options?.signal ?? request?.signal;
        try {
            const response = await fetchRequest(input, options);
            if (!importPending || signal?.aborted) return response;
            if (response.ok && response.body) return observeQueueBody(response.body, signal);
        } catch (error) {
            if (!importPending || signal?.aborted) throw error;
        }
        return new Response(queueFailure, {headers: eventHeaders});
    };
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
        clearImportFeedback,
        closeUpload() {
            clearImportFeedback();
            focus("#library-add");
        },
        beginImport() {
            clearImportFeedback();
            importPending = true;
            lockImport(true);
        },
        afterImport,
        start(id) {
            invalidate();
            documentId = id;
            request = crypto.randomUUID();
            setFeedback("Đang tra cứu…");
            return request;
        }
    };
}
