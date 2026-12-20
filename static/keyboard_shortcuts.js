(() => {
    "use strict";

    if (window.__veyroKeyboardShortcutsInitialized) return;
    window.__veyroKeyboardShortcutsInitialized = true;

    const state = {
        enabled: true,
        registry: [],
        bindings: {},
        bindingOptions: [],
        automationCommands: [],
        automationLoaded: false,
        menuOpen: false,
        selectedIndex: 0,
        visibleCommands: [],
        previousFocus: null,
        executing: false,
        chatSearchController: null,
        chatSearchTimer: null,
        searchGeneration: 0,
    };
    const isMac = /Mac|iPhone|iPad/.test(navigator.userAgentData?.platform || navigator.platform || "");
    const $ = (selector, root = document) => root.querySelector(selector);
    const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

    function escapeHtml(value) {
        const element = document.createElement("span");
        element.textContent = String(value ?? "");
        return element.innerHTML;
    }

    function platformPart(part) {
        return ({
            mod: isMac ? "⌘" : "Ctrl",
            shift: isMac ? "⇧" : "Shift",
            alt: isMac ? "⌥" : "Alt",
            comma: ",",
            period: ".",
            slash: "/",
        })[part] || part.toUpperCase();
    }

    function bindingParts(binding) {
        return String(binding || "").split("+").filter(Boolean).map(platformPart);
    }

    function bindingText(binding) {
        return bindingParts(binding).join(isMac ? " " : " + ");
    }

    function bindingHtml(binding) {
        return bindingParts(binding).map(part => `<kbd>${escapeHtml(part)}</kbd>`).join("");
    }

    function normalizeEventBinding(event) {
        if (!(event.ctrlKey || event.metaKey)) return null;
        const parts = ["mod"];
        if (event.shiftKey) parts.push("shift");
        if (event.altKey) parts.push("alt");
        const key = String(event.key || "").toLowerCase();
        const normalizedKey = key === "," ? "comma" : key === "." ? "period" : key === "/" ? "slash" : key;
        if (!/^[a-z]$/.test(normalizedKey) && !["comma", "period", "slash"].includes(normalizedKey)) return null;
        parts.push(normalizedKey);
        return parts.join("+");
    }

    async function api(url, options = {}) {
        const response = await fetch(url, {
            ...options,
            headers: { "Content-Type": "application/json", ...(options.headers || {}) },
        });
        const payload = await response.json().catch(() => ({}));
        if (!response.ok) {
            const error = new Error(payload.error || "Could not save that keyboard setting.");
            error.code = payload.error_code;
            throw error;
        }
        return payload;
    }

    function injectCommandMenu() {
        if ($("#veyroCommandMenu")) return;
        const menu = document.createElement("div");
        menu.id = "veyroCommandMenu";
        menu.className = "veyro-command-menu";
        menu.hidden = true;
        menu.inert = true;
        menu.setAttribute("role", "dialog");
        menu.setAttribute("aria-modal", "true");
        menu.setAttribute("aria-hidden", "true");
        menu.setAttribute("aria-labelledby", "veyroCommandMenuTitle");
        menu.innerHTML = `
            <div class="veyro-command-menu-backdrop" data-command-close></div>
            <section class="veyro-command-palette" tabindex="-1">
                <h2 id="veyroCommandMenuTitle" class="sr-only">Veyro Command Menu</h2>
                <label class="veyro-command-search" for="veyroCommandSearch">
                    <i class="fa-solid fa-magnifying-glass" aria-hidden="true"></i>
                    <input id="veyroCommandSearch" type="search" placeholder="Search commands, chats, and tools..." autocomplete="off" maxlength="80" aria-controls="veyroCommandResults">
                    <kbd>Esc</kbd>
                </label>
                <div id="veyroCommandResults" class="veyro-command-results" role="listbox" aria-label="Commands"></div>
                <footer class="veyro-command-footer" aria-hidden="true"><span><kbd>↑</kbd><kbd>↓</kbd> Navigate</span><span><kbd>↵</kbd> Open</span><span class="veyro-command-status">Veyro Command Menu</span></footer>
            </section>`;
        document.body.append(menu);
        $("[data-command-close]", menu).addEventListener("click", () => closeCommandMenu());
        $("#veyroCommandSearch", menu).addEventListener("input", event => {
            renderCommandResults(event.target.value);
            scheduleChatSearch(event.target.value);
        });
        setCommandMenuVisibility(false);
    }

    function isCommandMenuVisible() {
        const menu = $("#veyroCommandMenu");
        return Boolean(menu && !menu.hidden && menu.getAttribute("aria-hidden") !== "true");
    }

    function setCommandMenuVisibility(visible) {
        const menu = $("#veyroCommandMenu");
        if (!menu) return;
        menu.hidden = !visible;
        menu.inert = !visible;
        menu.setAttribute("aria-hidden", String(!visible));
        if (!visible) menu.style.removeProperty("display");
    }

    function settingsOpen(section = "general") {
        if (typeof window.openSettingsPanel === "function") {
            window.openSettingsPanel(section);
        } else if ($("#settingsBtn")) {
            $("#settingsBtn").click();
            window.setTimeout(() => $(`[data-settings-section="${section}"]`)?.click(), 0);
        } else {
            window.location.assign(`/?settings=${encodeURIComponent(section)}`);
        }
    }

    const handlers = {
        open_command_menu: () => openCommandMenu(),
        new_chat: () => {
            const button = $("#newChatBtn");
            if (button) button.click(); else window.location.assign("/?command=new-chat");
        },
        voice_mode: () => {
            if (typeof window.VeyroVoiceMode?.open === "function") window.VeyroVoiceMode.open();
            else window.location.assign("/?command=voice");
        },
        recent_chats: () => {
            const button = $("#historyNav");
            if (button) button.click(); else window.location.assign("/?command=history");
        },
        automation_shortcuts: () => window.location.assign("/shortcuts?view=gallery"),
        settings: () => settingsOpen("general"),
        shortcut_guide: () => settingsOpen("keyboard"),
        close_active: () => closeCommandMenu(),
    };

    function baseCommands() {
        return [
            { id:"quick.new-chat", group:"Quick Actions", name:"New Chat", description:"Start a fresh Veyro conversation", icon:"fa-pen-to-square", binding:state.bindings.new_chat, run:handlers.new_chat },
            { id:"quick.voice", group:"Quick Actions", name:"Open Voice Mode", description:"Start a voice conversation with Veyro", icon:"fa-wave-square", binding:state.bindings.voice_mode, run:handlers.voice_mode },
            { id:"quick.history", group:"Quick Actions", name:"Open Recent Chats", description:"Browse your conversation history", icon:"fa-clock-rotate-left", binding:state.bindings.recent_chats, run:handlers.recent_chats },
            { id:"quick.settings", group:"Quick Actions", name:"Open Settings", description:"Personalize Veyro", icon:"fa-gear", binding:state.bindings.settings, run:handlers.settings },
            { id:"ai.images", group:"AI Tools", name:"Image Tools", description:"Open Veyro image generation tools", icon:"fa-image", run:() => {
                if (typeof window.openMediaGenerationPanel === "function") {
                    window.openMediaGenerationPanel();
                    if (typeof window.syncMediaGenerationMode === "function") window.syncMediaGenerationMode("image");
                } else window.location.assign("/?command=images");
            }},
            { id:"ai.document", group:"AI Tools", name:"Attach a Document", description:"Choose a supported document for Veyro", icon:"fa-file-arrow-up", run:() => {
                const input = $("#documentInput");
                if (input) input.click(); else window.location.assign("/?command=document");
            }},
            { id:"shortcuts.gallery", group:"Veyro Automation", name:"Open Automation Gallery", description:"Explore 72 automation shortcuts", icon:"fa-bolt", binding:state.bindings.automation_shortcuts, run:() => window.location.assign("/shortcuts?view=gallery") },
            { id:"shortcuts.mine", group:"Veyro Automation", name:"Open My Shortcuts", description:"View your personal automation workflows", icon:"fa-layer-group", run:() => window.location.assign("/shortcuts?view=mine") },
            { id:"nav.chat", group:"Navigation", name:"Chat", description:"Return to the Veyro chat workspace", icon:"fa-message", run:() => window.location.assign("/") },
            { id:"nav.history", group:"Navigation", name:"History", description:"Open conversation history", icon:"fa-clock-rotate-left", binding:state.bindings.recent_chats, run:handlers.recent_chats },
            { id:"nav.settings", group:"Navigation", name:"Keyboard Shortcuts Settings", description:"Configure shortcuts and view the guide", icon:"fa-keyboard", binding:state.bindings.shortcut_guide, run:handlers.shortcut_guide },
        ];
    }

    async function loadAutomationCommands() {
        if (state.automationLoaded) return;
        state.automationLoaded = true;
        try {
            const payload = await api("/api/shortcuts/bootstrap");
            const templates = (payload.templates || [])
                .filter(item => item.availability === "available")
                .map(item => ({
                    id:`automation.template.${item.id}`, group:"Veyro Automation",
                    name:item.name, description:`Run automation · ${item.description}`,
                    icon:"fa-bolt", search:[item.category,...(item.keywords || [])].join(" "),
                    run:() => window.location.assign(`/shortcuts?run=template&id=${encodeURIComponent(item.id)}`),
                }));
            const personal = (payload.shortcuts || []).map(item => ({
                id:`automation.personal.${item.id}`, group:"My Automation Shortcuts",
                name:item.name, description:item.description || "Run your personal workflow",
                icon:"fa-diagram-project", search:"personal workflow automation",
                run:() => window.location.assign(`/shortcuts?run=shortcut&id=${encodeURIComponent(item.id)}`),
            }));
            state.automationCommands = [...personal, ...templates];
            if (state.menuOpen) renderCommandResults($("#veyroCommandSearch")?.value || "");
        } catch (_) {
            state.automationCommands = [];
        }
    }

    function commandHaystack(command) {
        return [command.name, command.description, command.group, command.search || ""].join(" ").toLowerCase();
    }

    function matchingCommands(query) {
        const normalized = String(query || "").trim().toLowerCase();
        const commands = [...baseCommands(), ...state.automationCommands];
        const seen = new Set();
        return commands.filter(command => {
            if (seen.has(command.id)) return false;
            seen.add(command.id);
            return !normalized || commandHaystack(command).includes(normalized);
        }).slice(0, 40);
    }

    function renderCommandResults(query, chatCommands = null) {
        if (!state.menuOpen) return;
        const results = $("#veyroCommandResults");
        const commands = matchingCommands(query);
        if (Array.isArray(chatCommands)) commands.push(...chatCommands);
        state.visibleCommands = commands;
        state.selectedIndex = Math.min(state.selectedIndex, Math.max(0, commands.length - 1));
        results.replaceChildren();
        if (!commands.length) {
            results.innerHTML = '<div class="veyro-command-empty"><i class="fa-solid fa-magnifying-glass"></i><strong>No matching commands</strong><p>Try a feature, chat title, or automation name.</p></div>';
            return;
        }
        const groups = new Map();
        commands.forEach(command => {
            if (!groups.has(command.group)) groups.set(command.group, []);
            groups.get(command.group).push(command);
        });
        let globalIndex = 0;
        groups.forEach((items, group) => {
            const section = document.createElement("section");
            section.className = "veyro-command-group";
            section.innerHTML = `<p class="veyro-command-group-label">${escapeHtml(group)}</p>`;
            items.forEach(command => {
                const index = globalIndex++;
                const button = document.createElement("button");
                button.type = "button";
                button.className = "veyro-command-result";
                button.classList.toggle("is-selected", index === state.selectedIndex);
                button.setAttribute("role", "option");
                button.setAttribute("aria-selected", String(index === state.selectedIndex));
                button.dataset.commandIndex = String(index);
                button.innerHTML = `<span class="veyro-command-result-icon"><i class="fa-solid ${command.icon}" aria-hidden="true"></i></span><span class="veyro-command-result-copy"><strong>${escapeHtml(command.name)}</strong><small>${escapeHtml(command.description)}</small></span>${command.binding ? `<span class="keyboard-binding-display">${bindingHtml(command.binding)}</span>` : ""}`;
                button.addEventListener("mousemove", () => selectCommand(index, false));
                button.addEventListener("click", () => executeCommand(index));
                section.append(button);
            });
            results.append(section);
        });
    }

    function selectCommand(index, scroll = true) {
        if (!state.visibleCommands.length) return;
        state.selectedIndex = (index + state.visibleCommands.length) % state.visibleCommands.length;
        $$(".veyro-command-result").forEach((button, buttonIndex) => {
            const selected = buttonIndex === state.selectedIndex;
            button.classList.toggle("is-selected", selected);
            button.setAttribute("aria-selected", String(selected));
            if (selected && scroll) button.scrollIntoView({ block:"nearest" });
        });
    }

    async function executeCommand(index = state.selectedIndex) {
        const command = state.visibleCommands[index];
        if (!command || state.executing) return;
        if (voiceModeActive() && command.id !== "quick.voice") {
            const status = $(".veyro-command-status");
            if (status) status.textContent = "Close Voice Mode before navigating";
            return;
        }
        state.executing = true;
        closeCommandMenu({ restoreFocus:false });
        try { await command.run(); }
        finally { window.setTimeout(() => { state.executing = false; }, 180); }
    }

    function openCommandMenu(options = {}) {
        if (state.menuOpen || isCommandMenuVisible() || isBuilderOpen()) return false;
        injectCommandMenu();
        state.previousFocus = options.restoreTarget || document.activeElement;
        state.menuOpen = true;
        state.selectedIndex = 0;
        setCommandMenuVisibility(true);
        document.documentElement.dataset.commandMenuOpen = "true";
        const search = $("#veyroCommandSearch");
        const status = $(".veyro-command-status");
        if (status) status.textContent = "Veyro Command Menu";
        search.value = options.query || "";
        try {
            renderCommandResults(search.value);
        } catch (error) {
            const results = $("#veyroCommandResults");
            if (results) results.innerHTML = '<div class="veyro-command-empty"><i class="fa-solid fa-circle-exclamation"></i><strong>Commands could not load</strong><p>Press Escape or click outside to close, then try again.</p></div>';
        }
        window.requestAnimationFrame(() => { search.focus(); search.select(); });
        void loadAutomationCommands();
        if (search.value.length >= 2) scheduleChatSearch(search.value);
        return true;
    }

    function closeCommandMenu({ restoreFocus = true } = {}) {
        const wasOpen = state.menuOpen || isCommandMenuVisible();
        state.menuOpen = false;
        state.chatSearchController?.abort();
        state.chatSearchController = null;
        window.clearTimeout(state.chatSearchTimer);
        setCommandMenuVisibility(false);
        delete document.documentElement.dataset.commandMenuOpen;
        if (wasOpen && restoreFocus && state.previousFocus?.isConnected) state.previousFocus.focus({ preventScroll:true });
        state.previousFocus = null;
    }

    function scheduleChatSearch(query) {
        window.clearTimeout(state.chatSearchTimer);
        state.chatSearchController?.abort();
        state.chatSearchController = null;
        const normalized = String(query || "").trim();
        if (normalized.length < 2) return;
        const generation = ++state.searchGeneration;
        state.chatSearchTimer = window.setTimeout(async () => {
            const controller = new AbortController();
            state.chatSearchController = controller;
            try {
                const response = await fetch(`/api/conversations/search?q=${encodeURIComponent(normalized)}`, { signal:controller.signal });
                const payload = await response.json().catch(() => ({}));
                if (!response.ok || generation !== state.searchGeneration || !state.menuOpen) return;
                const chats = (payload.results || []).map(chat => ({
                    id:`chat.${chat.conversation_id}`, group:"Chats", name:chat.title,
                    description:"Open conversation", icon:"fa-message",
                    run:() => window.location.assign(`/conversation/${chat.conversation_id}`),
                }));
                renderCommandResults(normalized, chats);
            } catch (error) {
                if (error.name !== "AbortError") renderCommandResults(normalized);
            }
        }, 160);
    }

    function isBuilderOpen() {
        const builder = $("#builderDialog");
        return Boolean(builder && !builder.hidden);
    }

    function sensitiveDialogOpen() {
        return ["#subscriptionConfirmDialog", "#chatDeleteModal", "#historyDeleteConfirmDialog"]
            .some(selector => { const element = $(selector); return element && !element.hidden; });
    }

    function voiceModeActive() {
        const overlay = $("#voiceModeOverlay");
        const mini = $("#voiceModeMini");
        return Boolean((overlay && !overlay.hidden) || (mini && !mini.hidden));
    }

    function handleGlobalKeydown(event) {
        if (event.isComposing || event.keyCode === 229) return;
        if (state.menuOpen || isCommandMenuVisible()) {
            if (event.key === "Escape") { event.preventDefault(); event.stopImmediatePropagation(); closeCommandMenu(); }
            else if (event.key === "ArrowDown") { event.preventDefault(); selectCommand(state.selectedIndex + 1); }
            else if (event.key === "ArrowUp") { event.preventDefault(); selectCommand(state.selectedIndex - 1); }
            else if (event.key === "Enter") { event.preventDefault(); void executeCommand(); }
            return;
        }
        if (!state.enabled || event.repeat || isBuilderOpen() || sensitiveDialogOpen()) return;
        const binding = normalizeEventBinding(event);
        if (!binding) return;
        const action = state.registry.find(item => state.bindings[item.id] === binding && item.availability === "available");
        const handler = action ? handlers[action.handler] : null;
        if (!handler) return;
        if (voiceModeActive() && action.id !== "command_menu") return;
        event.preventDefault();
        event.stopImmediatePropagation();
        handler();
    }

    function setSettingsStatus(message = "", error = false) {
        const status = $("#keyboardSettingsStatus");
        if (!status) return;
        status.textContent = message;
        status.classList.toggle("is-error", error);
    }

    function renderPlatformLabels() {
        $$('[data-platform-mod]').forEach(element => { element.textContent = isMac ? "⌘ Command" : "Ctrl"; });
    }

    function renderKeyboardSettings() {
        renderPlatformLabels();
        const toggle = $("#keyboardShortcutsEnabled");
        if (toggle) toggle.checked = state.enabled;
        const badge = $("#keyboardShortcutState");
        if (badge) { badge.textContent = state.enabled ? "Enabled" : "Disabled"; badge.classList.toggle("is-on", state.enabled); }
        if ($("#keyboardDisabledNote")) $("#keyboardDisabledNote").hidden = state.enabled;
        renderShortcutGuide();
    }

    function renderShortcutGuide() {
        const list = $("#keyboardShortcutList");
        if (!list) return;
        const query = $("#keyboardGuideSearch")?.value.trim().toLowerCase() || "";
        const shortcuts = state.registry.filter(item => !query || [item.name,item.description,item.scope].join(" ").toLowerCase().includes(query));
        list.replaceChildren(...shortcuts.map(item => {
            const row = document.createElement("article");
            row.className = "keyboard-shortcut-row";
            const binding = state.bindings[item.id] || item.default_binding;
            row.innerHTML = `<div class="keyboard-shortcut-row-name"><strong>${escapeHtml(item.name)}</strong><small>${escapeHtml(item.scope)} · ${item.availability === "available" ? "Available" : "Unavailable"} · ${item.customizable === false ? "Fixed behavior" : "Conflict-checked"}</small></div><p class="keyboard-shortcut-description">${escapeHtml(item.description)}</p><div class="keyboard-binding-display" aria-label="${escapeHtml(bindingText(binding))}">${bindingHtml(binding)}</div>`;
            if (item.customizable === false) {
                const fixed = document.createElement("span");
                fixed.className = "keyboard-binding-fixed";
                fixed.textContent = "Built in";
                row.append(fixed);
                return row;
            }
            const select = document.createElement("select");
            select.className = "keyboard-binding-select";
            select.setAttribute("aria-label", `Key combination for ${item.name}`);
            state.bindingOptions.forEach(option => {
                const node = document.createElement("option"); node.value = option; node.textContent = bindingText(option); select.append(node);
            });
            select.value = binding;
            select.addEventListener("change", () => saveBinding(item.id, select.value, select));
            row.append(select);
            return row;
        }));
        list.hidden = shortcuts.length === 0;
        if ($("#keyboardShortcutEmpty")) $("#keyboardShortcutEmpty").hidden = shortcuts.length !== 0;
    }

    async function saveBinding(actionId, binding, control) {
        const previous = state.bindings[actionId];
        control.disabled = true;
        setSettingsStatus("Saving…");
        try {
            const payload = await api("/api/keyboard-shortcuts", { method:"PATCH", body:JSON.stringify({ bindings:{ [actionId]:binding } }) });
            Object.assign(state, { enabled:payload.preferences.enabled, bindings:payload.preferences.bindings });
            renderKeyboardSettings();
            setSettingsStatus("Shortcut saved.");
        } catch (error) {
            state.bindings[actionId] = previous;
            renderKeyboardSettings();
            setSettingsStatus(error.message, true);
        } finally { control.disabled = false; }
    }

    async function saveEnabled(enabled, control) {
        control.disabled = true;
        setSettingsStatus("Saving…");
        try {
            const payload = await api("/api/keyboard-shortcuts", { method:"PATCH", body:JSON.stringify({ enabled }) });
            state.enabled = payload.preferences.enabled; state.bindings = payload.preferences.bindings;
            renderKeyboardSettings(); setSettingsStatus(enabled ? "Keyboard Shortcuts enabled." : "Keyboard Shortcuts disabled.");
        } catch (error) { control.checked = state.enabled; setSettingsStatus(error.message, true); }
        finally { control.disabled = false; }
    }

    async function restoreDefaults() {
        const button = $("#restoreKeyboardDefaults");
        button.disabled = true; setSettingsStatus("Restoring defaults…");
        try {
            const payload = await api("/api/keyboard-shortcuts", { method:"PATCH", body:JSON.stringify({ restore_defaults:true }) });
            state.enabled = payload.preferences.enabled; state.bindings = payload.preferences.bindings;
            renderKeyboardSettings(); setSettingsStatus("Default combinations restored.");
        } catch (error) { setSettingsStatus(error.message, true); }
        finally { button.disabled = false; }
    }

    function bindSettingsUi() {
        $("#keyboardShortcutsEnabled")?.addEventListener("change", event => saveEnabled(event.target.checked, event.target));
        $("#keyboardGuideSearch")?.addEventListener("input", renderShortcutGuide);
        $("#restoreKeyboardDefaults")?.addEventListener("click", restoreDefaults);
        $("#tryCommandMenu")?.addEventListener("click", event => openCommandMenu({ restoreTarget:event.currentTarget }));
        $("#keyboardGuideDemo")?.addEventListener("click", event => openCommandMenu({ query:"Shortcuts", restoreTarget:event.currentTarget }));
    }

    function handleLaunchParameters() {
        if (!$("#settingsPanel")) return;
        const params = new URLSearchParams(window.location.search);
        const settings = params.get("settings");
        const command = params.get("command");
        if (settings === "keyboard") settingsOpen("keyboard");
        else if (command === "voice") window.setTimeout(() => handlers.voice_mode(), 0);
        else if (command === "history") window.setTimeout(() => handlers.recent_chats(), 0);
        else if (command === "new-chat") window.setTimeout(() => handlers.new_chat(), 0);
        else if (command === "images") window.setTimeout(() => baseCommands().find(item => item.id === "ai.images")?.run(), 0);
        else if (command === "document") window.setTimeout(() => baseCommands().find(item => item.id === "ai.document")?.run(), 0);
    }

    document.addEventListener("veyro:conversation-title-updated", function () {
        if (!state.menuOpen) return;
        const query = $("#veyroCommandSearch")?.value || "";
        renderCommandResults(query);
        scheduleChatSearch(query);
    });

    async function initialise() {
        injectCommandMenu();
        closeCommandMenu({ restoreFocus:false });
        bindSettingsUi();
        renderPlatformLabels();
        document.addEventListener("keydown", handleGlobalKeydown, true);
        try {
            const payload = await api("/api/keyboard-shortcuts");
            state.enabled = payload.preferences.enabled;
            state.bindings = payload.preferences.bindings;
            state.registry = payload.registry;
            state.bindingOptions = payload.binding_options;
            renderKeyboardSettings();
            handleLaunchParameters();
        } catch (_) {
            closeCommandMenu({ restoreFocus:false });
            setSettingsStatus("Could not load keyboard shortcut settings.", true);
        }
    }

    window.VeyroCommandMenu = Object.freeze({ open:openCommandMenu, close:closeCommandMenu, isOpen:() => state.menuOpen });
    initialise();
})();
