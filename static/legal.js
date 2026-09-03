(() => {
    "use strict";

    const params = new URLSearchParams(window.location.search);
    const source = params.get("from");
    const destinations = {
        login: "/login",
        register: "/register",
        settings: "/",
    };
    const validSource = Object.hasOwn(destinations, source) ? source : null;
    const root = document.documentElement;
    let theme = null;
    let storedAccent = null;
    try {
        theme = localStorage.getItem("veyro-theme");
        storedAccent = localStorage.getItem("veyro-accent");
    } catch (error) {
        // Appearance storage is optional; legal content remains accessible.
    }

    root.dataset.theme = ["light", "glass"].includes(theme) ? theme : "dark";
    if (/^#[0-9a-f]{6}$/i.test(storedAccent || "")) {
        root.style.setProperty("--veyro-accent", storedAccent);
    }
    root.dataset.legalSource = validSource || "direct";

    document.querySelectorAll("[data-legal-back], [data-legal-back-secondary]").forEach((back) => {
        back.href = validSource ? destinations[validSource] : "/login";
        if (!back.hasAttribute("data-legal-back")) return;
        back.textContent = validSource === "settings" ? "Back to chat" : "Back to login";
        if (validSource === "register") back.textContent = "Back to register";
    });

    document.querySelectorAll('a[href="/privacy"], a[href="/terms"], a[href="/acceptable-use"]').forEach((link) => {
        if (!validSource) return;
        const url = new URL(link.href, window.location.origin);
        url.searchParams.set("from", validSource);
        link.href = `${url.pathname}${url.search}`;
    });
}());
