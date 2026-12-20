(function (global) {
    "use strict";

    function cleanName(value) {
        return typeof value === "string"
            ? value.replace(/[\u0000-\u001f\u007f]/g, " ").replace(/\s+/g, " ").trim().slice(0, 80)
            : "";
    }

    function localPeriod(hour) {
        const localHour = Number.isFinite(Number(hour)) ? Number(hour) : new Date().getHours();
        if (localHour >= 5 && localHour < 12) {
            return "morning";
        }
        if (localHour >= 12 && localHour < 17) {
            return "afternoon";
        }
        return "evening";
    }

    function greetingFor(kind, displayName, hour) {
        const name = cleanName(displayName);
        if (kind === "first") {
            return name ? `Welcome to Veyro, ${name}.` : "Welcome to Veyro.";
        }
        const greeting = `Good ${localPeriod(hour)}`;
        return name ? `${greeting}, ${name}.` : `${greeting}.`;
    }

    function firstName(displayName) {
        const name = cleanName(displayName);
        return name ? name.split(/\s+/)[0] : "";
    }

    function homepageGreeting(displayName) {
        const name = firstName(displayName);
        return name ? `Hello, ${name}!` : "Hello!";
    }

    function initialize(root) {
        if (!root) {
            return false;
        }

        const heading = root.querySelector("[data-welcome-heading]");
        const prompt = root.querySelector("[data-welcome-prompt]");
        const eyebrow = root.querySelector("[data-welcome-eyebrow]");
        if (!heading || !prompt || !eyebrow) {
            return false;
        }

        heading.textContent = homepageGreeting(root.dataset.displayName);
        prompt.textContent = "How can I help you today?";
        eyebrow.hidden = true;
        root.classList.add("is-personalized");
        return true;
    }

    const api = Object.freeze({cleanName, localPeriod, greetingFor, firstName, homepageGreeting, initialize});
    global.VeyroPersonalWelcome = api;

    if (typeof document === "undefined") {
        return;
    }

    const start = function () {
        initialize(document.getElementById("welcomeScreen"));
    };
    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", start, {once: true});
    } else {
        start();
    }
}(typeof window !== "undefined" ? window : globalThis));
