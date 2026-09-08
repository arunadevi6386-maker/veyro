(function () {
    "use strict";

    const DEFAULT_TIMEOUT_MS = 5000;
    const activeNotices = new WeakMap();

    function clear(surface) {
        if (!surface) return;
        const active = activeNotices.get(surface);
        if (!active) return;
        if (active.timer !== null) window.clearTimeout(active.timer);
        activeNotices.delete(surface);
    }

    function finish(surface, expected = null) {
        if (!surface) return;
        const active = activeNotices.get(surface);
        if (expected && active !== expected) return;
        clear(surface);
        if (active?.onDismiss) active.onDismiss();
        if (active?.removeOnDismiss) surface.remove();
        else surface.hidden = true;
    }

    function arm(surface, {
        persistent = false,
        timeout = DEFAULT_TIMEOUT_MS,
        onDismiss = null,
        removeOnDismiss = false,
    } = {}) {
        if (!surface) return null;
        clear(surface);
        const active = {
            timer: null,
            onDismiss,
            removeOnDismiss: Boolean(removeOnDismiss),
        };
        activeNotices.set(surface, active);
        surface.dataset.noticePersistent = String(Boolean(persistent));
        if (!persistent) {
            active.timer = window.setTimeout(function () {
                finish(surface, active);
            }, Number.isFinite(timeout) ? timeout : DEFAULT_TIMEOUT_MS);
        }
        return active;
    }

    function show({
        surface,
        message = "",
        type = "",
        persistent = false,
        reloadRequired = false,
        timeout = DEFAULT_TIMEOUT_MS,
        onDismiss = null,
        removeOnDismiss = false,
        manualClose = true,
        dismissLabel = "Dismiss notice",
        action = null,
    } = {}) {
        if (!surface) return;
        clear(surface);
        surface.replaceChildren();
        const noticeMessage = reloadRequired
            ? message || "Something went wrong. Refresh Veyro to continue."
            : message;
        const noticeType = type || (reloadRequired ? "error" : "");
        const noticePersistent = reloadRequired || persistent;
        const noticeAction = reloadRequired ? {
            label: "Refresh",
            ariaLabel: "Refresh Veyro",
            onActivate: function () { window.location.reload(); },
        } : action;
        if (reloadRequired) surface.dataset.noticeReloadRequired = "true";
        else surface.removeAttribute("data-notice-reload-required");
        if (!noticeMessage) {
            surface.hidden = true;
            surface.removeAttribute("data-notice-persistent");
            if (noticeType) surface.dataset.state = noticeType;
            else delete surface.dataset.state;
            return;
        }

        surface.classList.add("veyro-notice-surface");
        if (noticeType) surface.dataset.state = noticeType;
        else delete surface.dataset.state;

        const content = document.createElement("span");
        content.className = "veyro-notice-content";
        content.textContent = noticeMessage;
        surface.appendChild(content);

        if (noticeAction?.label && typeof noticeAction.onActivate === "function") {
            const actionButton = document.createElement("button");
            actionButton.type = "button";
            actionButton.className = "veyro-notice-action";
            actionButton.textContent = noticeAction.label;
            if (noticeAction.ariaLabel) actionButton.setAttribute("aria-label", noticeAction.ariaLabel);
            actionButton.addEventListener("click", noticeAction.onActivate);
            surface.appendChild(actionButton);
        }

        if (manualClose) {
            const dismissButton = document.createElement("button");
            dismissButton.type = "button";
            dismissButton.className = "veyro-notice-dismiss";
            dismissButton.setAttribute("aria-label", dismissLabel);
            dismissButton.title = dismissLabel;
            dismissButton.textContent = "\u00d7";
            dismissButton.addEventListener("click", function () { finish(surface); });
            surface.appendChild(dismissButton);
        }

        surface.hidden = false;
        arm(surface, { persistent: noticePersistent, timeout, onDismiss, removeOnDismiss });
    }

    window.VeyroNoticeLifetime = Object.freeze({
        DEFAULT_TIMEOUT_MS,
        arm,
        clear,
        dismiss: finish,
        show,
    });
}());
