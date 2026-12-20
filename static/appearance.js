(() => {
    "use strict";

    const root = document.documentElement;
    const themeKey = "veyro-theme";
    const accentKey = "veyro-accent";
    const glassKey = "veyro-glass-opacity";
    const defaultAccent = "#4f8cff";
    const defaultGlassOpacity = 55;
    const systemTheme = window.matchMedia("(prefers-color-scheme: light)");

    function saved(key) {
        try { return window.localStorage.getItem(key); } catch (_error) { return null; }
    }

    function persist(key, value) {
        try { window.localStorage.setItem(key, value); } catch (_error) {}
    }

    function applyTheme(theme, save = true) {
        const preference = ["system", "dark", "light", "glass", "monochrome"].includes(theme)
            ? theme : "dark";
        const resolvedTheme = preference === "system" ? (systemTheme.matches ? "light" : "dark") : preference;
        root.dataset.themePreference = preference;
        root.dataset.theme = resolvedTheme;
        if (save) persist(themeKey, preference);
        return { preference, theme: resolvedTheme };
    }

    function channels(hex) {
        return [1, 3, 5].map(index => parseInt(hex.slice(index, index + 2), 16));
    }

    function luminance(hex) {
        const [red, green, blue] = channels(hex).map(value => {
            const channel = value / 255;
            return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
        });
        return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
    }

    function accentForeground(accent, hover) {
        const backgrounds = [accent, hover].map(luminance);
        const minimumContrast = color => {
            const foreground = luminance(color);
            return Math.min(...backgrounds.map(background =>
                (Math.max(foreground, background) + 0.05) / (Math.min(foreground, background) + 0.05)));
        };
        return minimumContrast("#090909") >= minimumContrast("#ffffff") ? "#090909" : "#ffffff";
    }

    function applyAccent(value, save = true) {
        const accent = /^#[0-9a-f]{6}$/i.test(value || "") ? value.toLowerCase() : defaultAccent;
        const rgb = channels(accent);
        const hover = "#" + rgb.map(channel => Math.round(channel * 0.84).toString(16).padStart(2, "0")).join("");
        root.style.setProperty("--accent-color", accent);
        root.style.setProperty("--accent-hover", hover);
        root.style.setProperty("--accent-soft", `rgba(${rgb.join(", ")}, 0.16)`);
        root.style.setProperty("--send-accent-color", accent);
        root.style.setProperty("--send-accent-foreground", accentForeground(accent, hover));
        root.style.setProperty("--accent-contrast", 1.05 / (luminance(accent) + 0.05) >= 4.5 ? "#ffffff" : "#000000");
        if (save) persist(accentKey, accent);
        return accent;
    }

    function applyGlassOpacity(value, save = true) {
        const parsed = Number.parseInt(value, 10);
        const opacity = Number.isFinite(parsed) ? Math.min(80, Math.max(0, parsed)) : defaultGlassOpacity;
        root.style.setProperty("--glass-opacity", String(opacity / 100));
        root.style.setProperty("--glass-alpha", String(1 - opacity / 100));
        if (save) persist(glassKey, String(opacity));
        return opacity;
    }

    function sync(theme, accent, glass, key = null) {
        if (!key || key === themeKey) theme(saved(themeKey), false);
        if (!key || key === accentKey) accent(saved(accentKey), false);
        if (!key || key === glassKey) glass(saved(glassKey), false);
    }

    function watch({ theme = applyTheme, accent = applyAccent, glass = applyGlassOpacity } = {}) {
        window.addEventListener("storage", event => sync(theme, accent, glass, event.key));
        window.addEventListener("pageshow", event => {
            if (event.persisted) sync(theme, accent, glass);
        });
        const onSystemChange = () => {
            if (root.dataset.themePreference === "system") theme("system", false);
        };
        if (systemTheme.addEventListener) systemTheme.addEventListener("change", onSystemChange);
        else systemTheme.addListener(onSystemChange);
    }

    window.VeyroAppearance = { applyTheme, applyAccent, applyGlassOpacity, watch, defaultAccent, defaultGlassOpacity };
    sync(applyTheme, applyAccent, applyGlassOpacity);
})();
