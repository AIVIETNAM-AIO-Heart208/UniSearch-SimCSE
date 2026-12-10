() => {
    const panel = document.getElementById("library-tab");
    if (!panel) return;
    let documentId = null;
    let importPending = false;
    let reindexPending = false;
    let search = null;
    let requestId = null;

    function setFeedback(message, selector = "#library-feedback") {
        const feedback = panel.querySelector(selector);
        if (feedback && feedback.textContent !== message) feedback.textContent = message;
    }
    function clearImportFeedback() {
        setFeedback("", "#library-import-feedback");
    }

    /* Safely localize Gradio's English File dropzone copy to Vietnamese without breaking Svelte bindings. */
    function localizeUploadDropzone() {
        const upload = panel.querySelector("#library-upload");
        if (!upload) return;
        upload.querySelectorAll(".or").forEach(span => {
            if (span.textContent.trim() === "- or -") span.textContent = "— hoặc —";
        });
        upload.querySelectorAll(".wrap, .upload-button").forEach(el => {
            const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
            let node;
            while ((node = walker.nextNode())) {
                const raw = node.nodeValue || "";
                const trimmed = raw.trim();
                if (!trimmed) continue;
                if (trimmed === "Drop File Here") {
                    node.nodeValue = "Kéo thả tệp PDF có lớp chữ hoặc TXT UTF-8 vào đây";
                } else if (trimmed === "- or -") {
                    node.nodeValue = "— hoặc —";
                } else if (trimmed === "Click to Upload") {
                    node.nodeValue = "Nhấn để chọn tệp từ máy";
                }
            }
        });
    }

    function bindLibrarySearch() {
        localizeUploadDropzone();
        const output = panel.querySelector("#library-response");
        if (!output || output === boundOutput) return;
        boundOutput = output;
        search = window.uniSearchBind({
            field: "#library-question textarea", button: "#library-submit", endpoint: "search_document",
            scope: () => reindexPending ? null : documentId,
            feedback: "#library-feedback", stateKey: "libraryState",
            invalidScope: () => reindexPending ? "Đợi lập chỉ mục xong để tra cứu."
                : "Chọn tài liệu trước khi tra cứu.",
            clear() { output.replaceChildren(); },
            payload(query, id) {
                requestId = crypto.randomUUID();
                return [query, id, requestId];
            },
            publish([html]) {
                const template = document.createElement("template");
                template.innerHTML = html;
                const response = template.content.firstElementChild;
                if (!response || response.dataset.request !== requestId || response.dataset.document !== documentId) {
                    throw new Error("Unexpected document search response");
                }
                response.hidden = false;
                output.replaceChildren(response);
                return response.querySelector(".topic") ? "Đã tìm thấy các đoạn liên quan." : "";
            }
        });
    }
    let boundOutput = null;
    new MutationObserver(bindLibrarySearch).observe(panel, {childList: true, subtree: true});
    bindLibrarySearch();

    function focus(selector) {
        requestAnimationFrame(() => panel.querySelector(selector)?.focus());
    }
    function focusUpload(attempt = 0) {
        requestAnimationFrame(() => {
            localizeUploadDropzone();
            const upload = panel.querySelector("#library-upload");
            const target = upload && [...upload.querySelectorAll(
                'button[aria-label*="upload" i], .upload-button, [role="button"], input[type="file"], #library-cancel'
            )].find(el => !el.disabled && el.getClientRects().length);
            if (target) {
                target.focus();
                return;
            }
            if (attempt < 10) {
                focusUpload(attempt + 1);
            } else {
                upload?.querySelector('input[type="file"]')?.focus();
            }
        });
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
        if (panel.querySelector("#library-upload")?.getClientRects().length) {
            focusUpload();
            return;
        }
        focus("#library-question textarea");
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
                    if ((!importPending && !reindexPending) || signal?.aborted) throw error;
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
        if (!importPending && !reindexPending) return fetchRequest(input, options);
        const request = input instanceof Request ? input : null;
        const url = new URL(request?.url ?? input, location.href);
        const queueStream = url.origin === location.origin && url.pathname.endsWith("/gradio_api/queue/data");
        if (!queueStream) return fetchRequest(input, options);
        const signal = options?.signal ?? request?.signal;
        try {
            const response = await fetchRequest(input, options);
            if ((!importPending && !reindexPending) || signal?.aborted) return response;
            if (response.ok && response.body) return observeQueueBody(response.body, signal);
        } catch (error) {
            if ((!importPending && !reindexPending) || signal?.aborted) throw error;
        }
        return new Response(queueFailure, {headers: eventHeaders});
    };
    window.uniSearchLibrary = {
        select(id) {
            if (id === documentId) return;
            documentId = id;
            search?.invalidate();
        },
        focus,
        focusUpload,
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
            search?.leave();
            lockImport(true);
        },
        afterImport,
        beginReindex() {
            clearImportFeedback();
            reindexPending = true;
            search?.invalidate("Đang lập lại chỉ mục. Tra cứu lại sau khi hoàn tất.");
        },
        endReindex(failed) {
            reindexPending = false;
            search?.invalidate("Nhấn Tra cứu để tìm lại trong tài liệu đã chọn.");
            if (failed) {
                const notice = panel.querySelector("#library-import-status .library-notice");
                if (notice) notice.hidden = true;
                setFeedback("Không nhận được kết quả lập lại chỉ mục. Hãy thử lại.",
                    "#library-import-feedback");
            }
        },
        leaveSearch() {
            search?.leave();
        }
    };
}
