(function () {
    "use strict";

    const welcome = document.getElementById("welcomeScreen");
    const status = document.getElementById("welcomeActionStatus");
    if (!welcome) return;

    const reflectionMedia = window.matchMedia(
        "(any-hover: hover) and (any-pointer: fine) and (prefers-reduced-motion: no-preference)"
    );
    const reflectionListeners = new AbortController();
    const signal = reflectionListeners.signal;
    let reflectionCard = null;
    let reflectionFrame = 0;
    let pointerX = 0;
    let pointerY = 0;

    function resetReflection() {
        if (reflectionFrame) window.cancelAnimationFrame(reflectionFrame);
        reflectionFrame = 0;
        if (!reflectionCard) return;
        reflectionCard.classList.remove("is-reflecting");
        reflectionCard.style.removeProperty("--reflection-x");
        reflectionCard.style.removeProperty("--reflection-y");
        reflectionCard.style.removeProperty("--reflection-angle");
        reflectionCard = null;
    }

    function renderReflection() {
        reflectionFrame = 0;
        const bounds = reflectionCard.getBoundingClientRect();
        if (!bounds.width || !bounds.height) {
            resetReflection();
            return;
        }
        const x = Math.max(-0.5, Math.min(0.5, (pointerX - bounds.left) / bounds.width - 0.5));
        const y = Math.max(-0.5, Math.min(0.5, (pointerY - bounds.top) / bounds.height - 0.5));
        reflectionCard.style.setProperty("--reflection-x", (x * 47).toFixed(2) + "%");
        reflectionCard.style.setProperty("--reflection-y", (y * 52).toFixed(2) + "%");
        reflectionCard.style.setProperty("--reflection-angle", (-24 + x * 26).toFixed(2) + "deg");
        reflectionCard.classList.add("is-reflecting");
    }

    welcome.querySelectorAll(".veyro-feature-card").forEach(function (card) {
        card.addEventListener("pointermove", function (event) {
            if (!reflectionMedia.matches || event.pointerType !== "mouse") return;
            if (reflectionCard !== card) resetReflection();
            reflectionCard = card;
            pointerX = event.clientX;
            pointerY = event.clientY;
            // Coalesce input into one read and update per frame, only while moving.
            if (!reflectionFrame) reflectionFrame = window.requestAnimationFrame(renderReflection);
        }, { passive: true, signal });
        const clearCard = function () {
            if (reflectionCard === card) resetReflection();
        };
        card.addEventListener("pointerleave", clearCard, { signal });
        card.addEventListener("pointercancel", clearCard, { signal });
    });
    reflectionMedia.addEventListener("change", resetReflection, { signal });
    window.addEventListener("blur", resetReflection, { signal });
    window.addEventListener("pagehide", resetReflection, { signal });

    function announce(message) {
        if (!status) return;
        status.textContent = message;
        status.hidden = false;
        window.clearTimeout(announce.timer);
        announce.timer = window.setTimeout(function () {
            status.hidden = true;
        }, 4200);
    }

    function openComingSoon(button, message) {
        const notice = window.showSkillsPanelNotice;
        if (typeof notice === "function") notice(button, message);
        announce(message);
    }

    function activateFeature(button) {
        const feature = button.dataset.veyroFeature;
        if (feature === "live-vision" || feature === "vision-task") {
            document.getElementById("visionBtn")?.click();
            announce(feature === "live-vision"
                ? "Live Vision is coming soon. Screen capture never starts without your action and permission."
                : "Vision Task is coming soon. No screen monitoring has started.");
            return;
        }
        if (feature === "veyro-browser") {
            openComingSoon(button, "Veyro Browser is coming soon.");
            return;
        }
        if (feature === "veyro-dot") {
            openComingSoon(button, "Veyro Dot is coming soon.");
            return;
        }
        if (feature === "shortcuts") {
            window.location.assign("/shortcuts");
            return;
        }
        if (feature === "video-generating") {
            const videoAction = document.getElementById("generateVideo");
            if (videoAction) videoAction.click();
            else announce("Video generation is not available in this workspace.");
            return;
        }
        if (feature === "enhanced-prompt") {
            const input = document.getElementById("message");
            const generate = document.getElementById("generatePromptBtn");
            input?.focus({preventScroll: false});
            if (generate && !generate.disabled) generate.click();
            else announce("Type a short draft in the composer, then choose Enhanced Prompt again.");
        }
    }

    welcome.querySelectorAll("button[data-veyro-feature]").forEach(function (button) {
        button.addEventListener("click", function () { activateFeature(button); });
    });

    window.VeyroPremiumWelcome = Object.freeze({
        activateFeature,
        announce,
        dispose() {
            resetReflection();
            window.clearTimeout(announce.timer);
            reflectionListeners.abort();
        },
    });
}());
