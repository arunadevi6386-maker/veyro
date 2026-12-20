(function () {
    "use strict";

    const polls = new Map();
    // Provider failover may legitimately outlive the first few seconds. Keep
    // polling bounded, but long enough for one normal title attempt.
    const delays = Object.freeze([500, 900, 1500, 2400, 3800, 5600, 8000, 12000]);

    function applyTitle(conversationId, title) {
        const safeTitle = String(title || "").trim();
        if (!safeTitle || safeTitle === "New Chat") return false;
        const row = document.querySelector(
            `.recent-chat[data-chat-id="${CSS.escape(String(conversationId))}"]`
        );
        const titleNode = row?.querySelector(".recent-chat-title");
        if (titleNode) titleNode.textContent = safeTitle;
        if (row?._veyroChatItem) row._veyroChatItem.title = safeTitle;
        document.dispatchEvent(new CustomEvent("veyro:conversation-title-updated", {
            detail: {conversationId: Number(conversationId), title: safeTitle},
        }));
        return Boolean(titleNode);
    }

    function stop(conversationId) {
        const timer = polls.get(Number(conversationId));
        if (timer) window.clearTimeout(timer);
        polls.delete(Number(conversationId));
    }

    function poll(conversationId, attempt) {
        const id = Number(conversationId);
        if (!Number.isSafeInteger(id) || id <= 0 || attempt >= delays.length) {
            stop(id);
            return;
        }
        const timer = window.setTimeout(async function () {
            try {
                const response = await fetch(`/api/conversations/${id}/title`, {
                    headers: {Accept: "application/json"},
                    cache: "no-store",
                });
                if ([401, 403, 404].includes(response.status)) {
                    stop(id);
                    return;
                }
                const payload = await response.json().catch(function () { return {}; });
                if (!response.ok) throw new Error("title_status_failed");
                if (payload.title && payload.title !== "New Chat") {
                    const applied = applyTitle(id, payload.title);
                    if (!applied && typeof window.loadConversations === "function") {
                        await window.loadConversations();
                        applyTitle(id, payload.title);
                    }
                    stop(id);
                    return;
                }
                if (payload.status === "waiting" || payload.status === "manual") {
                    stop(id);
                    return;
                }
            } catch (error) {
                // Optional title refreshes must never disturb the chat UI.
            }
            poll(id, attempt + 1);
        }, delays[attempt]);
        polls.set(id, timer);
    }

    function track(conversationId, generationPending) {
        const id = Number(conversationId);
        if (!generationPending || !Number.isSafeInteger(id) || id <= 0 || polls.has(id)) {
            return false;
        }
        poll(id, 0);
        return true;
    }

    window.VeyroSmartTitles = Object.freeze({track, applyTitle, stop});
}());
