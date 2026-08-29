// ======================================================
// DOM
// ======================================================

const chat = document.getElementById("chat");
const input = document.getElementById("message");
const sendBtn = document.getElementById("sendBtn");
const pluginBtn = document.getElementById("pluginBtn");
const attachBtn = document.getElementById("attachBtn");
const attachMenu = document.getElementById("attachMenu");
const attachImage = document.getElementById("attachImage");
const imageInput = document.getElementById("imageInput");
const documentInput = document.getElementById("documentInput");
const cameraInput = document.getElementById("cameraInput");
const attachCamera = document.getElementById("attachCamera");
const attachDocument = document.getElementById("attachDocument");
const imagePreview = document.getElementById("imagePreview");
const attachmentError = document.getElementById("attachmentError");
const generatePromptBtn = document.getElementById("generatePromptBtn");
const promptGenerationUtility = document.getElementById("promptGenerationUtility");
const promptGenerationHint = document.getElementById("promptGenerationHint");
const composerDropOverlay = document.getElementById("composerDropOverlay");
const micBtn = document.getElementById("micBtn");
const responseModeControl = document.getElementById("responseModeControl");
const responseModeButton = document.getElementById("responseModeButton");
const responseModeLabel = document.getElementById("responseModeLabel");
const responseModePopover = document.getElementById("responseModePopover");
const responseModeSlider = document.getElementById("responseModeSlider");
const responseModeValue = document.getElementById("responseModeValue");
const newChatBtn = document.getElementById("newChatBtn");
const typing = document.getElementById("typing");
const typingLabel = document.getElementById("typingLabel");
const jumpToLatest = document.getElementById("jumpToLatest");
const mobileChatActions = document.getElementById("mobileChatActions");
const recentChats = document.getElementById("recentChats");
const editResendNotice = document.getElementById("editResendNotice");
const cancelEditResend = document.getElementById("cancelEditResend");
const selectedContextChip = document.getElementById("selectedContextChip");
const selectedContextPreview = document.getElementById("selectedContextPreview");
const removeSelectedContext = document.getElementById("removeSelectedContext");
const mediaComposerMode = document.getElementById("mediaComposerMode");
const mediaComposerModeLabel = document.getElementById("mediaComposerModeLabel");
const cancelMediaComposerMode = document.getElementById("cancelMediaComposerMode");
const composerInputBox = document.querySelector(".input-box");
const sidebar = document.getElementById("sidebar");
const sidebarToggle = document.getElementById("sidebarToggle");
const themeToggle = document.getElementById("themeToggle");
const appearanceBtn = document.getElementById("appearanceBtn");
const appearancePanel = document.getElementById("appearancePanel");
const appearanceClose = document.getElementById("appearanceClose");
const settingsBtn = document.getElementById("settingsBtn");
const settingsPanel = document.getElementById("settingsPanel");
const settingsClose = document.getElementById("settingsClose");
const settingsError = document.getElementById("settingsError");
const openAppearanceFromSettings = document.getElementById("openAppearanceFromSettings");
const accountProfileBtn = document.getElementById("accountProfileBtn");
const settingsAccountSection = document.getElementById("settingsAccountSection");
const sidebarProfileName = document.getElementById("sidebarProfileName");
const sidebarProfileAvatar = document.getElementById("sidebarProfileAvatar");
const settingsProfileName = document.getElementById("settingsProfileName");
const settingsProfileAvatar = document.getElementById("settingsProfileAvatar");
const settingsProfileEmail = document.getElementById("settingsProfileEmail");
const profileDisplayNameForm = document.getElementById("profileDisplayNameForm");
const profileDisplayName = document.getElementById("profileDisplayName");
const profileEmail = document.getElementById("profileEmail");
const profileDisplayNameSave = document.getElementById("profileDisplayNameSave");
const profileDisplayNameStatus = document.getElementById("profileDisplayNameStatus");
const subscriptionButton = document.getElementById("subscriptionButton");
const subscriptionTopLabel = document.getElementById("subscriptionTopLabel");
const sidebarPlanLabel = document.getElementById("sidebarPlanLabel");
const settingsCurrentPlan = document.getElementById("settingsCurrentPlan");
const settingsCurrentPrice = document.getElementById("settingsCurrentPrice");
const settingsPaymentStatus = document.getElementById("settingsPaymentStatus");
const settingsSubscriptionLimits = document.getElementById("settingsSubscriptionLimits");
const settingsLimitsSection = document.getElementById("settingsLimitsSection");
const openSubscriptionFromSettings = document.getElementById("openSubscriptionFromSettings");
const openSubscriptionFromAccount = document.getElementById("openSubscriptionFromAccount");
const settingsAccountPlan = document.getElementById("settingsAccountPlan");
const subscriptionPanel = document.getElementById("subscriptionPanel");
const subscriptionClose = document.getElementById("subscriptionClose");
const subscriptionError = document.getElementById("subscriptionError");
const subscriptionPlanCards = document.getElementById("subscriptionPlanCards");
const subscriptionConfirmDialog = document.getElementById("subscriptionConfirmDialog");
const subscriptionConfirmTitle = document.getElementById("subscriptionConfirmTitle");
const subscriptionConfirmPrice = document.getElementById("subscriptionConfirmPrice");
const subscriptionConfirmDescription = document.getElementById("subscriptionConfirmDescription");
const subscriptionConfirmCancel = document.getElementById("subscriptionConfirmCancel");
const subscriptionConfirmAction = document.getElementById("subscriptionConfirmAction");
const breakReminderDialog = document.getElementById("breakReminderDialog");
const breakReminderClose = document.getElementById("breakReminderClose");
const breakReminderTakeBreak = document.getElementById("breakReminderTakeBreak");
const breakReminderContinue = document.getElementById("breakReminderContinue");
const subscriptionLimitDialog = document.getElementById("subscriptionLimitDialog");
const subscriptionLimitCloseIcon = document.getElementById("subscriptionLimitCloseIcon");
const subscriptionLimitTitle = document.getElementById("subscriptionLimitTitle");
const subscriptionLimitDescription = document.getElementById("subscriptionLimitDescription");
const subscriptionLimitValue = document.getElementById("subscriptionLimitValue");
const subscriptionLimitReset = document.getElementById("subscriptionLimitReset");
const subscriptionLimitClose = document.getElementById("subscriptionLimitClose");
const subscriptionLimitPrimary = document.getElementById("subscriptionLimitPrimary");
const subscriptionLimitNotice = document.getElementById("subscriptionLimitNotice");
const accentColorPicker = document.getElementById("accentColorPicker");
const accentPickerValue = document.querySelector(".accent-picker-value");
const resetAppearance = document.getElementById("resetAppearance");
const glassTransparencySection = document.getElementById("glassTransparencySection");
const glassTransparency = document.getElementById("glassTransparency");
const glassTransparencyValue = document.getElementById("glassTransparencyValue");
const skillsNav = document.getElementById("skillsNav");
const skillsPanel = document.getElementById("skillsPanel");
const thinkToggle = document.getElementById("thinkToggle");
const thinkStateLabel = document.getElementById("thinkStateLabel");
const deepResearchToggle = document.getElementById("deepResearchToggle");
const deepResearchStateLabel = document.getElementById("deepResearchStateLabel");
const historyNav = document.getElementById("historyNav");
const historyPanel = document.getElementById("historyPanel");
const historyClose = document.getElementById("historyClose");
const historySelectToggle = document.getElementById("historySelectToggle");
const historySelectionBar = document.getElementById("historySelectionBar");
const historySelectionCount = document.getElementById("historySelectionCount");
const historyCancelSelection = document.getElementById("historyCancelSelection");
const historyDeleteSelected = document.getElementById("historyDeleteSelected");
const historyError = document.getElementById("historyError");
const historyList = document.getElementById("historyList");
const historyLoadMore = document.getElementById("historyLoadMore");

const DEFAULT_ACCENT = "#4f8cff";
const DEFAULT_GLASS_OPACITY = 55;
const RESPONSE_MODE_STORAGE_KEY = "veyro-response-mode";
const RESPONSE_MODES = Object.freeze({
    fast: "Fast",
    normal: "Normal",
    smart: "Smart",
});
const DEFAULT_USER_PREFERENCES = Object.freeze({
    send_with_enter: true,
    confirm_chat_delete: true,
    auto_scroll_latest: true,
    think_enabled: false,
    deep_research_enabled: false,
    text_size: "default",
    icon_size: "default",
});
const INTERFACE_SIZE_VALUES = Object.freeze(["small", "default", "large"]);
const VIEWPORT_DEBUG_ENABLED = new URLSearchParams(window.location.search).get("viewportDebug") === "1";
const ACCENT_PRESETS = [
    "#4f8cff",
    "#16a085",
    "#d9903d",
    "#cf6475",
    "#718096"
];

let voiceMode = false;
let responseMode = "normal";
let activeConversationId = null;
let editResendMode = false;
let activeMessageActionMenu = null;
let activeNativeTextSelection = null;
let activeMobileLongPressCancel = null;
let sendSuccessResetTimer = null;
let userPreferences = { ...DEFAULT_USER_PREFERENCES };
const savingSettings = new Set();
let currentSubscriptionState = null;
let pendingSubscriptionPlanCode = null;
let subscriptionChangeInFlight = false;
let activeSubscriptionLimitHit = null;
let pendingSubscriptionLimitDialog = null;
let currentProfile = null;
let profileSaveInFlight = false;
let historyItems = [];
let historyNextCursor = null;
let historySelectionMode = false;
let historyLoading = false;
const selectedHistoryConversationIds = new Set();
let historyPreviousFocus = null;
let skillsPanelPreviousFocus = null;
let skillsPanelTrigger = null;
let skillsPanelAnchorRect = null;
let skillsPanelPositionFrame = null;
let researchProgressTimer = null;
let activeHistoryRowMenuClose = null;
let subscriptionLimitPreviousFocus = null;
let lastSubscriptionLimitDialogKey = null;
let lastSubscriptionLimitDialogAt = 0;
let subscriptionLimitNoticeTimer = null;
let chatWasNearLatest = true;
let jumpToLatestUpdateFrame = null;
// This is composer-only state. It is never restored between conversations.
let composerSelectedContext = null;
let activeAskVeyroSelection = null;
let askVeyroSelectionAction = null;
let isActivatingAskVeyroSelection = false;
let promptGenerationInFlight = false;
let generatedPromptUndo = null;
const regeneratingAssistantMessages = new Map();

const MAX_SELECTED_CONTEXT_CHARS = 4000;
const CHAT_LATEST_THRESHOLD_PX = 160;

// Device-local wellbeing timing only. These values deliberately do not share
// subscription, entitlement, payment, rate-limit, or server-side state.
const BREAK_REMINDER_THRESHOLD_MS = 8 * 60 * 60 * 1000;
const IDLE_THRESHOLD_MS = 5 * 60 * 1000;
const SESSION_BREAK_RESET_MS = 15 * 60 * 1000;
const BREAK_REMINDER_COOLDOWN_MS = 2 * 60 * 60 * 1000;
const BREAK_REMINDER_TICK_MS = 25 * 1000;
const BREAK_REMINDER_COMPOSER_SETTLE_MS = 1500;
const WELLBEING_SESSION_STORAGE_KEY = "veyro-wellbeing-continuous-session-v1";

let wellbeingState = null;
let wellbeingReminderPending = false;
let wellbeingReminderPreviousFocus = null;
let wellbeingSessionClearedForLogout = false;
let lastComposerInteractionAt = 0;

function wellbeingNumber(value, fallback = 0) {
    const parsed = Number(value);
    return Number.isFinite(parsed) && parsed >= 0 ? parsed : fallback;
}

function createWellbeingState(now = Date.now(), visible = document.visibilityState === "visible") {
    return {
        continuousActiveMs: 0,
        lastActivityAt: 0,
        lastObservedAt: now,
        lastVisibleAt: visible ? now : 0,
        wasVisible: Boolean(visible),
        inactiveSinceAt: now,
        lastReminderAt: 0,
        lastReminderActiveMs: 0,
    };
}

function normaliseWellbeingState(candidate, now, visible) {
    if (!candidate || typeof candidate !== "object") {
        return createWellbeingState(now, visible);
    }
    return {
        continuousActiveMs: wellbeingNumber(candidate.continuousActiveMs),
        lastActivityAt: wellbeingNumber(candidate.lastActivityAt),
        lastObservedAt: wellbeingNumber(candidate.lastObservedAt, now),
        lastVisibleAt: wellbeingNumber(candidate.lastVisibleAt),
        wasVisible: candidate.wasVisible === true,
        inactiveSinceAt: wellbeingNumber(candidate.inactiveSinceAt),
        lastReminderAt: wellbeingNumber(candidate.lastReminderAt),
        lastReminderActiveMs: wellbeingNumber(candidate.lastReminderActiveMs),
    };
}

// Deterministic state accounting: only a visible interval following meaningful
// activity is accumulated, and idle/hidden time is always excluded.
function advanceWellbeingState(state, now, visible) {
    const next = normaliseWellbeingState(state, now, visible);
    const observedAt = Math.min(now, next.lastObservedAt || now);
    const activeUntil = next.lastActivityAt + IDLE_THRESHOLD_MS;

    if (next.wasVisible && observedAt < activeUntil) {
        next.continuousActiveMs += Math.max(0, Math.min(now, activeUntil) - observedAt);
    }

    const currentlyActive = Boolean(visible) && now < activeUntil;
    if (currentlyActive) {
        next.inactiveSinceAt = 0;
        next.lastVisibleAt = now;
    } else if (!next.inactiveSinceAt) {
        next.inactiveSinceAt = !visible && next.wasVisible
            ? now
            : Math.min(now, activeUntil || now);
    }

    next.lastObservedAt = now;
    next.wasVisible = Boolean(visible);
    if (visible) next.lastVisibleAt = now;

    if (
        next.inactiveSinceAt &&
        now - next.inactiveSinceAt >= SESSION_BREAK_RESET_MS
    ) {
        return createWellbeingState(now, visible);
    }
    return next;
}

function restoreWellbeingState(now = Date.now(), visible = document.visibilityState === "visible") {
    let stored = null;
    try {
        stored = JSON.parse(localStorage.getItem(WELLBEING_SESSION_STORAGE_KEY) || "null");
    } catch (error) {
        stored = null;
    }
    const restored = normaliseWellbeingState(stored, now, visible);
    const gapStartedAt = restored.inactiveSinceAt || restored.lastObservedAt;
    // A reload cannot prove that the intervening time was active. It adds no
    // time, and a genuine away gap resets the continuous session.
    if (!stored || now - gapStartedAt >= SESSION_BREAK_RESET_MS) {
        return createWellbeingState(now, visible);
    }
    restored.lastObservedAt = now;
    restored.wasVisible = Boolean(visible);
    restored.lastVisibleAt = visible ? now : restored.lastVisibleAt;
    if (!visible && !restored.inactiveSinceAt) restored.inactiveSinceAt = now;
    return restored;
}

function persistWellbeingState() {
    try {
        if (wellbeingSessionClearedForLogout) {
            localStorage.removeItem(WELLBEING_SESSION_STORAGE_KEY);
        } else if (wellbeingState) {
            localStorage.setItem(WELLBEING_SESSION_STORAGE_KEY, JSON.stringify(wellbeingState));
        }
    } catch (error) {
        // Local storage is optional; the reminder still works in this page.
    }
}

function clearWellbeingSessionForLogout() {
    wellbeingSessionClearedForLogout = true;
    wellbeingState = createWellbeingState(Date.now(), false);
    wellbeingReminderPending = false;
    try {
        localStorage.removeItem(WELLBEING_SESSION_STORAGE_KEY);
    } catch (error) {
        // Navigation to logout must never be blocked by unavailable storage.
    }
}

function wellbeingReminderIsDue(state = wellbeingState) {
    if (!state || state.continuousActiveMs < BREAK_REMINDER_THRESHOLD_MS) {
        return false;
    }
    return !state.lastReminderActiveMs ||
        state.continuousActiveMs - state.lastReminderActiveMs >= BREAK_REMINDER_COOLDOWN_MS;
}

function isAnotherVeyroModalOpen() {
    if (activeResponseDialog) return true;
    return Array.from(document.querySelectorAll('[role="dialog"], [role="alertdialog"]')).some(function (dialog) {
        return dialog !== breakReminderDialog && !dialog.hidden && dialog.getClientRects().length > 0;
    });
}

function composerInteractionIsSettled(now = Date.now()) {
    return now - lastComposerInteractionAt >= BREAK_REMINDER_COMPOSER_SETTLE_MS;
}

function requestBreakReminderPresentation() {
    if (!wellbeingReminderPending || !wellbeingReminderIsDue() || !breakReminderDialog) {
        return;
    }
    if (isAnotherVeyroModalOpen() || !composerInteractionIsSettled()) {
        return;
    }
    wellbeingReminderPending = false;
    wellbeingReminderPreviousFocus = document.activeElement;
    breakReminderDialog.hidden = false;
    window.requestAnimationFrame(function () { breakReminderContinue?.focus(); });
}

function scheduleBreakReminderPresentation() {
    // A close can be part of opening another Veyro panel. Deferring one task
    // lets that destination panel claim the modal layer before we decide. An
    // authoritative subscription limit takes precedence over wellbeing advice.
    window.setTimeout(function () {
        requestSubscriptionLimitDialogPresentation();
        requestBreakReminderPresentation();
    }, 0);
}

function recordWellbeingActivity(now = Date.now()) {
    if (wellbeingSessionClearedForLogout || document.visibilityState !== "visible") return;
    wellbeingState = advanceWellbeingState(wellbeingState, now, true);
    wellbeingState.lastActivityAt = now;
    wellbeingState.lastObservedAt = now;
    wellbeingState.lastVisibleAt = now;
    wellbeingState.wasVisible = true;
    wellbeingState.inactiveSinceAt = 0;
    if (wellbeingReminderIsDue()) wellbeingReminderPending = true;
    persistWellbeingState();
    requestBreakReminderPresentation();
}

function tickWellbeingReminder(now = Date.now()) {
    if (wellbeingSessionClearedForLogout) return;
    wellbeingState = advanceWellbeingState(
        wellbeingState,
        now,
        document.visibilityState === "visible"
    );
    if (wellbeingReminderIsDue()) wellbeingReminderPending = true;
    persistWellbeingState();
    requestBreakReminderPresentation();
}

function dismissBreakReminder() {
    if (!breakReminderDialog || breakReminderDialog.hidden) return;
    const now = Date.now();
    wellbeingState = advanceWellbeingState(
        wellbeingState,
        now,
        document.visibilityState === "visible"
    );
    wellbeingState.lastReminderAt = now;
    wellbeingState.lastReminderActiveMs = wellbeingState.continuousActiveMs;
    wellbeingReminderPending = false;
    breakReminderDialog.hidden = true;
    persistWellbeingState();
    if (wellbeingReminderPreviousFocus && wellbeingReminderPreviousFocus.isConnected) {
        wellbeingReminderPreviousFocus.focus();
    }
    wellbeingReminderPreviousFocus = null;
    scheduleBreakReminderPresentation();
}

function initialiseWellbeingReminder() {
    wellbeingState = restoreWellbeingState();
    document.addEventListener("visibilitychange", function () {
        tickWellbeingReminder();
    });
    ["pointerdown", "keydown", "touchstart", "scroll"].forEach(function (eventName) {
        document.addEventListener(eventName, function (event) {
            if (eventName === "keydown" && event.target === input) {
                lastComposerInteractionAt = Date.now();
            }
            recordWellbeingActivity();
        }, { passive: eventName !== "keydown" });
    });
    if (input) {
        input.addEventListener("focus", function () { lastComposerInteractionAt = Date.now(); });
        input.addEventListener("input", function () { lastComposerInteractionAt = Date.now(); });
    }
    [breakReminderClose, breakReminderTakeBreak, breakReminderContinue].forEach(function (button) {
        button?.addEventListener("click", dismissBreakReminder);
    });
    document.addEventListener("keydown", function (event) {
        if (event.key === "Escape" && breakReminderDialog && !breakReminderDialog.hidden) {
            event.preventDefault();
            dismissBreakReminder();
            return;
        }
        if (event.key === "Tab" && breakReminderDialog && !breakReminderDialog.hidden) {
            trapDialogFocus(breakReminderDialog, event);
        }
    });
    document.addEventListener("click", function (event) {
        const logoutLink = event.target.closest('a[href="/logout"]');
        if (logoutLink) clearWellbeingSessionForLogout();
    });
    window.addEventListener("pagehide", persistWellbeingState);
    window.setInterval(tickWellbeingReminder, BREAK_REMINDER_TICK_MS);
    tickWellbeingReminder();
}

function selectedContextPreviewText(text) {
    return String(text || "").replace(/\s+/g, " ").trim();
}

function renderSelectedContextChip() {
    if (!selectedContextChip || !selectedContextPreview) {
        return;
    }
    const preview = selectedContextPreviewText(composerSelectedContext?.text);
    if (!preview) {
        composerSelectedContext = null;
        selectedContextPreview.textContent = "";
        selectedContextChip.hidden = true;
        return;
    }
    selectedContextPreview.textContent = `“${preview}”`;
    selectedContextChip.hidden = false;
}

function clearSelectedContext() {
    composerSelectedContext = null;
    if (window.getSelection) {
        window.getSelection().removeAllRanges();
    }
    renderSelectedContextChip();
}

function attachSelectedContext(context) {
    if (!context || !Number.isInteger(Number(context.message_id)) || !String(context.text || "").trim()) {
        return;
    }
    composerSelectedContext = {
        message_id: Number(context.message_id),
        text: String(context.text).trim(),
        conversation_id: Number(context.conversation_id || activeConversationId),
    };
    renderSelectedContextChip();
}

if (removeSelectedContext) {
    removeSelectedContext.addEventListener("click", function () {
        clearSelectedContext();
        if (input) input.focus();
    });
}

// Preserve the state/DOM invariant even if this template is embedded or the
// browser restores an earlier DOM snapshot: null context means no chip.
renderSelectedContextChip();

function isValidHexColor(value) {
    return /^#[0-9a-f]{6}$/i.test(value || "");
}

function hexToRgb(hex) {
    return {
        red: parseInt(hex.slice(1, 3), 16),
        green: parseInt(hex.slice(3, 5), 16),
        blue: parseInt(hex.slice(5, 7), 16)
    };
}

function getAccentHover(hex) {
    const rgb = hexToRgb(hex);
    return "#" + [rgb.red, rgb.green, rgb.blue]
        .map(value => Math.max(0, Math.round(value * 0.84)).toString(16).padStart(2, "0"))
        .join("");
}

function applyGlassOpacity(value, persist = true) {
    const parsed = Number.parseInt(value, 10);
    const opacity = Number.isFinite(parsed)
        ? Math.min(80, Math.max(0, parsed))
        : DEFAULT_GLASS_OPACITY;
    const root = document.documentElement;

    root.style.setProperty("--glass-opacity", String(opacity / 100));
    root.style.setProperty("--glass-alpha", String(1 - opacity / 100));

    if (persist) {
        localStorage.setItem("veyro-glass-opacity", String(opacity));
    }

    if (glassTransparency) {
        glassTransparency.value = String(opacity);
        glassTransparency.setAttribute("aria-valuenow", String(opacity));
    }

    if (glassTransparencyValue) {
        glassTransparencyValue.textContent = `${opacity}%`;
    }
}

function updateGlassControls(theme) {
    const transparencyAvailable = theme === "dark" || theme === "glass";

    if (glassTransparencySection) {
        glassTransparencySection.hidden = !transparencyAvailable;
    }

    if (glassTransparency) {
        glassTransparency.disabled = !transparencyAvailable;
    }
}

function applyTheme(theme, persist = true) {
    closeMessageActionMenu();
    const nextTheme = ["light", "glass"].includes(theme)
        ? theme
        : "dark";

    document.documentElement.dataset.theme = nextTheme;

    if (persist) {
        localStorage.setItem("veyro-theme", nextTheme);
    }

    if (themeToggle) {
        const icon = themeToggle.querySelector("i");
        const nextLabel = nextTheme === "dark"
            ? "Switch to light theme"
            : "Switch to dark theme";

        if (icon) {
            icon.className = nextTheme === "dark"
                ? "fa-regular fa-sun"
                : "fa-regular fa-moon";
            icon.setAttribute("aria-hidden", "true");
        }

        themeToggle.title = nextLabel;
        themeToggle.setAttribute("aria-label", nextLabel);
    }

    document.querySelectorAll("[data-theme-choice]").forEach(function (button) {
        const selected = button.dataset.themeChoice === nextTheme;
        button.classList.toggle("active", selected);
        button.setAttribute("aria-pressed", String(selected));
    });

    updateGlassControls(nextTheme);
}

function applyAccent(color, persist = true) {
    const accent = isValidHexColor(color) ? color.toLowerCase() : DEFAULT_ACCENT;
    const root = document.documentElement;
    const rgb = hexToRgb(accent);

    root.style.setProperty("--accent-color", accent);
    root.style.setProperty("--accent-hover", getAccentHover(accent));
    root.style.setProperty(
        "--accent-soft",
        `rgba(${rgb.red}, ${rgb.green}, ${rgb.blue}, 0.16)`
    );

    if (persist) {
        localStorage.setItem("veyro-accent", accent);
    }

    if (accentColorPicker) {
        accentColorPicker.value = accent;
    }

    if (accentPickerValue) {
        accentPickerValue.textContent = accent.toUpperCase();
    }

    document.querySelectorAll("[data-accent]").forEach(function (button) {
        const selected = button.dataset.accent.toLowerCase() === accent;
        button.classList.toggle("active", selected);
        button.setAttribute("aria-pressed", String(selected));
    });
}

function closeAppearancePanel() {
    if (!appearancePanel) {
        return;
    }

    appearancePanel.hidden = true;

    if (appearanceBtn) {
        appearanceBtn.setAttribute("aria-expanded", "false");
    }
    scheduleBreakReminderPresentation();
}

function openAppearancePanel() {
    if (!appearancePanel) {
        return;
    }

    applyTheme(document.documentElement.dataset.theme, false);
    applyAccent(localStorage.getItem("veyro-accent") || DEFAULT_ACCENT, false);
    applyGlassOpacity(
        localStorage.getItem("veyro-glass-opacity") || DEFAULT_GLASS_OPACITY,
        false
    );
    appearancePanel.hidden = false;

    if (appearanceBtn) {
        appearanceBtn.setAttribute("aria-expanded", "true");
    }

    requestAnimationFrame(function () {
        if (appearanceClose) {
            appearanceClose.focus();
        }
    });
}

applyTheme(document.documentElement.dataset.theme, false);
applyAccent(localStorage.getItem("veyro-accent") || DEFAULT_ACCENT, false);
applyGlassOpacity(
    localStorage.getItem("veyro-glass-opacity") || DEFAULT_GLASS_OPACITY,
    false
);

// Apply server-owned behavior preferences for this session even when the
// Settings panel is never opened.
loadUserPreferences();
// One shared, server-authoritative subscription response drives every plan UI.
loadSubscriptionState();

if (themeToggle) {
    themeToggle.addEventListener("click", function () {
        const current = document.documentElement.dataset.theme;
        applyTheme(current === "dark" ? "light" : "dark");
    });
}

if (appearanceBtn) {
    appearanceBtn.addEventListener("click", function (event) {
        event.stopPropagation();

        if (appearancePanel && !appearancePanel.hidden) {
            closeAppearancePanel();
        } else {
            openAppearancePanel();
        }
    });
}

if (appearanceClose) {
    appearanceClose.addEventListener("click", closeAppearancePanel);
}

if (settingsBtn) {
    settingsBtn.addEventListener("click", function () {
        if (settingsPanel && !settingsPanel.hidden) {
            closeSettingsPanel();
        } else {
            openSettingsPanel();
        }
    });
}

if (settingsClose) {
    settingsClose.addEventListener("click", closeSettingsPanel);
}

if (subscriptionButton) {
    subscriptionButton.addEventListener("click", function () {
        if (subscriptionPanel && !subscriptionPanel.hidden) {
            closeSubscriptionPanel();
        } else {
            openSubscriptionPanel();
        }
    });
}

if (subscriptionClose) {
    subscriptionClose.addEventListener("click", closeSubscriptionPanel);
}

if (openSubscriptionFromSettings) {
    openSubscriptionFromSettings.addEventListener("click", openSubscriptionPanel);
}

if (openSubscriptionFromAccount) {
    openSubscriptionFromAccount.addEventListener("click", openSubscriptionPanel);
}

if (subscriptionConfirmCancel) {
    subscriptionConfirmCancel.addEventListener("click", closeSubscriptionConfirmation);
}

if (subscriptionConfirmAction) {
    subscriptionConfirmAction.addEventListener("click", saveSubscriptionSelection);
}

if (accountProfileBtn) {
    accountProfileBtn.addEventListener("click", function () {
        openSettingsPanel("account");
    });
}

if (profileDisplayNameForm) {
    profileDisplayNameForm.addEventListener("submit", saveUserProfile);
}

if (openAppearanceFromSettings) {
    openAppearanceFromSettings.addEventListener("click", function () {
        closeSettingsPanel();
        openAppearancePanel();
    });
}

document.querySelectorAll("[data-setting]").forEach(function (control) {
    control.addEventListener("change", function () {
        saveUserPreference(control.dataset.setting, control.checked, control);
    });
});

document.querySelectorAll("[data-size-setting]").forEach(function (control) {
    control.addEventListener("click", function () {
        const key = control.dataset.sizeSetting;
        const value = control.dataset.sizeValue;
        if (!INTERFACE_SIZE_VALUES.includes(value) || savingSettings.has(key)) return;
        saveUserPreference(key, value, control);
    });
});

document.querySelectorAll("[data-theme-choice]").forEach(function (button) {
    button.addEventListener("click", function () {
        applyTheme(button.dataset.themeChoice);
    });
});

document.querySelectorAll("[data-accent]").forEach(function (button) {
    button.style.setProperty("--swatch-color", button.dataset.accent);
    button.addEventListener("click", function () {
        applyAccent(button.dataset.accent);
    });
});

if (accentColorPicker) {
    accentColorPicker.addEventListener("input", function () {
        applyAccent(accentColorPicker.value);
    });
}

if (glassTransparency) {
    glassTransparency.addEventListener("input", function () {
        applyGlassOpacity(glassTransparency.value);
    });
}

if (resetAppearance) {
    resetAppearance.addEventListener("click", async function () {
        applyTheme("dark");
        applyAccent(DEFAULT_ACCENT);
        applyGlassOpacity(DEFAULT_GLASS_OPACITY);
        await Promise.all([
            saveUserPreference("text_size", "default"),
            saveUserPreference("icon_size", "default"),
        ]);
    });
}

document.addEventListener("click", function (event) {
    if (
        appearancePanel &&
        !appearancePanel.hidden &&
        !appearancePanel.contains(event.target) &&
        !appearanceBtn?.contains(event.target)
    ) {
        closeAppearancePanel();
    }
    if (
        settingsPanel &&
        !settingsPanel.hidden &&
        !settingsPanel.contains(event.target) &&
        !settingsBtn?.contains(event.target)
    ) {
        closeSettingsPanel();
    }
    if (subscriptionPanel && !subscriptionPanel.hidden && event.target === subscriptionPanel) {
        closeSubscriptionPanel();
    }
    if (
        subscriptionConfirmDialog &&
        !subscriptionConfirmDialog.hidden &&
        event.target === subscriptionConfirmDialog
    ) {
        closeSubscriptionConfirmation();
    }
});

document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
        closeAppearancePanel();
        closeSettingsPanel();
        if (subscriptionConfirmDialog && !subscriptionConfirmDialog.hidden) {
            closeSubscriptionConfirmation();
        } else {
            closeSubscriptionPanel();
        }
    }
});

if (recentChats && !recentChats._veyroActionButtonBound) {
    recentChats._veyroActionButtonBound = true;

    recentChats.addEventListener("click", function (event) {
        const actionButton = event.target.closest(".recent-chat-actions");

        if (!actionButton || window.innerWidth <= 768) {
            return;
        }

        const chatButton = actionButton.closest(".recent-chat");

        if (!chatButton || !chatButton._veyroChatItem) {
            return;
        }

        event.preventDefault();
        event.stopPropagation();
        showChatActionMenu(chatButton._veyroChatItem, chatButton, true);
    });
}
// ======================================================
// VEYRO HAPTIC FEEDBACK
// ======================================================

function veyroVibrate(pattern) {

    try {

        if (
            typeof navigator === "undefined" ||
            typeof navigator.vibrate !== "function"
        ) {
            return;
        }

        navigator.vibrate(pattern);

    } catch (error) {

        // Haptic feedback is optional.
        // Never let vibration break the UI.
        console.debug(
            "Veyro haptic unavailable:",
            error
        );

    }

}

const MAX_IMAGE_UPLOAD_BYTES = 10 * 1024 * 1024;
const MAX_TOTAL_ATTACHMENT_BYTES = 20 * 1024 * 1024;
const MAX_ATTACHMENTS_PER_MESSAGE = 4;
const EMPTY_DOCUMENT_MESSAGE =
    "This document is empty or not downloaded. Download it in Files and select it again.";
const ALLOWED_IMAGE_TYPES = {
    "image/jpeg": true,
    "image/jpg": true,
    "image/png": true,
    "image/webp": true,
    "image/gif": true
};
const ALLOWED_IMAGE_EXTENSIONS = new Set([".jpg", ".jpeg", ".png", ".webp", ".gif"]);
const ALLOWED_DOCUMENT_EXTENSIONS = new Set([".pdf", ".docx", ".txt"]);

function isAllowedImageFile(file) {
    if (!file) {
        return false;
    }
    if (file.type && ALLOWED_IMAGE_TYPES[file.type]) {
        return true;
    }
    const name = (file.name || "").toLowerCase();
    return (
        name.endsWith(".jpg") ||
        name.endsWith(".jpeg") ||
        name.endsWith(".png") ||
        name.endsWith(".webp") ||
        name.endsWith(".gif")
    );
}

const imageLightbox = document.getElementById("imageLightbox");
const lightboxImg = document.getElementById("lightboxImg");

function openImageLightbox(src) {
    if (!imageLightbox || !lightboxImg || !src) {
        return;
    }
    lightboxImg.src = src;
    imageLightbox.hidden = false;
    imageLightbox.classList.add("open");
}

function closeImageLightbox() {
    if (!imageLightbox || !lightboxImg) {
        return;
    }
    imageLightbox.classList.remove("open");
    imageLightbox.hidden = true;
    lightboxImg.src = "";
}

if (imageLightbox) {
    imageLightbox.addEventListener("click", function () {
        closeImageLightbox();
    });
}

document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
        closeImageLightbox();
    }
});

// ======================================================
// SIDEBAR
// ======================================================

const mobileMenuBtn =
    document.getElementById("mobileMenuBtn");




// ======================================================
// MOBILE MENU BUTTON
// ======================================================

// ======================================================
// RESET CHAT SWIPE STATES
// ======================================================

let activeSwipeChat = null;

function resetChatSwipeStates() {

    document
        .querySelectorAll(".recent-chat-content")
        .forEach(function (content) {

            content.style.transform =
                "translate3d(0, 0, 0)";

        });

    document
        .querySelectorAll(".recent-chat-delete")
        .forEach(function (button) {

            button.style.opacity = "0";
            button.style.pointerEvents = "none";

        });

    activeSwipeChat = null;

}

document.addEventListener("touchstart", function (event) {

    if (!event.target.closest(".recent-chat")) {
        resetChatSwipeStates();
    }

}, { passive: true });
// ======================================================
// MOBILE SIDEBAR CONTROL
// ======================================================

const sidebarOverlay =
    document.getElementById("sidebarOverlay");

const MOBILE_SIDEBAR_SWIPE_CLOSE_THRESHOLD_PX = 64;
let mobileSidebarSwipeStart = null;

function isMobileSidebarLayout() {
    return window.innerWidth <= 768;
}

function setMobileSidebarOpen(isOpen) {
    const open = Boolean(isOpen) && isMobileSidebarLayout();

    if (sidebar) {
        sidebar.classList.toggle("mobile-open", open);
    }

    if (sidebarOverlay) {
        sidebarOverlay.classList.toggle("active", open);
    }

    document.documentElement.classList.toggle("mobile-sidebar-open", open);

    if (mobileMenuBtn) {
        mobileMenuBtn.setAttribute("aria-expanded", String(open));
        mobileMenuBtn.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    }
}

function openMobileSidebar() {
    if (!sidebar || !isMobileSidebarLayout()) {
        return;
    }

    closeMessageActionMenu();
    resetChatSwipeStates();
    setMobileSidebarOpen(true);

    if (input) {
        input.blur();
    }
}

function closeMobileSidebar() {
    closeMessageActionMenu();
    setMobileSidebarOpen(false);
    resetChatSwipeStates();
}

function shouldCloseMobileSidebarFromSwipe(start, end) {
    if (!start || !end) {
        return false;
    }

    const deltaX = start.x - end.x;
    const deltaY = start.y - end.y;
    return deltaX > MOBILE_SIDEBAR_SWIPE_CLOSE_THRESHOLD_PX
        && deltaX > Math.abs(deltaY);
}

if (sidebar) {
    sidebar.addEventListener("touchstart", function (event) {
        if (
            !isMobileSidebarLayout()
            || !sidebar.classList.contains("mobile-open")
            || event.touches.length !== 1
        ) {
            mobileSidebarSwipeStart = null;
            return;
        }

        const touch = event.touches[0];
        mobileSidebarSwipeStart = { x: touch.clientX, y: touch.clientY };
    }, { passive: true });

    sidebar.addEventListener("touchend", function (event) {
        const touch = event.changedTouches[0];
        const swipeStart = mobileSidebarSwipeStart;
        mobileSidebarSwipeStart = null;

        if (touch && shouldCloseMobileSidebarFromSwipe(swipeStart, {
            x: touch.clientX,
            y: touch.clientY,
        })) {
            closeMobileSidebar();
        }
    }, { passive: true });

    sidebar.addEventListener("touchcancel", function () {
        mobileSidebarSwipeStart = null;
    }, { passive: true });
}



// ======================================================
// MOBILE MENU BUTTON
// ======================================================

if (mobileMenuBtn && sidebar) {

    mobileMenuBtn.onclick = (event) => {

        event.stopPropagation();
        if (sidebar.classList.contains("mobile-open")) {
            closeMobileSidebar();
            return;
        }

        openMobileSidebar();
    };

}


// ======================================================
// DESKTOP SIDEBAR STATE
// ======================================================

function updateDesktopSidebar() {

    if (!sidebar || window.innerWidth <= 768) {
        return;
    }

    const isCollapsed =
        sidebar.classList.contains("collapsed");

    const searchBtn =
        document.getElementById("searchToggle");

    const sidebarBrand =
        document.getElementById("sidebarBrand");

    const pageTitle =
        document.querySelector(".page-title");

    if (isCollapsed) {

        // SIDEBAR CLOSED
        if (searchBtn) {
            searchBtn.style.display = "none";
        }

        if (sidebarBrand) {
            sidebarBrand.style.display = "none";
        }

        if (pageTitle) {
            pageTitle.style.display = "block";
        }

    } else {

        // SIDEBAR OPEN
        if (searchBtn) {
            searchBtn.style.display = "flex";
        }

        if (sidebarBrand) {
            sidebarBrand.style.display = "block";
        }

        if (pageTitle) {
            pageTitle.style.display = "none";
        }
    }
}


if (sidebarToggle && sidebar) {

    sidebarToggle.onclick = function (event) {

        event.preventDefault();
        event.stopPropagation();

        if (window.innerWidth <= 768) {

            closeMobileSidebar();
            return;

        }

        sidebar.classList.toggle("collapsed");

        updateDesktopSidebar();
    };
}


// First load
updateDesktopSidebar();
setMobileSidebarOpen(Boolean(sidebar && sidebar.classList.contains("mobile-open")));


// Window resize
window.addEventListener("resize", function () {

    if (window.innerWidth > 768) {
        closeMobileSidebar();
        updateDesktopSidebar();
    }

});


// ======================================================
// CLICK OUTSIDE SIDEBAR
// ======================================================

document.addEventListener("click", (event) => {

    if (!isMobileSidebarLayout() || !sidebar) {
        return;
    }

    if (!sidebar.classList.contains("mobile-open")) {
        return;
    }

    if (
        sidebar.contains(event.target) ||
        (
            mobileMenuBtn &&
            mobileMenuBtn.contains(event.target)
        )
    ) {
        return;
    }

    closeMobileSidebar();

});

// ======================================================
// WELCOME
// ======================================================

function hideWelcome() {

    const welcome = document.getElementById("welcomeScreen");

    if (welcome) {

        welcome.remove();

    }

}

// ======================================================
// EVENTS
// ======================================================

if (sendBtn) {

    sendBtn.onclick = handleSendButtonClick;

    // Touch/pen activation owns its send before moving the composer. Safari
    // can otherwise lose the later click when a keyboard dismissal changes
    // the button's physical position during the same gesture.
    if (window.PointerEvent) {
        sendBtn.addEventListener("pointerdown", handleSendButtonPointerDown, {
            passive: false,
        });
    } else {
        sendBtn.addEventListener("touchstart", handleSendButtonPointerDown, {
            passive: false,
        });
    }

}

if (input) {

    input.addEventListener("focus", closeMessageActionMenu);

    input.addEventListener("keydown", function (e) {
        if (
            e.key === "Enter"
            && !e.shiftKey
            && !e.isComposing
            && userPreferences.send_with_enter
        ) {

            e.preventDefault();

            sendMessage();

        }

    });

    input.addEventListener("input", function () {

        closeMessageActionMenu();
        this.style.height = "auto";

        this.style.height = this.scrollHeight + "px";
        updateGeneratePromptAvailability();

    });

}

if (generatePromptBtn) {
    generatePromptBtn.addEventListener("click", generatePromptFromComposer);
    updateGeneratePromptAvailability();
}


// ======================================================
// ATTACH BUTTON
// ======================================================

if (attachBtn && attachMenu) {

    attachBtn.onclick = function (e) {

        e.stopPropagation();
        closeMessageActionMenu();

        attachMenu.classList.toggle("show");

    };

}
// ======================================================
// ATTACH IMAGE
// ======================================================

if (attachImage && imageInput) {

    attachImage.onclick = function () {

        closeMessageActionMenu();
        imageInput.click();

        attachMenu.classList.remove("show");
        

    };

}
// ======================================================
// ATTACH DOCUMENT
// ======================================================

if (attachDocument && documentInput) {

    attachDocument.onclick = function () {

        closeMessageActionMenu();
        documentInput.click();

        attachMenu.classList.remove("show");

    };

}
// ======================================================
// CAMERA
// ======================================================

if (attachCamera && cameraInput) {

    attachCamera.onclick = function () {

        closeMessageActionMenu();
        cameraInput.click();

        attachMenu.classList.remove("show");

    };

}
let composerAttachments = [];
let nextAttachmentId = 1;

function attachmentExtension(file) {
    const name = (file && file.name ? file.name : "").toLowerCase();
    const dot = name.lastIndexOf(".");
    return dot >= 0 ? name.slice(dot) : "";
}

function attachmentKind(file) {
    // iPhone Safari may provide an empty MIME string for Files selections.
    // Extension is only a frontend hint; the backend performs signature checks.
    const extension = attachmentExtension(file);
    if (ALLOWED_IMAGE_EXTENSIONS.has(extension)) {
        return "image";
    }
    if (ALLOWED_DOCUMENT_EXTENSIONS.has(extension)) {
        return "document";
    }
    return null;
}

function unsupportedAttachmentMessage(file) {
    const extension = attachmentExtension(file);
    if (extension === ".heic" || extension === ".heif") {
        return "HEIC and HEIF images are not supported yet. Please choose JPG, PNG, WEBP, or GIF.";
    }
    return "Unsupported file type. Use JPG, JPEG, PNG, WEBP, GIF, PDF, DOCX, or TXT.";
}

function formatAttachmentSize(bytes) {
    if (!Number.isFinite(bytes) || bytes < 1024) {
        return `${Math.max(0, Number(bytes) || 0)} B`;
    }
    const units = ["KB", "MB", "GB"];
    let value = bytes / 1024;
    let unit = 0;
    while (value >= 1024 && unit < units.length - 1) {
        value /= 1024;
        unit += 1;
    }
    return `${value >= 10 ? value.toFixed(0) : value.toFixed(1)} ${units[unit]}`;
}

function showAttachmentError(message) {
    if (!attachmentError) {
        return;
    }
    attachmentError.textContent = message || "";
    attachmentError.hidden = !message;
}

const PROMPT_GENERATION_TRIVIAL_INPUTS = new Set([
    "hello", "hi", "hey", "hi bro", "hello bro", "ok", "okay", "yes", "no",
    "thanks", "thank you", "thx", "bye", "good morning", "good night",
    "how are you", "kya haal hai", "kaise ho", "bye bhai", "ok thanks",
    "theek hai", "haan", "nahi",
]);

function normalisePromptGenerationInput(value) {
    return String(value || "")
        .replace(/[\u0000-\u001f\u007f]/g, " ")
        .replace(/\s+/g, " ")
        .trim();
}

function promptGenerationInputIsUseful(value) {
    const text = normalisePromptGenerationInput(value);
    const casualKey = text.toLocaleLowerCase().replace(/[^\p{L}\p{N}\s]/gu, "").trim();
    const words = text.match(/[\p{L}\p{N}]+/gu) || [];
    return text.length >= 12 && words.length >= 3 && !PROMPT_GENERATION_TRIVIAL_INPUTS.has(casualKey);
}

function setPromptGenerationHint(message = "", state = "") {
    if (!promptGenerationHint) return;
    promptGenerationHint.replaceChildren();
    if (message) promptGenerationHint.append(document.createTextNode(message));
    promptGenerationHint.hidden = !message;
    if (state) promptGenerationHint.dataset.state = state;
    else delete promptGenerationHint.dataset.state;
}

function updateGeneratePromptAvailability() {
    if (!generatePromptBtn || promptGenerationInFlight) return;
    const value = input?.value || "";
    const useful = promptGenerationInputIsUseful(value);
    if (promptGenerationUtility) promptGenerationUtility.hidden = !useful;
    generatePromptBtn.disabled = !useful;
    generatePromptBtn.setAttribute("aria-disabled", String(!useful));
    if (!useful) {
        clearGeneratedPromptUndo();
        setPromptGenerationHint("");
    }
}

function clearGeneratedPromptUndo({ hideHint = false } = {}) {
    generatedPromptUndo = null;
    if (hideHint && promptGenerationHint?.dataset.state === "success") {
        setPromptGenerationHint("");
    }
}

function currentPromptGenerationMode() {
    if (typeof isMediaComposerMode === "function" && isMediaComposerMode()) return composerMode;
    if (userPreferences.deep_research_enabled) return "deep_research";
    return userPreferences.think_enabled || responseMode === "smart" ? "think" : "chat";
}

function showPromptGenerationUndo(original, generated) {
    generatedPromptUndo = { original, generated };
    if (!promptGenerationHint) return;
    promptGenerationHint.replaceChildren(document.createTextNode("Prompt generated. "));
    const undo = document.createElement("button");
    undo.type = "button";
    undo.textContent = "Undo";
    undo.setAttribute("aria-label", "Restore your original prompt draft");
    undo.addEventListener("click", function () {
        const undoState = generatedPromptUndo;
        if (!input || !undoState) return;
        // Manual edits remain part of this one generated-draft lifecycle, so
        // Undo can still restore the exact original without a provider call.
        generatedPromptUndo = null;
        input.value = undoState.original;
        input.dispatchEvent(new Event("input", { bubbles: true }));
        setPromptGenerationHint("");
        input.focus();
        input.setSelectionRange(input.value.length, input.value.length);
    });
    promptGenerationHint.append(undo);
    promptGenerationHint.hidden = false;
    promptGenerationHint.dataset.state = "success";
}

async function generatePromptFromComposer() {
    if (!input || !generatePromptBtn || promptGenerationInFlight) return;
    const original = normalisePromptGenerationInput(input.value);
    if (!promptGenerationInputIsUseful(original)) {
        updateGeneratePromptAvailability();
        return;
    }
    promptGenerationInFlight = true;
    generatePromptBtn.disabled = true;
    generatePromptBtn.classList.add("is-processing");
    generatePromptBtn.setAttribute("aria-busy", "true");
    setPromptGenerationHint("Generating a stronger prompt…");
    try {
        const response = await fetch("/generate_prompt", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                text: original,
                mode: currentPromptGenerationMode(),
                response_mode: responseMode,
            }),
        });
        if (isUnauthorized(response)) return;
        const data = await response.json().catch(function () { return {}; });
        if (!response.ok || typeof data.prompt !== "string" || !data.prompt.trim()) {
            setPromptGenerationHint(data.error || "Could not generate a prompt. Please try again.", "error");
            return;
        }
        const generated = data.prompt.trim();
        input.value = generated;
        input.dispatchEvent(new Event("input", { bubbles: true }));
        showPromptGenerationUndo(original, generated);
    } catch (_error) {
        setPromptGenerationHint("Could not generate a prompt. Please try again.", "error");
    } finally {
        promptGenerationInFlight = false;
        generatePromptBtn.classList.remove("is-processing");
        generatePromptBtn.removeAttribute("aria-busy");
        updateGeneratePromptAvailability();
    }
}

function revokeAttachmentPreview(attachment) {
    if (attachment && attachment.objectUrl) {
        URL.revokeObjectURL(attachment.objectUrl);
        attachment.objectUrl = null;
    }
}

function resetAttachmentInputs() {
    [imageInput, documentInput, cameraInput].forEach(function (fileInput) {
        if (fileInput) {
            fileInput.value = "";
        }
    });
}

function renderComposerAttachments() {
    if (!imagePreview) {
        return;
    }
    imagePreview.replaceChildren();
    imagePreview.style.display = composerAttachments.length ? "flex" : "none";

    composerAttachments.forEach(function (attachment) {
        const card = document.createElement("div");
        card.className = `attachment-preview-item attachment-preview-${attachment.kind}`;

        if (attachment.kind === "image") {
            const thumbnail = document.createElement("img");
            thumbnail.src = attachment.objectUrl;
            thumbnail.alt = attachment.file.name || "Selected image";
            card.appendChild(thumbnail);
        } else {
            const icon = document.createElement("i");
            icon.className = "fa-regular fa-file-lines";
            icon.setAttribute("aria-hidden", "true");
            const details = document.createElement("span");
            details.className = "attachment-preview-details";
            const filename = document.createElement("span");
            filename.className = "attachment-preview-name";
            filename.textContent = attachment.file.name || "Document";
            const size = document.createElement("span");
            size.className = "attachment-preview-size";
            size.textContent = formatAttachmentSize(attachment.file.size);
            details.append(filename, size);
            card.append(icon, details);
        }

        const removeButton = document.createElement("button");
        removeButton.type = "button";
        removeButton.className = "attachment-preview-remove";
        removeButton.title = `Remove ${attachment.file.name || "attachment"}`;
        removeButton.setAttribute("aria-label", removeButton.title);
        const removeIcon = document.createElement("i");
        removeIcon.className = "fa-solid fa-xmark";
        removeIcon.setAttribute("aria-hidden", "true");
        removeButton.appendChild(removeIcon);
        removeButton.addEventListener("click", function () {
            removeComposerAttachment(attachment.id);
        });
        card.appendChild(removeButton);
        imagePreview.appendChild(card);
    });

    if (typeof syncMobileViewportHeight === "function") {
        syncMobileViewportHeight();
    }
}

function removeComposerAttachment(attachmentId) {
    const attachment = composerAttachments.find(function (item) {
        return item.id === attachmentId;
    });
    revokeAttachmentPreview(attachment);
    composerAttachments = composerAttachments.filter(function (item) {
        return item.id !== attachmentId;
    });
    resetAttachmentInputs();
    showAttachmentError("");
    renderComposerAttachments();
}

function discardInvalidComposerAttachment(attachment, message) {
    if (attachment) {
        revokeAttachmentPreview(attachment);
        composerAttachments = composerAttachments.filter(function (item) {
            return item !== attachment && item.id !== attachment.id;
        });
    }
    resetAttachmentInputs();
    renderComposerAttachments();
    showAttachmentError(message);
}

function clearComposerAttachments() {
    composerAttachments.forEach(revokeAttachmentPreview);
    composerAttachments = [];
    resetAttachmentInputs();
    showAttachmentError("");
    renderComposerAttachments();
}

// Compatibility name for existing composer cleanup call sites.
function clearImageInputs() {
    clearComposerAttachments();
}

function addComposerFiles(fileList) {
    const files = Array.from(fileList || []);
    if (!files.length) {
        return;
    }
    if (askInFlight) {
        showAttachmentError("Wait for the current message to finish before adding attachments.");
        resetAttachmentInputs();
        return;
    }
    if (composerAttachments.length + files.length > MAX_ATTACHMENTS_PER_MESSAGE) {
        showAttachmentError("You can attach up to 4 files per message.");
        resetAttachmentInputs();
        return;
    }

    const candidates = [];
    let selectionError = "";
    let totalBytes = composerAttachments.reduce(function (total, attachment) {
        return total + (attachment.file ? attachment.file.size : 0);
    }, 0);
    for (const file of files) {
        const kind = attachmentKind(file);
        if (!kind) {
            showAttachmentError(unsupportedAttachmentMessage(file));
            resetAttachmentInputs();
            return;
        }
        if (file.size === 0) {
            selectionError = kind === "document"
                ? EMPTY_DOCUMENT_MESSAGE
                : "This image is empty or unavailable. Select it again.";
            continue;
        }
        if (file.size > MAX_IMAGE_UPLOAD_BYTES) {
            showAttachmentError("Each attachment must be 10 MB or smaller.");
            resetAttachmentInputs();
            return;
        }
        totalBytes += file.size;
        if (totalBytes > MAX_TOTAL_ATTACHMENT_BYTES) {
            showAttachmentError("Attachments must total 20 MB or less.");
            resetAttachmentInputs();
            return;
        }
        candidates.push({
            id: nextAttachmentId++,
            kind,
            file,
            objectUrl: null,
        });
    }

    candidates.forEach(function (attachment) {
        if (attachment.kind === "image") {
            attachment.objectUrl = URL.createObjectURL(attachment.file);
        }
    });
    composerAttachments = composerAttachments.concat(candidates);
    resetAttachmentInputs();
    renderComposerAttachments();
    showAttachmentError(selectionError);
}

function dragTransferHasFiles(transfer) {
    return Boolean(
        transfer
        && Array.from(transfer.types || []).includes("Files")
    );
}

const CLIPBOARD_FILE_EXTENSION_BY_TYPE = Object.freeze({
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
    "application/pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "text/plain": ".txt",
});

function normalizedClipboardFile(file, index) {
    if (!file || attachmentKind(file) || typeof File !== "function") return file;
    const extension = CLIPBOARD_FILE_EXTENSION_BY_TYPE[file.type];
    if (!extension) return file;
    return new File([file], `pasted-file-${Date.now()}-${index + 1}${extension}`, {
        type: file.type,
        lastModified: file.lastModified || Date.now(),
    });
}

function clipboardAttachmentFiles(clipboardData) {
    const directFiles = Array.from(clipboardData?.files || []).filter(Boolean);
    const files = directFiles.length ? directFiles : Array.from(clipboardData?.items || [])
        .filter(function (item) { return item.kind === "file"; })
        .map(function (item) { return item.getAsFile(); })
        .filter(Boolean);
    return files.map(normalizedClipboardFile);
}

function clipboardHasPlainText(clipboardData) {
    return Array.from(clipboardData?.types || []).includes("text/plain");
}

function setComposerFileDragState(active) {
    if (composerInputBox) {
        composerInputBox.classList.toggle("is-file-dragging", active);
    }
    if (composerDropOverlay) {
        composerDropOverlay.setAttribute("aria-hidden", String(!active));
    }
}

function setupComposerFileIntake() {
    const dropTargets = [composerInputBox].filter(Boolean);
    let dragDepth = 0;

    dropTargets.forEach(function (target) {
        target.addEventListener("dragenter", function (event) {
            if (!dragTransferHasFiles(event.dataTransfer)) return;
            event.preventDefault();
            dragDepth += 1;
            setComposerFileDragState(true);
        });

        target.addEventListener("dragover", function (event) {
            if (!dragTransferHasFiles(event.dataTransfer)) return;
            event.preventDefault();
            event.dataTransfer.dropEffect = "copy";
            setComposerFileDragState(true);
        });

        target.addEventListener("dragleave", function (event) {
            if (!dragTransferHasFiles(event.dataTransfer)) return;
            dragDepth = Math.max(0, dragDepth - 1);
            if (!dragDepth) setComposerFileDragState(false);
        });

        target.addEventListener("drop", function (event) {
            if (!dragTransferHasFiles(event.dataTransfer)) return;
            event.preventDefault();
            dragDepth = 0;
            setComposerFileDragState(false);
            addComposerFiles(event.dataTransfer.files);
        });
    });

    if (input) {
        input.addEventListener("paste", function (event) {
            const files = clipboardAttachmentFiles(event.clipboardData);
            if (!files.length) return;
            addComposerFiles(files);
            // Keep ordinary pasted text intact when the clipboard has both.
            if (!clipboardHasPlainText(event.clipboardData)) {
                event.preventDefault();
            }
        });
    }
}

function showImagePreview(file) {
    addComposerFiles([file]);
}

if (imageInput) {
    imageInput.addEventListener("change", function () {
        addComposerFiles(imageInput.files);
    });
}

if (documentInput) {
    documentInput.addEventListener("change", function () {
        addComposerFiles(documentInput.files);
    });
}

if (cameraInput) {
    cameraInput.addEventListener("change", function () {
        addComposerFiles(cameraInput.files);
    });
}

setupComposerFileIntake();

// ======================================================
// ADD MESSAGE
// ======================================================

function addLegacyMessage(sender, text, type) {

    const message = document.createElement("div");
    message.className = "message " + type;

    const bubble = document.createElement("div");
    bubble.className = "bubble";

    const name = document.createElement("div");
    name.className = "name";
    name.textContent = sender;

    const caption = (text || "").trim();
    const isImageFallbackLabel =
        caption === "📷 Image" ||
        caption === "📷 Image Uploaded" ||
        caption === "Image uploaded" ||
        caption === "Image selected";

    const body = document.createElement("div");
    body.className = "text";
    body.textContent = isImageFallbackLabel ? "" : caption;

    if (!body.textContent) {
        body.style.display = "none";
    }

    bubble.appendChild(name);
    bubble.appendChild(body);

 if (type === "ai") {

    const copyBtn = document.createElement("button");

    copyBtn.className = "copyBtn";

    copyBtn.type = "button";

    copyBtn.innerHTML =
        '<i class="fa-regular fa-copy"></i>';

copyBtn.onclick = async function (event) {
    event.preventDefault();
    event.stopPropagation();

    try {

        if (
    navigator.clipboard &&
    navigator.clipboard.writeText &&
    window.isSecureContext
) {

            await navigator.clipboard.writeText(text);

        } else {

            const temp =
                document.createElement("textarea");

            temp.value = text;

            temp.style.position = "fixed";
            temp.style.left = "-9999px";
            temp.style.top = "0";

            document.body.appendChild(temp);

            temp.focus();
            temp.select();

           const copied = document.execCommand("copy");

if (!copied) {
    throw new Error("Copy command was rejected");
}

            temp.remove();
        }

        copyBtn.innerHTML =
            '<i class="fa-solid fa-check"></i>';

        setTimeout(() => {

            copyBtn.innerHTML =
                '<i class="fa-regular fa-copy"></i>';

        }, 1200);

    } catch (error) {

        console.error(
            "Copy failed:",
            error
        );

    }

};

    bubble.appendChild(copyBtn);

}

message.appendChild(bubble);
    // ======================================================
// SHOW IMAGE IN CHAT
// ======================================================

if (type === "user") {

    const imageFile =
        (imageInput && imageInput.files.length)
            ? imageInput.files[0]
            : (cameraInput && cameraInput.files.length)
                ? cameraInput.files[0]
                : null;

    const chatImageSrc = composerImagePreviewSrc || "";

    if (chatImageSrc || imageFile) {

        const img = document.createElement("img");

        img.className = "chat-image";
        img.alt = "Uploaded image";

        if (chatImageSrc) {
            img.src = chatImageSrc;
        } else {
            const stableBlob = imageFile.slice(
                0,
                imageFile.size,
                imageFile.type || "image/jpeg"
            );
            img.src = URL.createObjectURL(stableBlob);
        }

        img.addEventListener("click", function () {
            openImageLightbox(img.src);
        });

        img.addEventListener("error", function () {
            img.remove();
            if (!caption || isImageFallbackLabel) {
                body.textContent = "Image could not be displayed";
            } else {
                body.textContent = caption;
            }
            body.style.display = "";
        });

        bubble.appendChild(img);

        if (!caption || isImageFallbackLabel) {
            body.style.display = "none";
        }

    } else if (isImageFallbackLabel) {
        body.textContent = caption;
        body.style.display = "";
    }

}

   chat.appendChild(message);

    scrollChatToLatest();

    return message;
}

function createMessageActionButton(label, iconClass, pressed) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "message-action-button";
    button.title = label;
    button.setAttribute("aria-label", label);
    if (typeof pressed === "boolean") {
        button.setAttribute("aria-pressed", String(pressed));
    }
    const icon = document.createElement("i");
    icon.className = `fa-${iconClass}`;
    icon.setAttribute("aria-hidden", "true");
    button.appendChild(icon);
    return button;
}

async function copyMessageText(text, button) {
    const exactText = typeof text === "string" ? text : String(text || "");
    try {
        if (navigator.clipboard && navigator.clipboard.writeText && window.isSecureContext) {
            await navigator.clipboard.writeText(exactText);
        } else {
            const temp = document.createElement("textarea");
            temp.value = exactText;
            temp.style.position = "fixed";
            temp.style.left = "-9999px";
            temp.style.top = "0";
            document.body.appendChild(temp);
            temp.focus();
            temp.select();
            const copied = document.execCommand("copy");
            temp.remove();
            if (!copied) {
                throw new Error("Copy command was rejected");
            }
        }
        if (button) {
            const icon = button.querySelector("i");
            const originalLabel = button.dataset.copyLabel || button.title || "Copy";
            const originalText = button.dataset.copyText || button.textContent;
            if (button._veyroCopyResetTimer) {
                clearTimeout(button._veyroCopyResetTimer);
            }
            button.dataset.copyLabel = originalLabel;
            button.dataset.copyText = originalText;
            button.title = "Copied";
            button.setAttribute("aria-label", "Copied");
            if (icon) {
                icon.className = "fa-solid fa-check";
            } else {
                button.textContent = "✓ Copied";
            }
            button.classList.add("is-copied");
            button._veyroCopyResetTimer = window.setTimeout(function () {
                if (!button.isConnected) {
                    return;
                }
                button.classList.remove("is-copied");
                button.title = originalLabel;
                button.setAttribute("aria-label", originalLabel);
                if (icon) {
                    icon.className = "fa-regular fa-copy";
                } else {
                    button.textContent = originalText;
                }
                button._veyroCopyResetTimer = null;
            }, 1500);
        }
        return true;
    } catch (error) {
        console.error("Copy failed:", error);
        return false;
    }
}

function closeMessageActionMenu() {
    const activeMenu = activeMessageActionMenu;
    activeMessageActionMenu = null;

    if (activeMobileLongPressCancel) {
        activeMobileLongPressCancel();
    }

    if (activeMenu) {
        const { menu, scrim, close, onClose } = activeMenu;
        menu.querySelectorAll("button").forEach(function (button) {
            if (button._veyroMenuCloseTimer) {
                clearTimeout(button._veyroMenuCloseTimer);
                button._veyroMenuCloseTimer = null;
            }
            if (button._veyroCopyResetTimer) {
                clearTimeout(button._veyroCopyResetTimer);
                button._veyroCopyResetTimer = null;
            }
        });
        close();
        menu.remove();
        if (scrim) {
            scrim.remove();
        }
        if (typeof onClose === "function") {
            onClose();
        }
        activeMenu.anchor = null;
    } else {
        document.querySelectorAll(
            ".message-action-menu, .message-action-menu-scrim"
        ).forEach(function (node) {
            node.remove();
        });
    }

    clearNativeTextSelection();
}

function getActionMenuViewport() {
    const viewport = window.visualViewport;
    return {
        left: viewport ? viewport.offsetLeft : 0,
        top: viewport ? viewport.offsetTop : 0,
        right: viewport ? viewport.offsetLeft + viewport.width : window.innerWidth,
        bottom: viewport ? viewport.offsetTop + viewport.height : window.innerHeight,
    };
}

function positionMessageActionMenu(menu, anchor) {
    const rect = anchor.getBoundingClientRect();
    const menuRect = menu.getBoundingClientRect();
    const viewport = getActionMenuViewport();
    const safeInset = 12;
    const composer = document.querySelector(".bottom");
    const composerRect = composer ? composer.getBoundingClientRect() : null;
    const composerTop = composerRect && composerRect.top > viewport.top
        ? composerRect.top - safeInset
        : viewport.bottom - safeInset;
    const usableBottom = Math.min(viewport.bottom - safeInset, composerTop);
    const minLeft = viewport.left + safeInset;
    const maxLeft = Math.max(minLeft, viewport.right - menuRect.width - safeInset);
    const left = Math.min(Math.max(minLeft, rect.left), maxLeft);
    const belowTop = rect.bottom + 8;
    const fitsBelow = belowTop + menuRect.height <= usableBottom;
    const aboveTop = rect.top - menuRect.height - 8;
    const top = fitsBelow
        ? belowTop
        : Math.max(viewport.top + safeInset, aboveTop);

    menu.style.left = `${Math.round(left)}px`;
    menu.style.top = `${Math.round(top)}px`;
}

function showMessageActionMenu(anchor, actions, options = {}) {
    closeMessageActionMenu();
    const scrim = document.createElement("div");
    scrim.className = "message-action-menu-scrim";
    scrim.setAttribute("aria-hidden", "true");
    const menu = document.createElement("div");
    menu.className = "message-action-menu";
    menu.setAttribute("role", "menu");
    menu.setAttribute("aria-label", "Message actions");

    actions.forEach(function (action) {
        const button = document.createElement("button");
        button.type = "button";
        button.setAttribute("role", "menuitem");
        button.textContent = action.label;
        button.title = action.label;
        button.setAttribute("aria-label", action.label);
        button.addEventListener("click", async function (event) {
            event.preventDefault();
            event.stopPropagation();
            if (action.keepOpen) {
                const succeeded = await action.run(button);
                if (succeeded) {
                    if (button._veyroMenuCloseTimer) {
                        clearTimeout(button._veyroMenuCloseTimer);
                    }
                    button._veyroMenuCloseTimer = window.setTimeout(function () {
                        if (
                            activeMessageActionMenu
                            && activeMessageActionMenu.menu === menu
                        ) {
                            closeMessageActionMenu();
                        }
                        button._veyroMenuCloseTimer = null;
                    }, 1500);
                }
                return;
            }
            closeMessageActionMenu();
            action.run(button);
        });
        menu.appendChild(button);
    });

    document.body.append(scrim, menu);
    positionMessageActionMenu(menu, anchor);

    function onOutsidePointer(event) {
        if (!menu.contains(event.target) && !anchor.contains(event.target)) {
            closeMessageActionMenu();
        }
    }
    function onKeydown(event) {
        if (event.key === "Escape") {
            closeMessageActionMenu();
            anchor.focus();
        }
    }
    function onViewportChange() {
        closeMessageActionMenu();
    }
    function close() {
        document.removeEventListener("pointerdown", onOutsidePointer, true);
        document.removeEventListener("keydown", onKeydown);
        window.removeEventListener("resize", onViewportChange);
        window.removeEventListener("orientationchange", onViewportChange);
        if (chat) {
            chat.removeEventListener("scroll", onViewportChange);
        }
        if (window.visualViewport) {
            window.visualViewport.removeEventListener("resize", onViewportChange);
            window.visualViewport.removeEventListener("scroll", onViewportChange);
        }
    }

    activeMessageActionMenu = {
        menu,
        scrim,
        anchor,
        close,
        onClose: options.onClose,
    };
    document.addEventListener("pointerdown", onOutsidePointer, true);
    document.addEventListener("keydown", onKeydown);
    window.addEventListener("resize", onViewportChange);
    window.addEventListener("orientationchange", onViewportChange);
    if (chat) {
        chat.addEventListener("scroll", onViewportChange, { passive: true });
    }
    if (window.visualViewport) {
        window.visualViewport.addEventListener("resize", onViewportChange);
        window.visualViewport.addEventListener("scroll", onViewportChange);
    }
    const firstButton = menu.querySelector("button");
    if (firstButton && window.innerWidth > 768) {
        firstButton.focus();
    }
}

const composer = document.querySelector(".bottom");
const composerForm = input ? input.closest("form") : null;

if (composer) {
    composer.addEventListener("pointerdown", closeMessageActionMenu, true);
    composer.addEventListener("touchstart", closeMessageActionMenu, true);
}

if (composerForm) {
    composerForm.addEventListener("submit", closeMessageActionMenu);
}

[micBtn].forEach(function (control) {
    if (control) {
        control.addEventListener("click", function () {
            closeMessageActionMenu();
            closeResponseModePopover();
        });
    }
});

[attachBtn, pluginBtn].forEach(function (control) {
    if (control) control.addEventListener("click", closeResponseModePopover);
});

if (input) input.addEventListener("focus", closeResponseModePopover);

function normaliseResponseMode(value) {
    const candidate = typeof value === "string" ? value.toLowerCase() : "";
    return Object.hasOwn(RESPONSE_MODES, candidate) ? candidate : "normal";
}

function responseModeIndex(mode) {
    return Object.keys(RESPONSE_MODES).indexOf(normaliseResponseMode(mode));
}

function closeResponseModePopover({ restoreFocus = false } = {}) {
    if (!responseModePopover || responseModePopover.hidden) return;
    responseModePopover.hidden = true;
    if (responseModeButton) {
        responseModeButton.setAttribute("aria-expanded", "false");
        responseModeButton.classList.remove("is-open");
        if (restoreFocus) responseModeButton.focus();
    }
}

function syncResponseModeUi() {
    const label = RESPONSE_MODES[responseMode];
    if (responseModeLabel) responseModeLabel.textContent = label;
    if (responseModeValue) responseModeValue.textContent = label;
    if (responseModeSlider) {
        const index = responseModeIndex(responseMode);
        responseModeSlider.value = String(index);
        responseModeSlider.setAttribute("aria-valuetext", label);
        responseModeSlider.style.setProperty("--response-mode-progress", `${index * 50}%`);
    }
    document.querySelectorAll("[data-response-mode-label]").forEach(function (item) {
        item.classList.toggle("active", item.dataset.responseModeLabel === responseMode);
    });
    document.querySelectorAll("[data-response-mode-marker]").forEach(function (item) {
        item.classList.toggle("active", item.dataset.responseModeMarker === responseMode);
    });
}

function setResponseMode(value, persist = true) {
    responseMode = normaliseResponseMode(value);
    if (persist) {
        try {
            localStorage.setItem(RESPONSE_MODE_STORAGE_KEY, responseMode);
        } catch (error) {
            // Local persistence is optional; the current request still has a mode.
        }
    }
    syncResponseModeUi();
}

try {
    responseMode = normaliseResponseMode(localStorage.getItem(RESPONSE_MODE_STORAGE_KEY));
} catch (error) {
    responseMode = "normal";
}
syncResponseModeUi();

if (responseModeButton) {
    responseModeButton.addEventListener("click", function () {
        if (!responseModePopover) return;
        if (!responseModePopover.hidden) {
            closeResponseModePopover();
            return;
        }
        closeMessageActionMenu();
        responseModePopover.hidden = false;
        responseModeButton.setAttribute("aria-expanded", "true");
        responseModeButton.classList.add("is-open");
        responseModeSlider?.focus();
    });
}

if (responseModeSlider) {
    responseModeSlider.addEventListener("input", function () {
        const modes = Object.keys(RESPONSE_MODES);
        setResponseMode(modes[Math.max(0, Math.min(modes.length - 1, Number(responseModeSlider.value) || 0))]);
    });
}

document.addEventListener("pointerdown", function (event) {
    if (
        responseModePopover && !responseModePopover.hidden
        && !responseModeControl?.contains(event.target)
    ) closeResponseModePopover();
});

document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && responseModePopover && !responseModePopover.hidden) {
        event.preventDefault();
        closeResponseModePopover({ restoreFocus: true });
    }
});

function setEditResendMode(text) {
    if (!input) {
        return;
    }
    editResendMode = true;
    input.value = text;
    input.placeholder = "Edit & resend";
    if (editResendNotice) {
        editResendNotice.hidden = false;
    }
    input.dispatchEvent(new Event("input"));
    input.focus();
}

function clearEditResendMode() {
    editResendMode = false;
    if (input) {
        input.placeholder = "Message Veyro...";
    }
    if (editResendNotice) {
        editResendNotice.hidden = true;
    }
}

if (cancelEditResend) {
    cancelEditResend.addEventListener("click", function () {
        clearEditResendMode();
        if (input) {
            input.focus();
        }
    });
}

function clearNativeTextSelection(clearRange = true) {
    if (!activeNativeTextSelection) {
        return;
    }
    const { message, body } = activeNativeTextSelection;
    message.classList.remove("native-text-selection");
    activeNativeTextSelection = null;

    if (!clearRange || !window.getSelection) {
        return;
    }
    const selection = window.getSelection();
    if (
        selection
        && selection.rangeCount
        && body.contains(selection.anchorNode)
    ) {
        selection.removeAllRanges();
    }
}

function allowNativeUserTextSelection(message) {
    const body = message.querySelector(".text");
    if (!body || !body.textContent) {
        return;
    }
    closeMessageActionMenu();
    clearNativeTextSelection();
    message.classList.add("native-text-selection");
    activeNativeTextSelection = { message, body };

    if (!window.getSelection || !document.createRange) {
        return;
    }
    const range = document.createRange();
    range.selectNodeContents(body);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
}

document.addEventListener("pointerdown", function (event) {
    if (
        activeNativeTextSelection
        && !activeNativeTextSelection.message.contains(event.target)
    ) {
        clearNativeTextSelection();
    }
}, true);

document.addEventListener("touchstart", function (event) {
    if (
        activeNativeTextSelection
        && !activeNativeTextSelection.message.contains(event.target)
    ) {
        clearNativeTextSelection();
    }
}, { passive: true, capture: true });

document.addEventListener("selectionchange", function () {
    if (!activeNativeTextSelection || !window.getSelection) {
        return;
    }
    const selection = window.getSelection();
    if (
        !selection.rangeCount
        || !activeNativeTextSelection.body.contains(selection.anchorNode)
    ) {
        clearNativeTextSelection(false);
    }
});

document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
        clearNativeTextSelection();
    }
});

if (chat) {
    chat.addEventListener("scroll", function () {
        clearNativeTextSelection();
    }, { passive: true });
}

window.addEventListener("resize", clearNativeTextSelection);
window.addEventListener("orientationchange", clearNativeTextSelection);
if (window.visualViewport) {
    window.visualViewport.addEventListener("resize", clearNativeTextSelection);
    window.visualViewport.addEventListener("scroll", clearNativeTextSelection);
}

function updateFeedbackButtons(message, activeRating) {
    message.dataset.feedback = activeRating || "";
    message.querySelectorAll("[data-feedback-rating]").forEach(function (button) {
        const selected = button.dataset.feedbackRating === activeRating;
        button.classList.toggle("is-selected", selected);
        button.setAttribute("aria-pressed", String(selected));
    });
}

async function submitAssistantFeedback(message, rating) {
    const assistantMessageId = Number(message.dataset.messageId);
    const conversationId = Number(message.dataset.conversationId || activeConversationId);
    if (!Number.isInteger(assistantMessageId) || !Number.isInteger(conversationId)) {
        return;
    }
    const previousRating = message.dataset.feedback || null;
    const optimisticRating = previousRating === rating ? null : rating;
    updateFeedbackButtons(message, optimisticRating);
    message.classList.add("feedback-pending");
    try {
        const res = await fetch("/message_feedback", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                conversation_id: conversationId,
                assistant_message_id: assistantMessageId,
                rating,
            }),
        });
        if (isUnauthorized(res)) {
            return;
        }
        const data = await res.json();
        if (!res.ok) {
            throw new Error(data.error || "Could not save feedback.");
        }
        updateFeedbackButtons(message, data.rating || null);
    } catch (error) {
        console.error("MESSAGE FEEDBACK ERROR:", error);
        updateFeedbackButtons(message, previousRating);
    } finally {
        message.classList.remove("feedback-pending");
    }
}

function setAssistantRegenerationBusy(message, regenerateButton, isBusy) {
    if (message) {
        message.classList.toggle("is-regenerating", isBusy);
        if (isBusy) {
            message.setAttribute("aria-busy", "true");
        } else {
            message.removeAttribute("aria-busy");
        }
    }

    if (!regenerateButton) {
        scheduleJumpToLatestStateUpdate();
        return;
    }

    regenerateButton.disabled = isBusy;
    regenerateButton.classList.toggle("response-action-regenerating", isBusy);

    if (isBusy) {
        regenerateButton.dataset.regenerateDefaultLabel =
            regenerateButton.getAttribute("aria-label") || "More response actions";
        regenerateButton.title = "Regenerating response";
        regenerateButton.setAttribute("aria-label", "Regenerating response");
        regenerateButton.setAttribute("aria-busy", "true");
    } else {
        const defaultLabel =
            regenerateButton.dataset.regenerateDefaultLabel || "More response actions";
        regenerateButton.title = defaultLabel;
        regenerateButton.setAttribute("aria-label", defaultLabel);
        regenerateButton.removeAttribute("aria-busy");
        delete regenerateButton.dataset.regenerateDefaultLabel;
    }

    scheduleJumpToLatestStateUpdate();
}

function dismissAskVeyroSelection(clearRange = false, preserveSnapshot = false) {
    if (!preserveSnapshot) {
        activeAskVeyroSelection = null;
    }
    if (askVeyroSelectionAction) {
        askVeyroSelectionAction.remove();
        askVeyroSelectionAction = null;
    }
    if (clearRange && window.getSelection) {
        window.getSelection().removeAllRanges();
    }
}

function selectionNodeElement(node) {
    if (!node) return null;
    return node.nodeType === Node.ELEMENT_NODE ? node : node.parentElement;
}

function getAskVeyroSelection() {
    if (!window.getSelection) return null;
    const selection = window.getSelection();
    if (!selection || selection.rangeCount !== 1 || selection.isCollapsed) return null;
    const text = selection.toString().trim();
    if (!text || text.length > MAX_SELECTED_CONTEXT_CHARS) return null;
    const anchor = selectionNodeElement(selection.anchorNode);
    const focus = selectionNodeElement(selection.focusNode);
    const start = selectionNodeElement(selection.getRangeAt(0).startContainer);
    const end = selectionNodeElement(selection.getRangeAt(0).endContainer);
    const body = anchor?.closest(".message.ai .text");
    const message = body?.closest(".message.ai");
    if (
        !body || !message || !focus?.closest(".message.ai .text") ||
        focus.closest(".message.ai .text") !== body || !body.contains(start) || !body.contains(end)
    ) {
        return null;
    }
    const messageId = Number(message.dataset.messageId);
    const conversationId = Number(message.dataset.conversationId || activeConversationId);
    if (!Number.isInteger(messageId) || !Number.isInteger(conversationId)) return null;
    return {
        message_id: messageId,
        conversation_id: conversationId,
        text,
        rect: selection.getRangeAt(0).getBoundingClientRect(),
    };
}

function isMobileFloatingChatActionLayout() {
    return Boolean(
        window.matchMedia
        && window.matchMedia("(max-width: 768px), (pointer: coarse)").matches
    );
}

function isInteractiveFloatingActionTarget(target) {
    return Boolean(
        target instanceof Element
        && target.closest("button, input, textarea, select, a, [role=button]")
    );
}

function getAskVeyroActionHost() {
    return isMobileFloatingChatActionLayout() && mobileChatActions
        ? mobileChatActions
        : document.body;
}

function positionAskVeyroSelectionAction(action, rect) {
    const actionHost = getAskVeyroActionHost();
    if (action.parentElement !== actionHost) {
        actionHost.appendChild(action);
    }
    const mobile = isMobileFloatingChatActionLayout();
    if (mobile) {
        action.classList.add("ask-veyro-selection-action-mobile");
        action.style.removeProperty("bottom");
        action.style.removeProperty("left");
        action.style.removeProperty("top");
        return;
    }
    const bounds = action.getBoundingClientRect();
    const margin = 8;
    const left = Math.max(
        margin,
        Math.min(rect.left + rect.width / 2 - bounds.width / 2, window.innerWidth - bounds.width - margin)
    );
    let top = rect.top - bounds.height - margin;
    if (top < margin) top = Math.min(window.innerHeight - bounds.height - margin, rect.bottom + margin);
    action.style.left = `${left}px`;
    action.style.top = `${Math.max(margin, top)}px`;
}

function activateAskVeyroSelection(action) {
    if (
        isActivatingAskVeyroSelection
        || action !== askVeyroSelectionAction
        || !activeAskVeyroSelection
    ) {
        return;
    }

    isActivatingAskVeyroSelection = true;
    // The selection snapshot is durable application state. Do not re-read the
    // browser selection here: pressing a control can collapse it first.
    const selected = { ...activeAskVeyroSelection };

    if (selected.conversation_id !== activeConversationId) {
        dismissAskVeyroSelection(true);
        isActivatingAskVeyroSelection = false;
        return;
    }

    // Attach before removing the transient pill/range. The composer context is
    // intentionally independent of window.getSelection().
    attachSelectedContext(selected);
    dismissAskVeyroSelection(true);
    if (input) input.focus();
    isActivatingAskVeyroSelection = false;
}

function showAskVeyroSelectionAction(context) {
    dismissAskVeyroSelection(false, true);
    activeAskVeyroSelection = { ...context };
    const action = document.createElement("button");
    action.type = "button";
    action.className = "ask-veyro-selection-action";
    action.textContent = "Ask Veyro";
    action.setAttribute("aria-label", "Ask Veyro about selected response text");
    action.addEventListener("pointerdown", function (event) {
        // Pointerdown runs before a queued selectionchange/click sequence can
        // discard the native range. It also covers touch on modern iOS Safari.
        event.preventDefault();
        activateAskVeyroSelection(action);
    });
    action.addEventListener("click", function (event) {
        // Keyboard Enter/Space produces click without pointerdown.
        event.preventDefault();
        activateAskVeyroSelection(action);
    });
    const actionHost = getAskVeyroActionHost();
    actionHost.appendChild(action);
    askVeyroSelectionAction = action;
    positionAskVeyroSelectionAction(action, context.rect);
}

function refreshAskVeyroSelection() {
    if (isActivatingAskVeyroSelection) {
        return;
    }
    const context = getAskVeyroSelection();
    if (!context) {
        dismissAskVeyroSelection();
        return;
    }
    showAskVeyroSelectionAction(context);
}

document.addEventListener("selectionchange", function () {
    window.requestAnimationFrame(refreshAskVeyroSelection);
});

document.addEventListener("pointerdown", function (event) {
    if (isInteractiveFloatingActionTarget(event.target)) {
        return;
    }
    if (askVeyroSelectionAction && !askVeyroSelectionAction.contains(event.target)) {
        dismissAskVeyroSelection();
    }
}, true);

document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") dismissAskVeyroSelection();
});

function repositionAskVeyroSelectionAction() {
    if (askVeyroSelectionAction && activeAskVeyroSelection?.rect) {
        positionAskVeyroSelectionAction(
            askVeyroSelectionAction,
            activeAskVeyroSelection.rect
        );
    }
}

window.addEventListener("resize", repositionAskVeyroSelectionAction);
window.addEventListener("orientationchange", repositionAskVeyroSelectionAction);
if (window.visualViewport) {
    window.visualViewport.addEventListener("resize", repositionAskVeyroSelectionAction);
    window.visualViewport.addEventListener("scroll", repositionAskVeyroSelectionAction);
}

function abortAssistantRegenerationsForConversation(conversationId = null) {
    Array.from(regeneratingAssistantMessages.entries()).forEach(
        ([assistantMessageId, requestState]) => {
            if (
                Number.isInteger(conversationId)
                && requestState.conversationId !== conversationId
            ) {
                return;
            }
            requestState.cancelled = true;
            requestState.controller.abort();
            setAssistantRegenerationBusy(
                requestState.message,
                requestState.regenerateButton,
                false
            );
            regeneratingAssistantMessages.delete(assistantMessageId);
        }
    );
}

function abortActiveAssistantRegenerations() {
    abortAssistantRegenerationsForConversation();
}

function isCurrentAssistantRegenerationTarget(requestState) {
    return Boolean(
        !requestState.cancelled
        && requestState.message?.isConnected
        && Number(activeConversationId) === requestState.conversationId
        && Number(requestState.message.dataset.conversationId) === requestState.conversationId
    );
}

async function regenerateAssistantMessage(message) {
    closeMessageActionMenu();
    const assistantMessageId = Number(message.dataset.messageId);
    const conversationId = Number(message.dataset.conversationId || activeConversationId);
    if (
        !Number.isInteger(assistantMessageId)
        || !Number.isInteger(conversationId)
        || regeneratingAssistantMessages.has(assistantMessageId)
    ) {
        return;
    }
    const regenerateButton = message.querySelector("[data-regenerate]");
    const requestState = {
        message,
        regenerateButton,
        conversationId,
        controller: new AbortController(),
        cancelled: false,
    };
    regeneratingAssistantMessages.set(assistantMessageId, requestState);
    setAssistantRegenerationBusy(message, regenerateButton, true);

    try {
        const res = await fetch("/regenerate_response", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            signal: requestState.controller.signal,
            body: JSON.stringify({
                conversation_id: conversationId,
                assistant_message_id: assistantMessageId,
            }),
        });
        if (!isCurrentAssistantRegenerationTarget(requestState)) {
            return;
        }
        if (isUnauthorized(res)) {
            return;
        }
        const data = await res.json();
        if (!res.ok) {
            if (handleSubscriptionLimitReached(data)) {
                return;
            }
            if (res.status === 429) {
                showUpstreamRateLimitError(
                    data.error || "AI service is busy right now. Please try again shortly.",
                    Number.isInteger(Number(data.retry_after)) ? Number(data.retry_after) : null
                );
            } else {
                showUpstreamRateLimitError(
                    data.error || "Something went wrong. Please try again.",
                    null
                );
            }
            return;
        }
        const body = message.querySelector(".text");
        if (
            body
            && typeof data.reply === "string"
            && isCurrentAssistantRegenerationTarget(requestState)
        ) {
            closeMessageActionMenu();
            renderAssistantMarkdown(body, data.reply);
            body.style.display = "";
            scrollChatToLatest();
        }
    } catch (error) {
        if (requestState.cancelled || error?.name === "AbortError") {
            return;
        }
        console.error("REGENERATE RESPONSE ERROR:", error);
        showUpstreamRateLimitError("Something went wrong. Please try again.", null);
    } finally {
        if (regeneratingAssistantMessages.get(assistantMessageId) === requestState) {
            regeneratingAssistantMessages.delete(assistantMessageId);
            setAssistantRegenerationBusy(message, regenerateButton, false);
        }
    }
}

function isCoarsePointerDevice() {
    return Boolean(
        window.matchMedia
        && window.matchMedia("(pointer: coarse)").matches
    );
}

function getUserMessageActionItems(message, text, includeSelectText) {
    const items = [
        {
            label: "Copy message",
            icon: "regular fa-copy",
            keepOpen: true,
            run: function (button) { return copyMessageText(text, button); },
        },
        { label: "Edit and resend", icon: "solid fa-pen", run: function () { setEditResendMode(text); } },
    ];
    if (includeSelectText) {
        items.push({
            label: "Select text",
            icon: "solid fa-i-cursor",
            action: "select-text",
            run: function () { allowNativeUserTextSelection(message); },
        });
    }
    items.push({
        label: "Send again",
        icon: "solid fa-rotate-right",
        run: function () { sendMessage({ message: text, suppressAttachments: true }); },
    });
    return items;
}

function createUserMessageActions(message, text) {
    const actions = document.createElement("div");
    actions.className = "user-message-actions";
    actions.setAttribute("aria-label", "User message actions");
    const items = getUserMessageActionItems(
        message,
        text,
        isCoarsePointerDevice(),
    );
    items.forEach(function (item) {
        const button = createMessageActionButton(item.label, item.icon);
        if (item.action) {
            button.dataset.userMessageAction = item.action;
        }
        button.addEventListener("click", function (event) {
            event.preventDefault();
            event.stopPropagation();
            item.run(button);
        });
        actions.appendChild(button);
    });
    return actions;
}

function syncUserMessageActionSets() {
    document.querySelectorAll(".message.user").forEach(function (message) {
        const actions = message.querySelector(".user-message-actions");
        const shouldIncludeSelectText = isCoarsePointerDevice();
        const hasSelectText = Boolean(
            actions && actions.querySelector("[data-user-message-action='select-text']")
        );
        if (!actions || hasSelectText === shouldIncludeSelectText) {
            return;
        }
        actions.replaceWith(createUserMessageActions(
            message,
            message._veyroUserMessageText || "",
        ));
    });
}

window.addEventListener("resize", syncUserMessageActionSets);

function setupMobileUserLongPress(message, bubble, text) {
    let timer = null;
    let startX = 0;
    let startY = 0;
    let fired = false;
    const isMobile = function () { return isCoarsePointerDevice(); };
    const cancel = function () {
        if (timer) {
            clearTimeout(timer);
            timer = null;
        }
        if (activeMobileLongPressCancel === cancel) {
            activeMobileLongPressCancel = null;
        }
        message.classList.remove("mobile-long-press-pending");
    };
    const open = function () {
        timer = null;
        if (activeMobileLongPressCancel === cancel) {
            activeMobileLongPressCancel = null;
        }
        fired = true;
        message.classList.remove("mobile-long-press-pending");
        message.classList.add("mobile-long-press-menu-open");
        veyroVibrate(12);
        showMessageActionMenu(bubble, getUserMessageActionItems(message, text, true).map(function (item) {
            return {
                label: item.label,
                keepOpen: item.keepOpen,
                run: function (button) { return item.run(button); },
            };
        }), {
            onClose: function () {
                message.classList.remove("mobile-long-press-menu-open");
            },
        });
    };
    bubble.addEventListener("touchstart", function (event) {
        if (
            !isMobile()
            || message.classList.contains("native-text-selection")
            || !event.touches
            || event.touches.length !== 1
        ) {
            return;
        }
        if (activeMobileLongPressCancel) {
            activeMobileLongPressCancel();
        }
        closeMessageActionMenu();
        fired = false;
        startX = event.touches[0].clientX;
        startY = event.touches[0].clientY;
        message.classList.add("mobile-long-press-pending");
        activeMobileLongPressCancel = cancel;
        timer = window.setTimeout(open, 500);
    }, { passive: true });
    bubble.addEventListener("touchmove", function (event) {
        if (!timer || !event.touches || !event.touches.length) {
            return;
        }
        const deltaX = event.touches[0].clientX - startX;
        const deltaY = event.touches[0].clientY - startY;
        if (Math.hypot(deltaX, deltaY) > 10) {
            cancel();
        }
    }, { passive: true });
    bubble.addEventListener("touchend", function (event) {
        cancel();
        if (fired) {
            event.preventDefault();
            event.stopPropagation();
        }
    }, { passive: false });
    bubble.addEventListener("touchcancel", cancel, { passive: true });
    bubble.addEventListener("contextmenu", function (event) {
        if (isMobile()) {
            event.preventDefault();
        }
    });
}

if (chat) {
    chat.addEventListener("scroll", function () {
        dismissAskVeyroSelection();
        if (activeMobileLongPressCancel) {
            activeMobileLongPressCancel();
        }
    }, { passive: true });
}

function openReportResponseDialogLegacy(message) {
    closeMessageActionMenu();
    const assistantMessageId = Number(message.dataset.messageId);
    const conversationId = Number(message.dataset.conversationId || activeConversationId);
    if (!Number.isInteger(assistantMessageId) || !Number.isInteger(conversationId)) {
        return;
    }

    const previousFocus = document.activeElement;
    const overlay = document.createElement("div");
    overlay.className = "report-response-overlay";
    const dialog = document.createElement("div");
    dialog.className = "report-response-dialog";
    dialog.setAttribute("role", "dialog");
    dialog.setAttribute("aria-modal", "true");
    dialog.setAttribute("aria-labelledby", "reportResponseTitle");

    const title = document.createElement("h2");
    title.id = "reportResponseTitle";
    title.textContent = "Report this response";
    const description = document.createElement("p");
    description.textContent = "Choose a category. Veyro stores only message references and your optional note.";
    const categoryLabel = document.createElement("label");
    categoryLabel.textContent = "Category";
    const category = document.createElement("div");
    [
        ["incorrect", "Incorrect or misleading"],
        ["harmful", "Harmful or unsafe"],
        ["privacy", "Privacy concern"],
        ["spam", "Spam"],
        ["copyright", "Copyright concern"],
        ["other", "Other"],
    ].forEach(function (entry) {
        const option = document.createElement("option");
        option.value = entry[0];
        option.textContent = entry[1];
        category.appendChild(option);
    });
    categoryLabel.appendChild(category);
    const noteLabel = document.createElement("label");
    noteLabel.textContent = "Optional note";
    const note = document.createElement("textarea");
    note.maxLength = 500;
    note.rows = 4;
    note.placeholder = "Add brief context without including passwords or sensitive data.";
    noteLabel.appendChild(note);
    const status = document.createElement("div");
    status.className = "report-response-status";
    status.setAttribute("role", "status");
    status.setAttribute("aria-live", "polite");
    const actions = document.createElement("div");
    actions.className = "report-response-actions";
    const cancel = document.createElement("button");
    cancel.type = "button";
    cancel.textContent = "Cancel";
    const submit = document.createElement("button");
    submit.type = "button";
    submit.textContent = "Submit report";
    actions.append(cancel, submit);
    dialog.append(title, description, categoryLabel, noteLabel, status, actions);
    overlay.appendChild(dialog);
    document.body.appendChild(overlay);

    function closeDialog() {
        document.removeEventListener("keydown", onKeydown);
        overlay.remove();
        if (previousFocus && previousFocus.isConnected) {
            previousFocus.focus();
        }
    }
    function onKeydown(event) {
        if (event.key === "Escape") {
            event.preventDefault();
            closeDialog();
            return;
        }
        if (event.key !== "Tab") {
            return;
        }
        const focusable = [category, note, cancel, submit].filter(function (node) {
            return !node.disabled;
        });
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
        }
    }
    cancel.addEventListener("click", closeDialog);
    overlay.addEventListener("pointerdown", function (event) {
        if (event.target === overlay) {
            closeDialog();
        }
    });
    submit.addEventListener("click", async function () {
        submit.disabled = true;
        cancel.disabled = true;
        status.textContent = "Submitting report…";
        try {
            const response = await fetch("/report_response", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    conversation_id: conversationId,
                    assistant_message_id: assistantMessageId,
                    category: category.value,
                    note: note.value,
                }),
            });
            if (isUnauthorized(response)) {
                closeDialog();
                return;
            }
            const data = await response.json().catch(function () { return {}; });
            if (!response.ok) {
                throw new Error(data.error || "The report could not be submitted.");
            }
            status.textContent = "Report submitted. Thank you.";
            window.setTimeout(closeDialog, 700);
        } catch (error) {
            status.textContent = error.message || "The report could not be submitted.";
            submit.disabled = false;
            cancel.disabled = false;
        }
    });
    document.addEventListener("keydown", onKeydown);
    category.focus();
}

function isSafeExternalSourceUrl(value) {
    try {
        const url = new URL(value);
        return (url.protocol === "https:" || url.protocol === "http:") && Boolean(url.hostname);
    } catch (_error) {
        return false;
    }
}

function openSourcesDialogLegacy(message) {
    const assistantMessageId = Number(message.dataset.messageId);
    if (!Number.isInteger(assistantMessageId)) {
        return;
    }

    const previousFocus = document.activeElement;
    const overlay = document.createElement("div");
    overlay.className = "report-response-overlay sources-response-overlay";
    const dialog = document.createElement("div");
    dialog.className = "report-response-dialog sources-response-dialog";
    dialog.setAttribute("role", "dialog");
    dialog.setAttribute("aria-modal", "true");
    dialog.setAttribute("aria-labelledby", "responseSourcesTitle");
    const title = document.createElement("h2");
    title.id = "responseSourcesTitle";
    title.textContent = "Sources";
    const description = document.createElement("p");
    description.textContent = "External sources used to provide web search context for this response.";
    const content = document.createElement("div");
    content.className = "response-sources-list";
    content.setAttribute("role", "status");
    content.setAttribute("aria-live", "polite");
    content.textContent = "Loading sources…";
    const actions = document.createElement("div");
    actions.className = "report-response-actions";
    const close = document.createElement("button");
    close.type = "button";
    close.textContent = "Close";
    actions.appendChild(close);
    dialog.append(title, description, content, actions);
    overlay.appendChild(dialog);
    document.body.appendChild(overlay);

    function closeDialog() {
        document.removeEventListener("keydown", onKeydown);
        overlay.remove();
        if (previousFocus && previousFocus.isConnected) {
            previousFocus.focus();
        }
    }
    function onKeydown(event) {
        if (event.key === "Escape") {
            event.preventDefault();
            closeDialog();
            return;
        }
        if (event.key !== "Tab") {
            return;
        }
        const focusable = Array.from(dialog.querySelectorAll("a[href], button:not([disabled])"));
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
        }
    }
    close.addEventListener("click", closeDialog);
    overlay.addEventListener("pointerdown", function (event) {
        if (event.target === overlay) {
            closeDialog();
        }
    });
    document.addEventListener("keydown", onKeydown);
    close.focus();

    fetch(`/api/messages/${assistantMessageId}/sources`)
        .then(async function (response) {
            if (isUnauthorized(response)) {
                closeDialog();
                return null;
            }
            const data = await response.json().catch(function () { return {}; });
            if (!response.ok) {
                throw new Error(data.error || "Sources could not be loaded.");
            }
            return Array.isArray(data.sources) ? data.sources : [];
        })
        .then(function (sources) {
            if (sources === null || !content.isConnected) {
                return;
            }
            content.replaceChildren();
            if (!sources.length) {
                content.classList.add("response-sources-empty");
                content.textContent = "No external sources were used for this response.";
                return;
            }
            sources.forEach(function (source) {
                if (!source || !isSafeExternalSourceUrl(source.url)) {
                    return;
                }
                const item = document.createElement("article");
                item.className = "response-source-item";
                const link = document.createElement("a");
                link.href = source.url;
                link.target = "_blank";
                link.rel = "noopener noreferrer";
                link.textContent = source.title || source.domain || "Source";
                const domain = document.createElement("div");
                domain.className = "response-source-domain";
                domain.textContent = source.domain || "External source";
                item.append(link, domain);
                if (source.snippet) {
                    const snippet = document.createElement("p");
                    snippet.textContent = source.snippet;
                    item.appendChild(snippet);
                }
                content.appendChild(item);
            });
            if (!content.childElementCount) {
                content.classList.add("response-sources-empty");
                content.textContent = "No external sources were used for this response.";
            }
        })
        .catch(function (error) {
            if (content.isConnected) {
                content.classList.add("response-sources-empty");
                content.textContent = error.message || "Sources could not be loaded.";
            }
        });
}

// Response dialogs are appended directly to body, above every app portal. This
// avoids transformed mobile drawers and action menus creating a competing stack.
let activeResponseDialog = null;
let responseDialogSequence = 0;

function createResponseDialogShell(message, dialogClass, titleId) {
    closeMessageActionMenu();
    dismissAskVeyroSelection();
    if (activeResponseDialog) {
        activeResponseDialog.close();
    }
    const trigger = message && message.querySelector("[data-regenerate]");
    const previousFocus = trigger || document.activeElement;
    const layer = document.createElement("div");
    layer.className = "response-dialog-layer";
    const backdrop = document.createElement("div");
    backdrop.className = "response-dialog-backdrop";
    backdrop.setAttribute("aria-hidden", "true");
    const dialog = document.createElement("div");
    dialog.className = `response-dialog-card ${dialogClass}`;
    dialog.setAttribute("role", "dialog");
    dialog.setAttribute("aria-modal", "true");
    dialog.setAttribute("aria-labelledby", titleId);
    layer.append(backdrop, dialog);
    document.body.appendChild(layer);
    document.documentElement.classList.add("response-dialog-open");
    document.body.classList.add("response-dialog-open");
    if (chat) {
        chat.classList.add("response-dialog-open");
    }

    const shell = {
        layer,
        backdrop,
        dialog,
        close: function () {
            if (!layer.isConnected) {
                return;
            }
            layer.remove();
            document.documentElement.classList.remove("response-dialog-open");
            document.body.classList.remove("response-dialog-open");
            if (chat) {
                chat.classList.remove("response-dialog-open");
            }
            if (activeResponseDialog === shell) {
                activeResponseDialog = null;
            }
            if (previousFocus && previousFocus.isConnected) {
                previousFocus.focus();
            }
            scheduleBreakReminderPresentation();
        },
    };
    activeResponseDialog = shell;
    return shell;
}

function trapDialogFocus(dialog, event) {
    if (event.key !== "Tab") {
        return;
    }
    const focusable = Array.from(dialog.querySelectorAll(
        "button:not([disabled]), textarea:not([disabled]), a[href]"
    )).filter(function (node) { return node.offsetParent !== null; });
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (!first || !last) {
        return;
    }
    if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
    }
}

function createReportCategorySelector() {
    const categories = [
        ["incorrect", "Incorrect or misleading"],
        ["harmful", "Harmful or unsafe"],
        ["privacy", "Privacy concern"],
        ["spam", "Spam"],
        ["copyright", "Copyright concern"],
        ["other", "Other"],
    ];
    const selectorId = `reportCategoryList-${++responseDialogSequence}`;
    const field = document.createElement("div");
    field.className = "report-category-field";
    const label = document.createElement("span");
    label.id = `${selectorId}-label`;
    label.className = "report-category-label";
    label.textContent = "Category";
    const value = document.createElement("input");
    value.type = "hidden";
    value.name = "category";
    const trigger = document.createElement("button");
    trigger.type = "button";
    trigger.className = "report-category-trigger";
    trigger.setAttribute("role", "combobox");
    trigger.setAttribute("aria-labelledby", label.id);
    trigger.setAttribute("aria-controls", selectorId);
    trigger.setAttribute("aria-haspopup", "listbox");
    trigger.setAttribute("aria-expanded", "false");
    const list = document.createElement("div");
    list.id = selectorId;
    list.className = "report-category-list";
    list.setAttribute("role", "listbox");
    list.setAttribute("aria-labelledby", label.id);
    list.hidden = true;
    let selectedIndex = 0;
    const options = categories.map(function (category, index) {
        const option = document.createElement("div");
        option.id = `${selectorId}-option-${index}`;
        option.className = "report-category-option";
        option.tabIndex = -1;
        option.setAttribute("role", "option");
        option.textContent = category[1];
        list.appendChild(option);
        option.addEventListener("click", function () { select(index, true); });
        option.addEventListener("keydown", function (event) {
            if (event.key === "ArrowDown") {
                event.preventDefault();
                move(1);
            } else if (event.key === "ArrowUp") {
                event.preventDefault();
                move(-1);
            } else if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                select(index, true);
            } else if (event.key === "Escape") {
                event.preventDefault();
                event.stopPropagation();
                close();
                trigger.focus();
            }
        });
        return option;
    });
    function sync(focusOption) {
        value.value = categories[selectedIndex][0];
        trigger.textContent = categories[selectedIndex][1];
        trigger.setAttribute("aria-activedescendant", options[selectedIndex].id);
        options.forEach(function (option, index) {
            const selected = index === selectedIndex;
            option.classList.toggle("is-selected", selected);
            option.setAttribute("aria-selected", selected ? "true" : "false");
        });
        if (focusOption) {
            options[selectedIndex].focus();
        }
    }
    function open(focusOption) {
        list.hidden = false;
        trigger.setAttribute("aria-expanded", "true");
        if (focusOption) {
            options[selectedIndex].focus();
        }
    }
    function close() {
        list.hidden = true;
        trigger.setAttribute("aria-expanded", "false");
    }
    function select(index, returnFocus) {
        selectedIndex = index;
        sync(false);
        close();
        if (returnFocus) {
            trigger.focus();
        }
    }
    function move(delta) {
        selectedIndex = (selectedIndex + delta + options.length) % options.length;
        sync(true);
    }
    trigger.addEventListener("click", function () {
        if (list.hidden) {
            open(false);
        } else {
            close();
        }
    });
    trigger.addEventListener("keydown", function (event) {
        if (event.key === "ArrowDown" || event.key === "ArrowUp") {
            event.preventDefault();
            open(true);
        } else if (event.key === "Escape") {
            event.preventDefault();
            event.stopPropagation();
            close();
        }
    });
    sync(false);
    field.append(label, value, trigger, list);
    return { element: field, value, trigger, close, isOpen: function () { return !list.hidden; } };
}

function openReportResponseDialog(message) {
    const assistantMessageId = Number(message.dataset.messageId);
    const conversationId = Number(message.dataset.conversationId || activeConversationId);
    if (!Number.isInteger(assistantMessageId) || !Number.isInteger(conversationId)) {
        return;
    }
    const shell = createResponseDialogShell(message, "report-response-dialog", "reportResponseTitle");
    const { dialog, backdrop } = shell;
    const title = document.createElement("h2");
    title.id = "reportResponseTitle";
    title.textContent = "Report this response";
    const description = document.createElement("p");
    description.textContent = "Choose a category. Veyro stores only message references and your optional note.";
    const category = createReportCategorySelector();
    const noteLabel = document.createElement("label");
    noteLabel.className = "report-response-field";
    noteLabel.textContent = "Optional note";
    const note = document.createElement("textarea");
    note.maxLength = 500;
    note.rows = 4;
    note.placeholder = "Add brief context without including passwords or sensitive data.";
    noteLabel.appendChild(note);
    const status = document.createElement("div");
    status.className = "report-response-status";
    status.setAttribute("role", "status");
    status.setAttribute("aria-live", "polite");
    const actions = document.createElement("div");
    actions.className = "report-response-actions";
    const cancel = document.createElement("button");
    cancel.type = "button";
    cancel.textContent = "Cancel";
    const submit = document.createElement("button");
    submit.type = "button";
    submit.textContent = "Submit report";
    actions.append(cancel, submit);
    dialog.append(title, description, category.element, noteLabel, status, actions);
    function closeDialog() {
        document.removeEventListener("keydown", onKeydown);
        shell.close();
    }
    function onKeydown(event) {
        if (event.key === "Escape") {
            event.preventDefault();
            if (category.isOpen()) {
                category.close();
                category.trigger.focus();
            } else {
                closeDialog();
            }
            return;
        }
        trapDialogFocus(dialog, event);
    }
    cancel.addEventListener("click", closeDialog);
    backdrop.addEventListener("pointerdown", closeDialog);
    dialog.addEventListener("pointerdown", function (event) {
        if (!category.element.contains(event.target)) {
            category.close();
        }
    });
    submit.addEventListener("click", async function () {
        submit.disabled = true;
        cancel.disabled = true;
        status.textContent = "Submitting report…";
        try {
            const response = await fetch("/report_response", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    conversation_id: conversationId,
                    assistant_message_id: assistantMessageId,
                    category: category.value.value,
                    note: note.value,
                }),
            });
            if (isUnauthorized(response)) {
                closeDialog();
                return;
            }
            const data = await response.json().catch(function () { return {}; });
            if (!response.ok) {
                throw new Error(data.error || "The report could not be submitted.");
            }
            status.textContent = "Report submitted. Thank you.";
            window.setTimeout(closeDialog, 700);
        } catch (error) {
            status.textContent = error.message || "The report could not be submitted.";
            submit.disabled = false;
            cancel.disabled = false;
        }
    });
    document.addEventListener("keydown", onKeydown);
    category.trigger.focus();
}

function openSourcesDialog(message) {
    const assistantMessageId = Number(message.dataset.messageId);
    if (!Number.isInteger(assistantMessageId)) {
        return;
    }
    const shell = createResponseDialogShell(message, "sources-response-dialog", "responseSourcesTitle");
    const { dialog, backdrop } = shell;
    const title = document.createElement("h2");
    title.id = "responseSourcesTitle";
    title.textContent = "Sources";
    const description = document.createElement("p");
    description.textContent = "External sources used to provide web search context for this response.";
    const content = document.createElement("div");
    content.className = "response-sources-list";
    content.setAttribute("aria-live", "polite");
    content.textContent = "Loading sources…";
    const actions = document.createElement("div");
    actions.className = "report-response-actions";
    const close = document.createElement("button");
    close.type = "button";
    close.textContent = "Close";
    actions.appendChild(close);
    dialog.append(title, description, content, actions);
    function closeDialog() {
        document.removeEventListener("keydown", onKeydown);
        shell.close();
    }
    function onKeydown(event) {
        if (event.key === "Escape") {
            event.preventDefault();
            closeDialog();
            return;
        }
        trapDialogFocus(dialog, event);
    }
    close.addEventListener("click", closeDialog);
    backdrop.addEventListener("pointerdown", closeDialog);
    document.addEventListener("keydown", onKeydown);
    close.focus();
    fetch(`/api/messages/${assistantMessageId}/sources`)
        .then(async function (response) {
            if (isUnauthorized(response)) {
                closeDialog();
                return null;
            }
            const data = await response.json().catch(function () { return {}; });
            if (!response.ok) {
                throw new Error(data.error || "Sources could not be loaded.");
            }
            return Array.isArray(data.sources) ? data.sources : [];
        })
        .then(function (sources) {
            if (sources === null || !content.isConnected) {
                return;
            }
            content.replaceChildren();
            if (!sources.length) {
                content.classList.add("response-sources-empty");
                content.textContent = "No external sources were used for this response.";
                return;
            }
            sources.forEach(function (source) {
                if (!source || !isSafeExternalSourceUrl(source.url)) {
                    return;
                }
                const item = document.createElement("article");
                item.className = "response-source-item";
                const link = document.createElement("a");
                link.href = source.url;
                link.target = "_blank";
                link.rel = "noopener noreferrer";
                link.textContent = source.title || source.domain || "Source";
                const domain = document.createElement("div");
                domain.className = "response-source-domain";
                domain.textContent = source.domain || "External source";
                item.append(link, domain);
                if (source.snippet) {
                    const snippet = document.createElement("p");
                    snippet.textContent = source.snippet;
                    item.appendChild(snippet);
                }
                content.appendChild(item);
            });
            if (!content.childElementCount) {
                content.classList.add("response-sources-empty");
                content.textContent = "No external sources were used for this response.";
            }
        })
        .catch(function (error) {
            if (content.isConnected) {
                content.classList.add("response-sources-empty");
                content.textContent = error.message || "Sources could not be loaded.";
            }
        });
}

function attachmentDisplayName(attachment) {
    return attachment.display_name || attachment.file?.name || "Attachment";
}

function documentPresentation(attachment) {
    const displayName = attachmentDisplayName(attachment).toLowerCase();
    if (displayName.endsWith(".pdf")) {
        return { label: "PDF", icon: "fa-regular fa-file-pdf" };
    }
    if (displayName.endsWith(".docx")) {
        return { label: "DOCX", icon: "fa-regular fa-file-word" };
    }
    return { label: "TXT", icon: "fa-regular fa-file-lines" };
}

function createMessageAttachmentChip(attachment, position) {
    const chip = document.createElement("div");
    chip.className = `message-attachment-chip message-attachment-${attachment.kind}`;
    chip.dataset.attachmentPosition = String(position);
    const presentation = documentPresentation(attachment);
    const iconArea = document.createElement("span");
    iconArea.className = "message-attachment-icon";
    iconArea.title = presentation.label;
    const icon = document.createElement("i");
    icon.className = presentation.icon;
    icon.setAttribute("aria-hidden", "true");
    iconArea.appendChild(icon);
    const details = document.createElement("span");
    details.className = "message-attachment-details";
    const label = document.createElement("span");
    label.className = "message-attachment-name";
    label.textContent = attachmentDisplayName(attachment);
    const size = document.createElement("span");
    size.className = "message-attachment-size";
    size.textContent = formatAttachmentSize(attachment.size ?? attachment.file?.size);
    details.append(label, size);
    chip.append(iconArea, details);
    return chip;
}

function createUnavailableImageContent(attachment) {
    const content = document.createElement("span");
    content.className = "sent-image-unavailable-content";
    const icon = document.createElement("i");
    icon.className = "fa-regular fa-image";
    icon.setAttribute("aria-hidden", "true");
    const name = document.createElement("span");
    name.textContent = attachmentDisplayName(attachment);
    content.append(icon, name);
    return content;
}

function createSentImageTile(attachment, position) {
    const tile = document.createElement("div");
    tile.className = "sent-image-tile";
    tile.dataset.attachmentPosition = String(position);

    if (attachment.file) {
        const image = document.createElement("img");
        image.className = "chat-image";
        image.alt = attachmentDisplayName(attachment);
        image.addEventListener("click", function () {
            if (image.src) {
                openImageLightbox(image.src);
            }
        });
        image.addEventListener("error", function () {
            tile.classList.add("sent-image-tile-unavailable");
            tile.replaceChildren(createUnavailableImageContent(attachment));
        }, { once: true });
        const reader = new FileReader();
        reader.onload = function () {
            image.src = typeof reader.result === "string" ? reader.result : "";
        };
        reader.onerror = function () {
            tile.classList.add("sent-image-tile-unavailable");
            tile.replaceChildren(createUnavailableImageContent(attachment));
        };
        reader.readAsDataURL(attachment.file);
        tile.appendChild(image);
        return tile;
    }

    // Only safe metadata is persisted. Preserve the same count-based gallery
    // structure on history reload without inventing a URL for unavailable bytes.
    tile.classList.add("sent-image-tile-unavailable");
    tile.appendChild(createUnavailableImageContent(attachment));
    return tile;
}

function appendUserAttachments(bubble, attachments) {
    if (!attachments || !attachments.length) {
        return;
    }

    const orderedAttachments = attachments.map(function (attachment, index) {
        const position = Number.isInteger(Number(attachment.position))
            ? Number(attachment.position)
            : index;
        return { attachment, position };
    });
    const documents = orderedAttachments.filter(function (item) {
        return item.attachment.kind === "document";
    });
    const images = orderedAttachments.filter(function (item) {
        return item.attachment.kind === "image";
    });

    bubble.classList.add("has-user-attachments");

    if (documents.length) {
        const documentStack = document.createElement("div");
        documentStack.className = `user-document-stack user-document-stack-${documents.length}`;
        documentStack.setAttribute("aria-label", "Attached documents");
        documents.forEach(function (item) {
            documentStack.appendChild(
                createMessageAttachmentChip(item.attachment, item.position)
            );
        });
        bubble.appendChild(documentStack);
    }

    if (images.length) {
        const gallery = document.createElement("div");
        gallery.className = `sent-user-image-gallery sent-user-image-gallery-${images.length}`;
        gallery.setAttribute("aria-label", `Attached images: ${images.length}`);
        images.forEach(function (item) {
            gallery.appendChild(createSentImageTile(item.attachment, item.position));
        });
        bubble.appendChild(gallery);
    }
}

const COPYABLE_RESPONSE_HEADINGS = /^(?:copyable|notes?|solution|final(?:\s+(?:answer|result))?|commands?|checklist|status(?:\s+summary)?|formula(?:\s+summary)?|(?:image|video|research)?\s*prompt|template|(?:email|message)\s+draft|reusable\s+(?:instructions?|content))\s*:?\s*$/i;
const PROSE_FENCE_LABELS = new Set(["", "text", "plaintext", "plain", "markdown", "md", "prompt", "template", "notes"]);

function isLikelySourceCode(lines, language) {
    const label = String(language || "").trim().toLowerCase();
    if (!PROSE_FENCE_LABELS.has(label)) return true;
    const source = lines.join("\n");
    return /^(?:\s*(?:def|class|function|import|from|const|let|var|SELECT|INSERT|UPDATE)\b|\s*[<{][^\n]*[}>]\s*$|\s*\$\s+\S+)/mi.test(source);
}

function appendStructuredCopyableContent(parent, lines) {
    let index = 0;
    let paragraph = [];
    function flushParagraph() {
        if (!paragraph.length) return;
        const element = document.createElement("p");
        paragraph.forEach(function (line, lineIndex) {
            if (lineIndex) element.appendChild(document.createElement("br"));
            appendInlineMarkdown(element, line);
        });
        parent.appendChild(element);
        paragraph = [];
    }
    while (index < lines.length) {
        const line = lines[index];
        const heading = line.match(/^(#{1,6})\s+(.+)\s*$/);
        const unordered = line.match(/^\s*[-*+]\s+(.+)$/);
        const ordered = line.match(/^\s*\d+[.)]\s+(.+)$/);
        if (heading) {
            flushParagraph();
            const title = document.createElement(`h${Math.min(6, heading[1].length + 1)}`);
            appendInlineMarkdown(title, heading[2]);
            parent.appendChild(title);
        } else if (unordered || ordered) {
            flushParagraph();
            const list = document.createElement(unordered ? "ul" : "ol");
            const matcher = unordered ? /^\s*[-*+]\s+(.+)$/ : /^\s*\d+[.)]\s+(.+)$/;
            while (index < lines.length) {
                const item = lines[index].match(matcher);
                if (!item) break;
                const listItem = document.createElement("li");
                appendInlineMarkdown(listItem, item[1]);
                list.appendChild(listItem);
                index += 1;
            }
            parent.appendChild(list);
            continue;
        } else if (!line.trim()) {
            flushParagraph();
        } else {
            paragraph.push(line);
        }
        index += 1;
    }
    flushParagraph();
}

function safeExternalUrl(value) {
    try {
        const url = new URL(String(value || ""));
        return ["http:", "https:"].includes(url.protocol) ? url.href : null;
    } catch (_error) {
        return null;
    }
}

function appendSafeLink(parent, label, href, fallbackText = label) {
    const safeHref = safeExternalUrl(href);
    if (!safeHref) {
        parent.appendChild(document.createTextNode(fallbackText));
        return false;
    }
    const link = document.createElement("a");
    link.className = "veyro-response-link";
    link.href = safeHref;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = label;
    parent.appendChild(link);
    return true;
}

function appendInlineMarkdown(parent, text) {
    const source = String(text || "");
    const token = /(\[([^\]]+)\]\(([^\s)]+)\)|`([^`]+)`|\*\*([^*]+)\*\*|__([^_]+)__|\*([^*]+)\*|_([^_]+)_|https?:\/\/[^\s<]+)/gi;
    let cursor = 0;
    let match;
    while ((match = token.exec(source)) !== null) {
        parent.appendChild(document.createTextNode(source.slice(cursor, match.index)));
        if (match[2] !== undefined) {
            appendSafeLink(parent, match[2], match[3], match[1]);
        } else if (match[4] !== undefined) {
            const code = document.createElement("code");
            code.textContent = match[4];
            parent.appendChild(code);
        } else if (match[5] !== undefined || match[6] !== undefined) {
            const strong = document.createElement("strong");
            strong.textContent = match[5] || match[6];
            parent.appendChild(strong);
        } else if (match[7] !== undefined || match[8] !== undefined) {
            const emphasis = document.createElement("em");
            emphasis.textContent = match[7] || match[8];
            parent.appendChild(emphasis);
        } else {
            const rawUrl = match[9];
            const trimmedUrl = rawUrl.replace(/[.,;:!?]+$/, "");
            appendSafeLink(parent, trimmedUrl, trimmedUrl);
            parent.appendChild(document.createTextNode(rawUrl.slice(trimmedUrl.length)));
        }
        cursor = token.lastIndex;
    }
    parent.appendChild(document.createTextNode(source.slice(cursor)));
}

function createResponseCopyButton(label, textProvider) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "veyro-response-copy-button";
    button.title = label;
    button.setAttribute("aria-label", label);
    const icon = document.createElement("i");
    icon.className = "fa-regular fa-copy";
    icon.setAttribute("aria-hidden", "true");
    const text = document.createElement("span");
    text.textContent = label;
    button.append(icon, text);
    button.addEventListener("click", function () {
        copyMessageText(textProvider(), button);
    });
    return button;
}

function renderAssistantMarkdown(body, rawText, deliveryIntents = []) {
    const root = document.createElement("div");
    root.className = "veyro-markdown";
    const forceCopyablePresentation = Array.isArray(deliveryIntents)
        && deliveryIntents.includes("copy");
    const lines = String(rawText || "").replace(/\r\n?/g, "\n").split("\n");
    let index = 0;
    let paragraph = [];
    let activeCopyableSection = null;

    function appendBlock(element, sourceLines) {
        (activeCopyableSection ? activeCopyableSection.content : root).appendChild(element);
        if (activeCopyableSection) {
            activeCopyableSection.lines.push(...sourceLines);
        }
    }

    function flushParagraph() {
        if (!paragraph.length) return;
        const element = document.createElement("p");
        paragraph.forEach(function (line, lineIndex) {
            if (lineIndex) element.appendChild(document.createElement("br"));
            appendInlineMarkdown(element, line);
        });
        appendBlock(element, paragraph);
        paragraph = [];
    }

    while (index < lines.length) {
        const line = lines[index];
        const fence = line.match(/^```\s*([^\s`]*)\s*$/);
        const heading = line.match(/^(#{1,6})\s+(.+)\s*$/);
        const quote = line.match(/^>\s?(.*)$/);
        const unordered = line.match(/^\s*[-*+]\s+(.+)$/);
        const ordered = line.match(/^\s*\d+[.)]\s+(.+)$/);

        if (fence) {
            flushParagraph();
            const sourceLines = [line];
            const codeLines = [];
            index += 1;
            while (index < lines.length && !/^```\s*$/.test(lines[index])) {
                sourceLines.push(lines[index]);
                codeLines.push(lines[index]);
                index += 1;
            }
            if (index < lines.length) sourceLines.push(lines[index++]);
            const sourceCode = isLikelySourceCode(codeLines, fence[1]);
            const wrapper = document.createElement(sourceCode ? "div" : "section");
            wrapper.className = sourceCode ? "veyro-code-block" : "veyro-copyable-section veyro-prose-copyable";
            const header = document.createElement("div");
            header.className = sourceCode ? "veyro-code-block-header" : "veyro-copyable-section-header";
            const language = document.createElement("span");
            language.textContent = sourceCode ? (fence[1] || "Code") : (fence[1] || "Copyable content");
            header.appendChild(language);
            header.appendChild(createResponseCopyButton("Copy", function () {
                return codeLines.join("\n");
            }));
            if (sourceCode) {
                const pre = document.createElement("pre");
                const code = document.createElement("code");
                if (fence[1]) code.className = `language-${fence[1]}`;
                code.textContent = codeLines.join("\n");
                pre.appendChild(code);
                wrapper.append(header, pre);
            } else {
                const content = document.createElement("div");
                content.className = "veyro-copyable-section-content";
                appendStructuredCopyableContent(content, codeLines);
                wrapper.append(header, content);
            }
            appendBlock(wrapper, sourceLines);
            continue;
        }

        if (heading) {
            flushParagraph();
            const level = Math.min(6, heading[1].length);
            const title = heading[2].trim();
            const copyableTitle = title.replace(/^\*\*(.+)\*\*$/, "$1").trim();
            if (
                activeCopyableSection
                && level >= activeCopyableSection.level
                && !COPYABLE_RESPONSE_HEADINGS.test(copyableTitle)
            ) {
                const titleElement = document.createElement(`h${level}`);
                appendInlineMarkdown(titleElement, title);
                appendBlock(titleElement, [line]);
            } else if (COPYABLE_RESPONSE_HEADINGS.test(copyableTitle)) {
                activeCopyableSection = null;
                const section = document.createElement("section");
                section.className = "veyro-copyable-section";
                const header = document.createElement("div");
                header.className = "veyro-copyable-section-header";
                const titleElement = document.createElement(`h${level}`);
                titleElement.className = "veyro-copyable-section-title";
                appendInlineMarkdown(titleElement, title);
                const content = document.createElement("div");
                content.className = "veyro-copyable-section-content";
                const sectionState = { content, lines: [copyableTitle], level };
                header.append(
                    titleElement,
                    createResponseCopyButton("Copy", function () {
                        return sectionState.lines.join("\n").trim();
                    }),
                );
                section.append(header, content);
                root.appendChild(section);
                activeCopyableSection = sectionState;
            } else {
                activeCopyableSection = null;
                const titleElement = document.createElement(`h${level}`);
                appendInlineMarkdown(titleElement, title);
                root.appendChild(titleElement);
            }
            index += 1;
            continue;
        }

        if (quote) {
            flushParagraph();
            const blockquote = document.createElement("blockquote");
            appendInlineMarkdown(blockquote, quote[1]);
            appendBlock(blockquote, [line]);
            index += 1;
            continue;
        }

        if (unordered || ordered) {
            flushParagraph();
            const list = document.createElement(unordered ? "ul" : "ol");
            const sourceLines = [];
            const matcher = unordered
                ? /^\s*[-*+]\s+(.+)$/
                : /^\s*\d+[.)]\s+(.+)$/;
            while (index < lines.length) {
                const item = lines[index].match(matcher);
                if (!item) break;
                const listItem = document.createElement("li");
                appendInlineMarkdown(listItem, item[1]);
                list.appendChild(listItem);
                sourceLines.push(lines[index]);
                index += 1;
            }
            appendBlock(list, sourceLines);
            continue;
        }

        if (!line.trim()) {
            flushParagraph();
            if (activeCopyableSection) activeCopyableSection.lines.push("");
            index += 1;
            continue;
        }

        paragraph.push(line);
        index += 1;
    }
    flushParagraph();
    if (forceCopyablePresentation && !root.querySelector(".veyro-copyable-section")) {
        const section = document.createElement("section");
        section.className = "veyro-copyable-section veyro-prose-copyable";
        const header = document.createElement("div");
        header.className = "veyro-copyable-section-header";
        const title = document.createElement("h2");
        title.className = "veyro-copyable-section-title";
        title.textContent = "Copyable content";
        const content = document.createElement("div");
        content.className = "veyro-copyable-section-content";
        while (root.firstChild) content.appendChild(root.firstChild);
        header.append(title, createResponseCopyButton("Copy", function () {
            return String(rawText || "").trim();
        }));
        section.append(header, content);
        root.appendChild(section);
    }
    body.replaceChildren(root);
}

function appendAssistantGeneratedFiles(bubble, generatedFiles) {
    if (!Array.isArray(generatedFiles) || !generatedFiles.length) return;
    const files = generatedFiles.filter(function (generatedFile) {
        return generatedFile
            && generatedFile.mime_type === "application/pdf"
            && typeof generatedFile.url === "string"
            && /^\/generated-files\/[a-f0-9]{32}$/.test(generatedFile.url);
    });
    if (!files.length) return;

    const list = document.createElement("div");
    list.className = "assistant-generated-files";
    files.forEach(function (generatedFile) {
        const card = document.createElement("div");
        card.className = "assistant-generated-file-card";
        const icon = document.createElement("i");
        icon.className = "fa-regular fa-file-pdf";
        icon.setAttribute("aria-hidden", "true");
        const details = document.createElement("div");
        details.className = "assistant-generated-file-details";
        const label = document.createElement("strong");
        label.textContent = generatedFile.display_name || "Veyro Notes.pdf";
        const type = document.createElement("span");
        type.textContent = `PDF${Number.isFinite(generatedFile.size) ? ` • ${formatAttachmentSize(generatedFile.size)}` : ""}`;
        details.append(label, type);
        const actions = document.createElement("div");
        actions.className = "assistant-generated-file-actions";
        const open = document.createElement("a");
        open.href = generatedFile.url;
        open.target = "_blank";
        open.rel = "noopener noreferrer";
        open.textContent = "Open";
        const download = document.createElement("a");
        download.href = `${generatedFile.url}?download=1`;
        download.textContent = "Download";
        actions.append(open, download);
        card.append(icon, details, actions);
        list.appendChild(card);
    });
    bubble.appendChild(list);
}

function addMessage(sender, text, type, options = {}) {
    closeMessageActionMenu();
    const rawText = typeof text === "string" ? text : String(text || "");
    const message = document.createElement("div");
    message.className = "message " + type;
    if (Number.isInteger(Number(options.messageId))) {
        message.dataset.messageId = String(options.messageId);
    }
    if (Number.isInteger(Number(options.conversationId))) {
        message.dataset.conversationId = String(options.conversationId);
    }

    const bubble = document.createElement("div");
    bubble.className = type === "user" ? "bubble user-message-shell" : "bubble";
    if (type === "user") {
        bubble.tabIndex = 0;
        bubble.setAttribute("aria-label", "User message. Focus to show message actions.");
    }
    const name = type === "user"
        ? null
        : document.createElement("div");
    if (name) {
        name.className = "name";
        name.textContent = sender;
    }
    const caption = rawText.trim();
    const isImageFallbackLabel = [
        "ðŸ“· Image",
        "ðŸ“· Image Uploaded",
        "Image uploaded",
        "Image selected",
    ].includes(caption);
    const body = document.createElement("div");
    body.className = "text";
    const messageAttachments = Array.isArray(options.attachments)
        ? options.attachments
        : [];
    body.textContent = isImageFallbackLabel ? "" : rawText;
    if (type === "ai" && !isImageFallbackLabel) {
        renderAssistantMarkdown(body, rawText, options.deliveryIntents || []);
    }
    if (type === "user" && isImageFallbackLabel && !messageAttachments.length) {
        body.textContent = rawText;
    }
    if (!body.textContent) {
        body.style.display = "none";
    }

    if (type === "user") {
        if (["image", "video", "video_with_voice"].includes(options.mediaMode)) {
            const mode = document.createElement("div");
            mode.className = "message-media-mode";
            mode.textContent = `Generate ${mediaModeLabel(options.mediaMode)}`;
            bubble.appendChild(mode);
        }
        if (options.selectedContext && options.selectedContext.text) {
            const context = document.createElement("div");
            context.className = "message-selected-context";
            const label = document.createElement("span");
            label.className = "message-selected-context-label";
            label.textContent = "Asked about";
            const quote = document.createElement("span");
            quote.className = "message-selected-context-quote";
            quote.textContent = `“${selectedContextPreviewText(options.selectedContext.text)}”`;
            context.append(label, quote);
            bubble.appendChild(context);
        }
        if (body.textContent) {
            const textBubble = document.createElement("div");
            textBubble.className = "user-message-text-bubble";
            textBubble.appendChild(body);
            bubble.appendChild(textBubble);
        }
        appendUserAttachments(bubble, messageAttachments);
        message.appendChild(bubble);
        message._veyroUserMessageText = rawText;
        message.appendChild(createUserMessageActions(message, rawText));
        setupMobileUserLongPress(message, bubble, rawText);
    } else {
        bubble.append(name, body);
        appendAssistantGeneratedFiles(bubble, options.generatedFiles);
        message.appendChild(bubble);
    }

    if (type === "ai") {
        const assistantActions = document.createElement("div");
        assistantActions.className = "assistant-response-actions";
        assistantActions.setAttribute("aria-label", "Assistant response actions");
        const copyButton = createMessageActionButton("Copy response", "regular fa-copy");
        copyButton.addEventListener("click", function () { copyMessageText(rawText, copyButton); });
        assistantActions.appendChild(copyButton);
        const messageId = Number(options.messageId);
        const isPersistedAssistant = sender === "AI" && Number.isInteger(messageId);
        if (isPersistedAssistant) {
            const goodButton = createMessageActionButton("Good response", "solid fa-thumbs-up", options.feedback === "good");
            goodButton.dataset.feedbackRating = "good";
            goodButton.addEventListener("click", function () { submitAssistantFeedback(message, "good"); });
            const badButton = createMessageActionButton("Bad response", "solid fa-thumbs-down", options.feedback === "bad");
            badButton.dataset.feedbackRating = "bad";
            badButton.addEventListener("click", function () { submitAssistantFeedback(message, "bad"); });
            const moreButton = createMessageActionButton("More response actions", "solid fa-ellipsis");
            moreButton.dataset.regenerate = "true";
            moreButton.addEventListener("click", function () {
                showMessageActionMenu(moreButton, [
                    {
                        label: "Regenerate response",
                        run: function () { regenerateAssistantMessage(message); },
                    },
                    {
                        label: "View sources",
                        run: function () { openSourcesDialog(message); },
                    },
                    {
                        label: "Report response",
                        run: function () { openReportResponseDialog(message); },
                    },
                ]);
            });
            assistantActions.append(goodButton, badButton, moreButton);
            updateFeedbackButtons(message, options.feedback || null);
        }
        message.appendChild(assistantActions);
    }

    chat.appendChild(message);
    scrollChatToLatest();
    return message;
}

const siteAnnouncement = document.getElementById("siteAnnouncement");
const dismissAnnouncement = document.getElementById("dismissAnnouncement");
if (siteAnnouncement && dismissAnnouncement) {
    dismissAnnouncement.addEventListener("click", function () {
        siteAnnouncement.remove();
        if (typeof syncMobileViewportHeight === "function") {
            syncMobileViewportHeight();
        }
    });
}

function getChatDistanceFromLatest() {

    if (!chat) {
        return 0;
    }

    return Math.max(0, chat.scrollHeight - chat.scrollTop - chat.clientHeight);

}

function isChatGenerationActive() {

    return Boolean(
        (activeAskRequest && !activeAskRequest.finished)
        || regeneratingAssistantMessages.size
    );

}

function updateJumpToLatestState() {

    if (!jumpToLatest || !chat) {
        return;
    }

    const isAwayFromLatest = getChatDistanceFromLatest() > CHAT_LATEST_THRESHOLD_PX;
    const hasScrollableMessages = chat.scrollHeight > chat.clientHeight;
    const shouldShow = hasScrollableMessages && isAwayFromLatest;
    const isGenerating = shouldShow && isChatGenerationActive();

    jumpToLatest.hidden = !shouldShow;
    jumpToLatest.dataset.generating = String(isGenerating);
    jumpToLatest.classList.toggle("is-generating", isGenerating);

}

function scheduleJumpToLatestStateUpdate() {

    if (jumpToLatestUpdateFrame !== null) {
        return;
    }

    jumpToLatestUpdateFrame = window.requestAnimationFrame(function () {
        jumpToLatestUpdateFrame = null;
        updateJumpToLatestState();
    });

}

function jumpToLatestMessage() {

    if (!chat) {
        return;
    }

    const reduceMotion = window.matchMedia
        && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const mobile = isMobileFloatingChatActionLayout();

    if (mobile) {
        // iOS can ignore smooth element scrolling while its touch scroller and
        // VisualViewport are settling. Use the same direct #chat path as the
        // existing auto-follow helper, then reconcile once against fresh size.
        chat.scrollTop = chat.scrollHeight;
        window.requestAnimationFrame(function () {
            if (!isChatNearLatest()) {
                chat.scrollTop = chat.scrollHeight;
            }
            chatWasNearLatest = isChatNearLatest();
            scheduleJumpToLatestStateUpdate();
        });
    } else {
        chat.scrollTo({
            top: chat.scrollHeight,
            behavior: reduceMotion ? "auto" : "smooth",
        });
    }
    chatWasNearLatest = true;
    scheduleJumpToLatestStateUpdate();

}

function scrollChatToLatest(force = false) {

    if (!chat) {
        return;
    }

    if (!force && (!userPreferences.auto_scroll_latest || !chatWasNearLatest)) {
        return;
    }

    chat.scrollTop = chat.scrollHeight;
    chatWasNearLatest = true;
    scheduleJumpToLatestStateUpdate();

}

if (chat) {
    chat.addEventListener("scroll", function () {
        if (mobileKeyboardOpenAnchor?.shouldStickToBottom) {
            // A viewport-only resize is not a user decision to leave latest.
            chatWasNearLatest = true;
            return;
        }
        chatWasNearLatest = isChatNearLatest();
        scheduleJumpToLatestStateUpdate();
    }, { passive: true });
}

if (jumpToLatest) {
    jumpToLatest.addEventListener("click", jumpToLatestMessage);
}

// ======================================================
// SHOW / HIDE TYPING
// ======================================================

function showTyping(requestState) {
    closeMessageActionMenu();

    if (typing) {
        typing.dataset.requestId = String(requestState ? requestState.id : "");
        typing.style.display = "flex";
    }
    startResearchProgress(requestState?.snapshot?.deepResearchEnabled);
    scheduleJumpToLatestStateUpdate();
}

function hideTyping(requestState) {
    if (!typing) {
        return;
    }

    const requestId = requestState ? String(requestState.id) : "";
    if (!requestId || typing.dataset.requestId === requestId) {
        typing.style.display = "none";
        delete typing.dataset.requestId;
        stopResearchProgress();
    }
    scheduleJumpToLatestStateUpdate();
}

function startResearchProgress(enabled) {
    stopResearchProgress();
    if (!typingLabel) return;
    if (!enabled) {
        typingLabel.textContent = "AI is typing...";
        return;
    }
    const states = ["Searching", "Reading sources", "Comparing", "Preparing answer"];
    let index = 0;
    typingLabel.textContent = states[index];
    researchProgressTimer = window.setInterval(function () {
        index = (index + 1) % states.length;
        typingLabel.textContent = states[index];
    }, 1700);
}

function stopResearchProgress() {
    if (researchProgressTimer) {
        window.clearInterval(researchProgressTimer);
        researchProgressTimer = null;
    }
    if (typingLabel) typingLabel.textContent = "AI is typing...";
}

// The effect is state-only: each passive scroll handler changes a class only
// when the leading-edge state actually changes. Settings is intentionally not
// included because its form controls should retain ordinary scrolling.
function installTopScrollFade(container) {
    if (!container || container.closest("#settingsPanel")) return;
    let isFaded = null;
    const sync = function () {
        const next = container.scrollTop > 1;
        if (next === isFaded) return;
        isFaded = next;
        container.classList.toggle("top-scroll-fade-active", next);
    };
    container.addEventListener("scroll", sync, { passive: true });
    sync();
}

installTopScrollFade(chat);
installTopScrollFade(recentChats);
installTopScrollFade(historyList);

// ======================================================
// AUTH / API ERROR HANDLING
// ======================================================

let authRedirecting = false;
let askInFlight = false;
let pendingRateLimitedRequest = null;
let rateLimitNotice = null;
let activeAskRequest = null;
let nextAskRequestId = 1;
const ASK_REQUEST_TIMEOUT_MS = 28_000;
const ASK_TERMINAL_STATE = Object.freeze({
    PENDING: "pending",
    SUCCESS: "success",
    VALIDATION_ERROR: "validation_error",
    RETRYABLE_ERROR: "retryable_error",
    ABORTED: "aborted",
});

function createImmutableRequestSnapshot(message, attachments, selectedResponseMode) {
    return Object.freeze({
        message,
        attachments: Object.freeze(attachments.slice()),
        responseMode: normaliseResponseMode(selectedResponseMode),
        thinkEnabled: Boolean(userPreferences.think_enabled),
        deepResearchEnabled: Boolean(userPreferences.deep_research_enabled),
        selectedContext: composerSelectedContext
            ? Object.freeze({ ...composerSelectedContext })
            : null,
    });
}

function showSettingsError(message = "") {
    if (!settingsError) return;
    settingsError.textContent = message;
    settingsError.hidden = !message;
}

function showSubscriptionError(message = "") {
    if (!subscriptionError) return;
    subscriptionError.textContent = message;
    subscriptionError.hidden = !message;
}

function currentSubscriptionPlan() {
    if (!currentSubscriptionState || !Array.isArray(currentSubscriptionState.plans)) {
        return null;
    }
    return currentSubscriptionState.plans.find(function (plan) {
        return plan.code === currentSubscriptionState.current_plan;
    }) || null;
}

function getSubscriptionActionState(subscriptionState) {
    const serverAction = subscriptionState?.top_action;
    if (
        serverAction
        && typeof serverAction.visible === "boolean"
        && typeof serverAction.label === "string"
    ) {
        return serverAction;
    }

    const planCode = subscriptionState?.current_plan;
    if (planCode === "free") {
        return { visible: true, label: "Buy Subscription" };
    }
    if (planCode === "starter" || planCode === "plus") {
        return { visible: true, label: "Upgrade" };
    }
    if (planCode === "pro") {
        return { visible: true, label: "Manage Plan" };
    }
    return { visible: false, label: "" };
}

function formatSubscriptionPrice(plan, compact = false) {
    const price = Number(plan?.price_monthly_inr);
    if (!Number.isFinite(price)) return "—";
    const amount = `₹${price.toLocaleString("en-IN")}`;
    return price === 0 ? amount : `${amount}${compact ? "/month" : " / month"}`;
}

function formatSubscriptionLimit(limit) {
    if (!limit || typeof limit !== "object") return "Not configured";
    if (limit.kind === "descriptive") return String(limit.label || "Not configured");
    if (limit.kind !== "numeric") return "Not configured";

    const value = Number(limit.value);
    if (!Number.isFinite(value) || !limit.unit || !limit.period) {
        return "Not configured";
    }
    const unit = limit.unit === "hour" ? "hr" : "";
    const amount = unit ? `${value} ${unit}` : String(value);
    const rendered = `${amount} / ${limit.period}`;
    return limit.fair_use_ceiling ? `${rendered} fair-use ceiling` : rendered;
}

function createSubscriptionLimitList(plan, className = "subscription-limit-list") {
    const list = document.createElement("dl");
    list.className = className;
    const features = Array.isArray(currentSubscriptionState?.features)
        ? currentSubscriptionState.features
        : [];
    features.forEach(function (feature) {
        const term = document.createElement("dt");
        term.textContent = feature.name;
        const detail = document.createElement("dd");
        detail.textContent = formatSubscriptionLimit(plan?.limits?.[feature.code]);
        list.append(term, detail);
    });
    return list;
}

function renderSettingsSubscriptionLimits(plan) {
    if (!settingsSubscriptionLimits) return;
    settingsSubscriptionLimits.replaceChildren(createSubscriptionLimitList(plan, "settings-limits-list"));
}

function renderSubscriptionCards() {
    if (!subscriptionPlanCards || !currentSubscriptionState) return;
    subscriptionPlanCards.replaceChildren();
    currentSubscriptionState.plans.forEach(function (plan) {
        const card = document.createElement("article");
        const isCurrent = plan.code === currentSubscriptionState.current_plan;
        card.className = "subscription-plan-card";
        card.classList.toggle("is-current", isCurrent);

        const heading = document.createElement("h3");
        heading.textContent = plan.name;
        const price = document.createElement("p");
        price.className = "subscription-plan-price";
        price.textContent = formatSubscriptionPrice(plan, true);
        const description = document.createElement("p");
        description.className = "subscription-plan-description";
        description.textContent = plan.short_description || "";
        const limits = createSubscriptionLimitList(plan);
        const action = document.createElement("button");
        action.type = "button";
        action.className = isCurrent
            ? "subscription-current-button"
            : "subscription-select-button";
        action.textContent = isCurrent ? "Current plan" : `Select ${plan.name}`;
        action.disabled = isCurrent || subscriptionChangeInFlight;
        action.setAttribute("aria-current", isCurrent ? "true" : "false");
        if (!isCurrent) {
            action.addEventListener("click", function () {
                openSubscriptionConfirmation(plan.code);
            });
        }
        card.append(heading, price, description, limits, action);
        subscriptionPlanCards.append(card);
    });
}

function renderSubscriptionUi() {
    const plan = currentSubscriptionPlan();
    if (!plan) return;
    const isFree = plan.code === "free";
    const topAction = getSubscriptionActionState(currentSubscriptionState);
    if (subscriptionButton) subscriptionButton.hidden = !topAction.visible;
    if (subscriptionTopLabel) subscriptionTopLabel.textContent = topAction.label;
    if (subscriptionButton) {
        const viewingLimits = topAction.label === "Limits";
        subscriptionButton.title = viewingLimits ? "View subscription limits" : "Manage subscription";
        subscriptionButton.setAttribute("aria-label", subscriptionButton.title);
    }
    if (sidebarPlanLabel) sidebarPlanLabel.textContent = plan.name;
    if (settingsCurrentPlan) settingsCurrentPlan.textContent = plan.name;
    if (settingsAccountPlan) settingsAccountPlan.textContent = plan.name;
    if (settingsCurrentPrice) settingsCurrentPrice.textContent = formatSubscriptionPrice(plan);
    if (settingsPaymentStatus) {
        settingsPaymentStatus.textContent = isFree
            ? "No payment connection is needed for Free"
            : "Not connected yet";
    }
    renderSettingsSubscriptionLimits(plan);
    renderSubscriptionCards();
}

async function loadSubscriptionState() {
    try {
        const response = await fetch("/api/subscription");
        if (isUnauthorized(response)) return;
        if (!response.ok) throw new Error("subscription_load_failed");
        const data = await response.json();
        if (!data || !Array.isArray(data.plans) || !data.current_plan) {
            throw new Error("subscription_payload_invalid");
        }
        currentSubscriptionState = data;
        if (data.subscription_limit_hit !== true) {
            activeSubscriptionLimitHit = null;
        }
        renderSubscriptionUi();
        showSubscriptionError("");
    } catch (error) {
        console.error("SUBSCRIPTION LOAD ERROR:", error);
        showSubscriptionError("Could not load subscription details. Please try again.");
    }
}

const SUBSCRIPTION_LIMIT_REACHED_CODE = "subscription_limit_reached";
const SUBSCRIPTION_LIMIT_DIALOG_DEDUPE_MS = 3 * 60 * 1000;
const SUBSCRIPTION_LIMIT_FEATURES = Object.freeze({
    chat: "Chat",
    voice: "Voice",
    image_generation: "Image generation",
    screen_guide: "Screen Guide",
});
const SUBSCRIPTION_LIMIT_PLANS = new Set(["free", "starter", "plus", "pro"]);

function normaliseSubscriptionLimitError(responsePayload) {
    const error = responsePayload?.error;
    if (!error || typeof error !== "object" || error.code !== SUBSCRIPTION_LIMIT_REACHED_CODE) {
        return null;
    }
    const feature = typeof error.feature === "string" ? error.feature : "";
    const plan = typeof error.plan === "string" ? error.plan : "";
    const rawLimit = error.limit;
    if (
        !Object.hasOwn(SUBSCRIPTION_LIMIT_FEATURES, feature) ||
        !SUBSCRIPTION_LIMIT_PLANS.has(plan) ||
        !rawLimit ||
        typeof rawLimit !== "object" ||
        !Number.isInteger(rawLimit.value) ||
        rawLimit.value <= 0 ||
        !["hour", "generation"].includes(rawLimit.unit) ||
        !["day", "week"].includes(rawLimit.period)
    ) {
        return null;
    }
    const resetAt = typeof error.reset_at === "string" && Number.isFinite(Date.parse(error.reset_at))
        ? error.reset_at
        : null;
    return {
        feature,
        featureName: SUBSCRIPTION_LIMIT_FEATURES[feature],
        plan,
        limit: {
            value: rawLimit.value,
            unit: rawLimit.unit,
            period: rawLimit.period,
            fairUseCeiling: rawLimit.fair_use_ceiling === true,
        },
        resetAt,
        key: `${plan}:${feature}:${resetAt || "current"}`,
    };
}

function formatSubscriptionLimitMetadata(limit) {
    const unit = limit.unit === "hour" ? "hr" : "";
    const amount = unit ? `${limit.value} ${unit}` : String(limit.value);
    const value = `${amount} / ${limit.period}`;
    return limit.fairUseCeiling ? `${value} fair-use ceiling` : value;
}

function buildSubscriptionLimitDescription(model) {
    if (model.plan === "free") {
        return `You've reached the ${model.featureName} allowance included with your Free plan.`;
    }
    if (model.plan === "pro") {
        const unit = model.limit.unit === "hour" ? "hr" : "";
        const amount = unit ? `${model.limit.value} ${unit}` : String(model.limit.value);
        const limitText = `${amount} / ${model.limit.period}`;
        return `You've reached the Pro plan's ${limitText} ${model.featureName} ${
            model.limit.fairUseCeiling ? "fair-use ceiling" : "allowance"
        }.`;
    }
    return `You've reached the current ${model.featureName} allowance for your ${
        model.plan === "starter" ? "Starter" : "Plus"
    } plan.`;
}

function subscriptionLimitResetText(resetAt) {
    if (!resetAt) {
        return "Your allowance will become available again after the current usage period resets.";
    }
    const resetDate = new Date(resetAt);
    if (Number.isNaN(resetDate.getTime())) {
        return "Your allowance will become available again after the current usage period resets.";
    }
    return `Resets ${resetDate.toLocaleString()}.`;
}

function isAnotherSubscriptionLimitModalOpen() {
    if (activeResponseDialog) return true;
    return Array.from(document.querySelectorAll('[role="dialog"], [role="alertdialog"]')).some(function (dialog) {
        return dialog !== subscriptionLimitDialog && !dialog.hidden && dialog.getClientRects().length > 0;
    });
}

function showSubscriptionLimitNotice(model) {
    if (!subscriptionLimitNotice) return;
    subscriptionLimitNotice.textContent = `${model.featureName} remains unavailable until its current usage period resets.`;
    subscriptionLimitNotice.hidden = false;
    if (subscriptionLimitNoticeTimer) window.clearTimeout(subscriptionLimitNoticeTimer);
    subscriptionLimitNoticeTimer = window.setTimeout(function () {
        subscriptionLimitNotice.hidden = true;
    }, 6000);
}

function renderSubscriptionLimitDialog(model) {
    if (!subscriptionLimitTitle || !subscriptionLimitDescription || !subscriptionLimitValue || !subscriptionLimitReset || !subscriptionLimitPrimary) {
        return;
    }
    const isPro = model.plan === "pro";
    subscriptionLimitTitle.textContent = `${model.featureName} ${
        isPro && model.limit.fairUseCeiling ? "fair-use limit" : "limit"
    } reached`;
    subscriptionLimitDescription.textContent = buildSubscriptionLimitDescription(model);
    subscriptionLimitValue.textContent = formatSubscriptionLimitMetadata(model.limit);
    subscriptionLimitValue.hidden = false;
    subscriptionLimitReset.textContent = subscriptionLimitResetText(model.resetAt);
    subscriptionLimitPrimary.textContent = isPro ? "View limits" : model.plan === "free" ? "View plans" : "Upgrade";
}

function requestSubscriptionLimitDialogPresentation() {
    const model = pendingSubscriptionLimitDialog;
    if (!model || !subscriptionLimitDialog || !subscriptionLimitDialog.hidden) return;
    if (isAnotherSubscriptionLimitModalOpen()) return;
    pendingSubscriptionLimitDialog = null;
    renderSubscriptionLimitDialog(model);
    subscriptionLimitPreviousFocus = document.activeElement;
    subscriptionLimitDialog.hidden = false;
    window.requestAnimationFrame(function () { subscriptionLimitPrimary?.focus(); });
}

function scheduleSubscriptionLimitDialogPresentation() {
    window.setTimeout(requestSubscriptionLimitDialogPresentation, 0);
}

function closeSubscriptionLimitDialog({ restoreFocus = true } = {}) {
    if (!subscriptionLimitDialog || subscriptionLimitDialog.hidden) return;
    subscriptionLimitDialog.hidden = true;
    if (restoreFocus && subscriptionLimitPreviousFocus && subscriptionLimitPreviousFocus.isConnected) {
        subscriptionLimitPreviousFocus.focus();
    }
    subscriptionLimitPreviousFocus = null;
    scheduleBreakReminderPresentation();
}

function clearSubscriptionLimitState() {
    pendingSubscriptionLimitDialog = null;
    activeSubscriptionLimitHit = null;
    lastSubscriptionLimitDialogKey = null;
    lastSubscriptionLimitDialogAt = 0;
    if (subscriptionLimitNoticeTimer) window.clearTimeout(subscriptionLimitNoticeTimer);
    if (subscriptionLimitNotice) subscriptionLimitNotice.hidden = true;
    closeSubscriptionLimitDialog({ restoreFocus: false });
    renderSubscriptionUi();
}

function handleSubscriptionLimitReached(responsePayload) {
    const model = normaliseSubscriptionLimitError(responsePayload);
    if (!model) return false;
    const currentPlan = currentSubscriptionState?.current_plan;
    // A response for an earlier plan selection is stale and must not change UI.
    if (currentPlan && currentPlan !== model.plan) return true;

    if (model.plan === "pro") {
        activeSubscriptionLimitHit = {
            plan: model.plan,
            feature: model.feature,
            resetAt: model.resetAt,
        };
        renderSubscriptionUi();
    }

    const now = Date.now();
    if (
        model.key === lastSubscriptionLimitDialogKey &&
        now - lastSubscriptionLimitDialogAt < SUBSCRIPTION_LIMIT_DIALOG_DEDUPE_MS
    ) {
        showSubscriptionLimitNotice(model);
        return true;
    }
    lastSubscriptionLimitDialogKey = model.key;
    lastSubscriptionLimitDialogAt = now;
    pendingSubscriptionLimitDialog = model;
    requestSubscriptionLimitDialogPresentation();
    return true;
}

function openSubscriptionLimitPrimaryAction() {
    const model = activeSubscriptionLimitHit || pendingSubscriptionLimitDialog;
    closeSubscriptionLimitDialog({ restoreFocus: false });
    if (model?.plan === "pro") {
        openSettingsPanel("limits");
    } else {
        openSubscriptionPanel();
    }
}

if (subscriptionLimitCloseIcon) subscriptionLimitCloseIcon.addEventListener("click", closeSubscriptionLimitDialog);
if (subscriptionLimitClose) subscriptionLimitClose.addEventListener("click", closeSubscriptionLimitDialog);
if (subscriptionLimitPrimary) subscriptionLimitPrimary.addEventListener("click", openSubscriptionLimitPrimaryAction);
document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && subscriptionLimitDialog && !subscriptionLimitDialog.hidden) {
        event.preventDefault();
        closeSubscriptionLimitDialog();
        return;
    }
    if (event.key === "Tab" && subscriptionLimitDialog && !subscriptionLimitDialog.hidden) {
        trapDialogFocus(subscriptionLimitDialog, event);
    }
});

function closeSubscriptionConfirmation() {
    if (!subscriptionConfirmDialog) return;
    subscriptionConfirmDialog.hidden = true;
    pendingSubscriptionPlanCode = null;
    subscriptionConfirmAction && (subscriptionConfirmAction.disabled = false);
    scheduleBreakReminderPresentation();
}

function openSubscriptionConfirmation(planCode) {
    const plan = currentSubscriptionState?.plans?.find(function (candidate) {
        return candidate.code === planCode;
    });
    if (!plan || plan.code === currentSubscriptionState.current_plan || !subscriptionConfirmDialog) return;

    pendingSubscriptionPlanCode = plan.code;
    if (subscriptionConfirmTitle) subscriptionConfirmTitle.textContent = `Switch to ${plan.name}?`;
    if (subscriptionConfirmPrice) subscriptionConfirmPrice.textContent = formatSubscriptionPrice(plan, true);
    if (subscriptionConfirmDescription) {
        subscriptionConfirmDescription.textContent = plan.code === "free"
            ? "This will make Free your current plan. Payments are not connected yet."
            : "Payments are not connected yet. No payment will be charged. This selection is for testing.";
    }
    if (subscriptionConfirmAction) subscriptionConfirmAction.textContent = `Select ${plan.name}`;
    subscriptionConfirmDialog.hidden = false;
    window.requestAnimationFrame(function () { subscriptionConfirmAction?.focus(); });
}

function closeSubscriptionPanel() {
    closeSubscriptionConfirmation();
    if (!subscriptionPanel) return;
    subscriptionPanel.hidden = true;
    subscriptionButton?.setAttribute("aria-expanded", "false");
    scheduleBreakReminderPresentation();
}

function openSubscriptionPanel() {
    if (!subscriptionPanel) return;
    closeAppearancePanel();
    closeSettingsPanel();
    subscriptionPanel.hidden = false;
    subscriptionButton?.setAttribute("aria-expanded", "true");
    showSubscriptionError("");
    renderSubscriptionUi();
    window.requestAnimationFrame(function () { subscriptionClose?.focus(); });
}

async function saveSubscriptionSelection() {
    const planCode = pendingSubscriptionPlanCode;
    if (!planCode || subscriptionChangeInFlight) return;
    subscriptionChangeInFlight = true;
    if (subscriptionConfirmAction) subscriptionConfirmAction.disabled = true;
    showSubscriptionError("");
    try {
        const response = await fetch("/api/subscription", {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ plan: planCode }),
        });
        if (isUnauthorized(response)) return;
        if (!response.ok) throw new Error("subscription_save_failed");
        const data = await response.json();
        if (!data || !Array.isArray(data.plans) || !data.current_plan) {
            throw new Error("subscription_payload_invalid");
        }
        currentSubscriptionState = data;
        clearSubscriptionLimitState();
        closeSubscriptionConfirmation();
        renderSubscriptionUi();
    } catch (error) {
        console.error("SUBSCRIPTION SAVE ERROR:", error);
        showSubscriptionError("Could not change your plan. Please try again.");
    } finally {
        subscriptionChangeInFlight = false;
        if (subscriptionConfirmAction) subscriptionConfirmAction.disabled = false;
        renderSubscriptionCards();
    }
}

function renderUserPreferences() {
    document.querySelectorAll("[data-setting]").forEach(function (control) {
        const key = control.dataset.setting;
        if (Object.hasOwn(userPreferences, key) && control.type === "checkbox") {
            control.checked = Boolean(userPreferences[key]);
        }
    });
    applyInterfaceSizing();
    renderThinkUi();
    renderDeepResearchUi();
}

function normaliseInterfaceSize(value) {
    return INTERFACE_SIZE_VALUES.includes(value) ? value : "default";
}

function applyInterfaceSizing() {
    const textSize = normaliseInterfaceSize(userPreferences.text_size);
    const iconSize = normaliseInterfaceSize(userPreferences.icon_size);
    const root = document.documentElement;
    root.dataset.textSize = textSize;
    root.dataset.iconSize = iconSize;
    document.querySelectorAll("[data-size-setting]").forEach(function (control) {
        const selected = control.dataset.sizeValue === userPreferences[control.dataset.sizeSetting];
        control.classList.toggle("active", selected);
        control.setAttribute("aria-pressed", String(selected));
    });
}

function renderThinkUi() {
    const enabled = Boolean(userPreferences.think_enabled);
    if (thinkToggle) {
        thinkToggle.classList.toggle("is-active", enabled);
        thinkToggle.setAttribute("aria-checked", String(enabled));
    }
    if (thinkStateLabel) thinkStateLabel.textContent = enabled ? "On" : "Off";
}

function toggleThink() {
    if (!thinkToggle || savingSettings.has("think_enabled")) return;
    saveUserPreference("think_enabled", !userPreferences.think_enabled, thinkToggle);
    closeSkillsPanel();
}

function renderDeepResearchUi() {
    const enabled = Boolean(userPreferences.deep_research_enabled);
    if (deepResearchToggle) {
        deepResearchToggle.classList.toggle("is-active", enabled);
        deepResearchToggle.setAttribute("aria-checked", String(enabled));
    }
    if (deepResearchStateLabel) deepResearchStateLabel.textContent = enabled ? "On" : "Off";
}

function toggleDeepResearch() {
    if (!deepResearchToggle || savingSettings.has("deep_research_enabled")) return;
    saveUserPreference(
        "deep_research_enabled",
        !userPreferences.deep_research_enabled,
        deepResearchToggle,
    );
    closeSkillsPanel();
}

async function loadUserPreferences() {
    try {
        const response = await fetch("/api/settings");
        if (isUnauthorized(response)) return;
        if (!response.ok) throw new Error("settings_load_failed");
        const data = await response.json();
        if (!data?.preferences || typeof data.preferences !== "object") {
            throw new Error("settings_payload_invalid");
        }
        userPreferences = { ...DEFAULT_USER_PREFERENCES, ...data.preferences };
        renderUserPreferences();
        showSettingsError("");
    } catch (error) {
        console.error("SETTINGS LOAD ERROR:", error);
        renderUserPreferences();
        showSettingsError("Could not load saved settings. Using safe defaults.");
    }
}

function setProfileStatus(message = "", state = "") {
    if (!profileDisplayNameStatus) return;
    profileDisplayNameStatus.textContent = message;
    if (state) {
        profileDisplayNameStatus.dataset.state = state;
    } else {
        delete profileDisplayNameStatus.dataset.state;
    }
}

function renderProfile(profile) {
    if (!profile || typeof profile.display_name !== "string") return;
    currentProfile = profile;
    const displayName = profile.display_name;
    const initials = typeof profile.initials === "string" ? profile.initials : "";
    [sidebarProfileName, settingsProfileName].forEach(function (element) {
        if (element) element.textContent = displayName;
    });
    [sidebarProfileAvatar, settingsProfileAvatar].forEach(function (element) {
        if (element) element.textContent = initials;
    });
    if (settingsProfileEmail && typeof profile.email === "string") {
        settingsProfileEmail.textContent = profile.email || "Veyro account";
    }
    if (profileEmail && typeof profile.email === "string") profileEmail.value = profile.email;
    if (profileDisplayName && document.activeElement !== profileDisplayName) {
        profileDisplayName.value = displayName;
    }
}

async function loadUserProfile() {
    try {
        const response = await fetch("/api/profile");
        if (isUnauthorized(response)) return;
        const data = await response.json().catch(function () { return {}; });
        if (!response.ok || !data.profile) throw new Error("profile_load_failed");
        renderProfile(data.profile);
        setProfileStatus("");
    } catch (error) {
        console.error("PROFILE LOAD ERROR:", error);
        setProfileStatus("Could not load your profile.", "error");
    }
}

async function saveUserProfile(event) {
    event.preventDefault();
    if (!profileDisplayName || profileSaveInFlight) return;
    const displayName = profileDisplayName.value.trim();
    if (!displayName) {
        setProfileStatus("Display name cannot be blank.", "error");
        profileDisplayName.focus();
        return;
    }
    if (displayName.length > 80) {
        setProfileStatus("Display name must be 80 characters or fewer.", "error");
        return;
    }
    profileSaveInFlight = true;
    if (profileDisplayNameSave) {
        profileDisplayNameSave.disabled = true;
        profileDisplayNameSave.textContent = "Saving…";
    }
    setProfileStatus("");
    try {
        const response = await fetch("/api/profile", {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ display_name: displayName }),
        });
        if (isUnauthorized(response)) return;
        const data = await response.json().catch(function () { return {}; });
        if (!response.ok || !data.profile) {
            throw new Error(data.error || "profile_save_failed");
        }
        renderProfile(data.profile);
        setProfileStatus("Saved.", "success");
    } catch (error) {
        console.error("PROFILE SAVE ERROR:", error);
        setProfileStatus(error.message || "Could not save your display name.", "error");
    } finally {
        profileSaveInFlight = false;
        if (profileDisplayNameSave) {
            profileDisplayNameSave.disabled = false;
            profileDisplayNameSave.textContent = "Save name";
        }
    }
}

async function saveUserPreference(key, value, control) {
    if (!Object.hasOwn(DEFAULT_USER_PREFERENCES, key) || savingSettings.has(key)) return;
    const previous = userPreferences[key];
    userPreferences[key] = value;
    renderUserPreferences();
    savingSettings.add(key);
    if (control) control.disabled = true;
    showSettingsError("");
    try {
        const response = await fetch("/api/settings", {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ [key]: value }),
        });
        if (isUnauthorized(response)) return;
        if (!response.ok) throw new Error("settings_save_failed");
        const data = await response.json();
        if (!data?.preferences || typeof data.preferences !== "object") {
            throw new Error("settings_payload_invalid");
        }
        userPreferences = { ...DEFAULT_USER_PREFERENCES, ...data.preferences };
        renderUserPreferences();
    } catch (error) {
        console.error("SETTINGS SAVE ERROR:", error);
        userPreferences[key] = previous;
        renderUserPreferences();
        showSettingsError("Could not save that setting. Please try again.");
    } finally {
        savingSettings.delete(key);
        if (control) control.disabled = false;
    }
}

function closeSettingsPanel() {
    if (!settingsPanel) return;
    settingsPanel.hidden = true;
    settingsBtn?.setAttribute("aria-expanded", "false");
    scheduleBreakReminderPresentation();
}

async function openSettingsPanel(initialSection = null) {
    if (!settingsPanel) return;
    closeAppearancePanel();
    settingsPanel.hidden = false;
    settingsBtn?.setAttribute("aria-expanded", "true");
    await Promise.all([loadUserPreferences(), loadUserProfile()]);
    window.requestAnimationFrame(function () { settingsClose?.focus(); });
    if (initialSection === "account" && settingsAccountSection) {
        window.requestAnimationFrame(function () {
            settingsAccountSection.scrollIntoView({ block: "start" });
            settingsAccountSection.focus({ preventScroll: true });
        });
    }
    if (initialSection === "limits" && settingsLimitsSection) {
        window.requestAnimationFrame(function () {
            settingsLimitsSection.scrollIntoView({ block: "start" });
            settingsLimitsSection.focus({ preventScroll: true });
        });
    }
}

function detachComposerAttachmentsForRequest() {
    const attachments = composerAttachments.slice();
    composerAttachments = [];
    resetAttachmentInputs();
    showAttachmentError("");
    renderComposerAttachments();
    return attachments;
}

function restoreRetryableRequestSnapshot(requestState) {
    if (
        !requestState
        || !requestState.snapshot
        || requestState.snapshotRestored
        || requestState.cancelled
        || requestState.terminalState !== ASK_TERMINAL_STATE.RETRYABLE_ERROR
    ) {
        return;
    }
    composerAttachments = requestState.snapshot.attachments.slice();
    requestState.snapshotRestored = true;
    if (input) {
        input.value = requestState.snapshot.message;
    }
    resetAttachmentInputs();
    renderComposerAttachments();
}

function restoreSelectedContextAfterFailedSend(requestState) {
    if (
        !requestState
        || !requestState.snapshot
        || requestState.cancelled
        || !requestState.snapshot.selectedContext
    ) {
        return;
    }
    attachSelectedContext(requestState.snapshot.selectedContext);
}

function clearSelectedContextForSentMessage(selectedContext) {
    if (
        !composerSelectedContext
        || !selectedContext
        || composerSelectedContext.message_id !== selectedContext.message_id
        || composerSelectedContext.text !== selectedContext.text
    ) {
        return;
    }
    clearSelectedContext();
}

function releaseRequestAttachments(requestState) {
    if (!requestState || !requestState.snapshot || requestState.attachmentsReleased) {
        return;
    }
    requestState.snapshot.attachments.forEach(revokeAttachmentPreview);
    requestState.attachmentsReleased = true;
}

function setAskTerminalState(requestState, terminalState) {
    if (!requestState || requestState.terminalState !== ASK_TERMINAL_STATE.PENDING) {
        return;
    }
    requestState.terminalState = terminalState;
}

function removeOptimisticUserMessage(requestState) {
    const element = requestState ? requestState.element : null;
    if (element && element.isConnected) {
        element.remove();
        scheduleJumpToLatestStateUpdate();
    }
}

function validationAttachmentIndex(requestState, data, status) {
    const attachments = requestState.snapshot.attachments;
    const suppliedIndex = Number(data.invalid_attachment_index);
    if (
        data.invalid_attachment_index !== null
        && data.invalid_attachment_index !== undefined
        && Number.isInteger(suppliedIndex)
        && suppliedIndex >= 0
        && suppliedIndex < attachments.length
    ) {
        return suppliedIndex;
    }

    if (typeof data.invalid_attachment_name === "string") {
        const suppliedName = data.invalid_attachment_name.trim().toLowerCase();
        const namedIndex = attachments.findIndex(function (attachment) {
            return (attachment.file?.name || "").trim().toLowerCase() === suppliedName;
        });
        if (namedIndex >= 0) {
            return namedIndex;
        }
    }

    // Flask cannot safely parse an over-limit multipart body. The final item
    // is the one that crosses the bounded aggregate limit in normal UI order.
    return status === 413 && attachments.length ? attachments.length - 1 : -1;
}

function applyAttachmentValidationError(requestState, data, status) {
    const invalidIndex = validationAttachmentIndex(requestState, data, status);
    const remainingAttachments = [];

    requestState.snapshot.attachments.forEach(function (attachment, index) {
        if (index === invalidIndex) {
            revokeAttachmentPreview(attachment);
            return;
        }
        remainingAttachments.push(attachment);
    });

    composerAttachments = remainingAttachments;
    requestState.validationComposerApplied = true;
    if (input) {
        input.value = requestState.snapshot.message;
    }
    resetAttachmentInputs();
    renderComposerAttachments();
    showAttachmentError(data.error || "Please remove the invalid attachment and try again.");
    removeOptimisticUserMessage(requestState);
    pendingRateLimitedRequest = null;
}

function finishAskRequest(requestState) {
    if (!requestState || requestState.finished) {
        return;
    }
    requestState.finished = true;
    if (requestState.timeoutId) {
        window.clearTimeout(requestState.timeoutId);
        requestState.timeoutId = null;
    }

    if (requestState.terminalState === ASK_TERMINAL_STATE.RETRYABLE_ERROR) {
        restoreRetryableRequestSnapshot(requestState);
    } else if (
        requestState.terminalState !== ASK_TERMINAL_STATE.VALIDATION_ERROR
        || !requestState.validationComposerApplied
    ) {
        releaseRequestAttachments(requestState);
    }

    if (requestState.terminalState !== ASK_TERMINAL_STATE.SUCCESS) {
        restoreSelectedContextAfterFailedSend(requestState);
    }

    if (requestState.terminalState === ASK_TERMINAL_STATE.SUCCESS) {
        showAttachmentError("");
        resetAttachmentInputs();
    }

    if (activeAskRequest === requestState) {
        hideTyping(requestState);
        activeAskRequest = null;
        askInFlight = false;
        if (sendBtn) {
            sendBtn.classList.remove("is-sending");
            sendBtn.disabled = false;
        }
    }
    scheduleJumpToLatestStateUpdate();
    requestState.snapshot = null;
    requestState.element = null;
}

function abortActiveAskRequest() {
    const requestState = activeAskRequest;
    if (!requestState) {
        return;
    }
    requestState.cancelled = true;
    setAskTerminalState(requestState, ASK_TERMINAL_STATE.ABORTED);
    if (requestState.controller) {
        requestState.controller.abort();
    }
    finishAskRequest(requestState);
}

function showUpstreamRateLimitError(message, retryAfter) {

    const retrySuffix = Number.isInteger(retryAfter)
        ? ` Try again in ${retryAfter} second${retryAfter === 1 ? "" : "s"}.`
        : "";
    const text = message + retrySuffix;

    if (rateLimitNotice && rateLimitNotice.isConnected) {
        const body = rateLimitNotice.querySelector(".text");
        if (body) {
            body.textContent = text;
        }
        return;
    }

    rateLimitNotice = addMessage("System", text, "ai");

}

function clearUpstreamRateLimitError() {

    if (rateLimitNotice && rateLimitNotice.isConnected) {
        rateLimitNotice.remove();
    }

    rateLimitNotice = null;

}

function redirectToLogin() {

    if (authRedirecting) {
        return;
    }

    authRedirecting = true;
    window.location.href = "/login";

}

function isUnauthorized(res) {

    if (res.status === 401) {
        redirectToLogin();
        return true;
    }

    return false;

}

function showForbiddenError() {

    const message =
        "You don't have access to this conversation.";

    if (typeof addMessage === "function" && chat) {

        addMessage(
            "System",
            message,
            "ai"
        );

        return;

    }

    alert(message);

}

// ======================================================
// SEND MESSAGE
// ======================================================

async function sendMessage(options = {}) {
    closeMessageActionMenu();
    closeResponseModePopover();

    if (!chat || !input || !sendBtn || askInFlight) {
        return;
    }

    const message = (
        typeof options.message === "string" ? options.message : input.value
    ).trim();
    const wasEditing = editResendMode;
    const suppressAttachments = Boolean(options.suppressAttachments);

    let attachments = suppressAttachments ? [] : composerAttachments.slice();

    if (composerSelectedContext && message === "") {
        showAttachmentError("Type a question to ask about the selected response text.");
        return;
    }

    if (message === "" && !attachments.length) {
        return;
    }

    const invalidAttachment = attachments.find(function (attachment) {
        return (
            !attachment.file
            || !attachmentKind(attachment.file)
            || attachment.file.size === 0
            || attachment.file.size > MAX_IMAGE_UPLOAD_BYTES
        );
    });
    if (invalidAttachment) {
        const kind = invalidAttachment.file
            ? attachmentKind(invalidAttachment.file)
            : null;
        discardInvalidComposerAttachment(
            invalidAttachment,
            invalidAttachment.file?.size === 0 && kind === "document"
                ? EMPTY_DOCUMENT_MESSAGE
                : "This attachment is invalid. Select it again before sending."
        );
        return;
    }

    if (sendSuccessResetTimer) {
        window.clearTimeout(sendSuccessResetTimer);
        sendSuccessResetTimer = null;
    }

    const isRateLimitRetry = Boolean(
        pendingRateLimitedRequest &&
        pendingRateLimitedRequest.message === message &&
        pendingRateLimitedRequest.attachments.length === attachments.length &&
        pendingRateLimitedRequest.responseMode === responseMode &&
        pendingRateLimitedRequest.thinkEnabled === Boolean(userPreferences.think_enabled) &&
        pendingRateLimitedRequest.deepResearchEnabled === Boolean(userPreferences.deep_research_enabled) &&
        pendingRateLimitedRequest.attachments.every(function (attachment, index) {
            return attachment.file === attachments[index].file;
        })
    );

    if (!suppressAttachments) {
        attachments = detachComposerAttachmentsForRequest();
    }

    const snapshot = createImmutableRequestSnapshot(message, attachments, responseMode);
    attachments = snapshot.attachments;

    clearGeneratedPromptUndo({ hideHint: true });
    input.value = "";
    input.style.height = "28px";
    resetAttachmentInputs();
    showAttachmentError("");
    clearEditResendMode();

    const requestState = {
        id: nextAskRequestId++,
        snapshot,
        controller: new AbortController(),
        timeoutId: null,
        terminalState: ASK_TERMINAL_STATE.PENDING,
        snapshotRestored: false,
        attachmentsReleased: false,
        validationComposerApplied: false,
        cancelled: false,
        finished: false,
        timedOut: false,
        responseReceived: false,
    };
    activeAskRequest = requestState;
    askInFlight = true;

    hideWelcome();

    const userMessageElement = isRateLimitRetry
        ? pendingRateLimitedRequest.element
        : addMessage("You", message, "user", {
            attachments,
            selectedContext: snapshot.selectedContext,
        });
    requestState.element = userMessageElement;

    // The DOM and request payload both use the immutable snapshot above. Once
    // the user message is queued with that durable copy, detach live composer
    // state so the next composer is clean while the assistant is generating.
    // Any failed request restores this snapshot in finishAskRequest().
    clearSelectedContextForSentMessage(snapshot.selectedContext);

    if (!isRateLimitRetry) {
        pendingRateLimitedRequest = null;
    }

    showTyping(requestState);
    scrollChatToLatest();

    sendBtn.disabled = true;
    sendBtn.classList.remove("is-sent");
    sendBtn.classList.add("is-sending");
    let sendSucceeded = false;

    requestState.timeoutId = window.setTimeout(function () {
        if (activeAskRequest === requestState && !requestState.finished) {
            requestState.timedOut = true;
            requestState.controller.abort();
        }
    }, ASK_REQUEST_TIMEOUT_MS);

    const formData = new FormData();
    formData.append("message", message);
    formData.append("response_mode", snapshot.responseMode);
    formData.append("think_enabled", String(snapshot.thinkEnabled));
    formData.append("deep_research_enabled", String(snapshot.deepResearchEnabled));
    if (Number.isInteger(activeConversationId)) {
        formData.append("conversation_id", String(activeConversationId));
    }
    if (snapshot.selectedContext) {
        formData.append("selected_context", JSON.stringify({
            message_id: snapshot.selectedContext.message_id,
            text: snapshot.selectedContext.text,
        }));
    }
    attachments.forEach(function (attachment) {
        formData.append("attachments", attachment.file, attachment.file.name);
    });

    try {
        const res = await fetch("/ask", {
            method: "POST",
            body: formData,
            signal: requestState.controller.signal,
        });
        requestState.responseReceived = true;

        if (requestState.cancelled) {
            return;
        }
        if (requestState.timedOut) {
            throw new DOMException("Request timed out", "AbortError");
        }

        if (isUnauthorized(res)) {
            setAskTerminalState(requestState, ASK_TERMINAL_STATE.ABORTED);
            removeOptimisticUserMessage(requestState);
            return;
        }

        if (res.status === 403) {
            setAskTerminalState(requestState, ASK_TERMINAL_STATE.ABORTED);
            removeOptimisticUserMessage(requestState);
            showForbiddenError();
            return;
        }

        const data = await res.json().catch(function () { return {}; });

        if (handleSubscriptionLimitReached(data)) {
            pendingRateLimitedRequest = null;
            setAskTerminalState(requestState, ASK_TERMINAL_STATE.RETRYABLE_ERROR);
            removeOptimisticUserMessage(requestState);
            if (wasEditing) setEditResendMode(message);
            return;
        }

        if (
            res.status === 413
            || (res.status === 400 && typeof data.error_code === "string")
        ) {
            setAskTerminalState(requestState, ASK_TERMINAL_STATE.VALIDATION_ERROR);
            applyAttachmentValidationError(requestState, data, res.status);
            return;
        }

        if (res.status === 429) {
            const retryAfter = Number(data.retry_after);
            const safeRetryAfter = (
                Number.isInteger(retryAfter) &&
                retryAfter >= 0 &&
                retryAfter <= 60
            ) ? retryAfter : null;

            pendingRateLimitedRequest = {
                message,
                attachments,
                responseMode: snapshot.responseMode,
                thinkEnabled: snapshot.thinkEnabled,
                deepResearchEnabled: snapshot.deepResearchEnabled,
                selectedContext: snapshot.selectedContext,
                element: userMessageElement,
            };
            setAskTerminalState(requestState, ASK_TERMINAL_STATE.RETRYABLE_ERROR);
            if (wasEditing) {
                setEditResendMode(message);
            }
            showUpstreamRateLimitError(
                data.error || "AI service is busy right now. Please try again shortly.",
                safeRetryAfter
            );
            return;
        }

        if (res.status === 503 && data.retryable === true) {
            pendingRateLimitedRequest = {
                message,
                attachments,
                responseMode: snapshot.responseMode,
                thinkEnabled: snapshot.thinkEnabled,
                deepResearchEnabled: snapshot.deepResearchEnabled,
                selectedContext: snapshot.selectedContext,
                element: userMessageElement,
            };
            setAskTerminalState(requestState, ASK_TERMINAL_STATE.RETRYABLE_ERROR);
            if (wasEditing) {
                setEditResendMode(message);
            }
            showAttachmentError(
                data.error || "AI service is unavailable. Your message and attachments are ready to retry."
            );
            return;
        }

        // A gateway failure can occur after the browser has completed the
        // multipart upload but before a provider response reaches it. Keep
        // the immutable snapshot available for one safe user-initiated retry.
        if ((res.status === 502 || res.status === 504) && data.retryable !== false) {
            pendingRateLimitedRequest = {
                message,
                attachments,
                responseMode: snapshot.responseMode,
                thinkEnabled: snapshot.thinkEnabled,
                deepResearchEnabled: snapshot.deepResearchEnabled,
                selectedContext: snapshot.selectedContext,
                element: userMessageElement,
            };
            setAskTerminalState(requestState, ASK_TERMINAL_STATE.RETRYABLE_ERROR);
            if (wasEditing) setEditResendMode(message);
            showAttachmentError(
                data.error || "The service is temporarily unavailable. Your message and attachments are ready to retry."
            );
            return;
        }

        if (!res.ok || !data.reply) {
            setAskTerminalState(requestState, ASK_TERMINAL_STATE.ABORTED);
            showAttachmentError(
                data.error || "The message could not be completed. Please start a new send."
            );
            return;
        }

        if (userMessageElement && Number.isInteger(Number(data.user_message_id))) {
            userMessageElement.dataset.messageId = String(data.user_message_id);
        }
        if (Number.isInteger(Number(data.conversation_id))) {
            activeConversationId = Number(data.conversation_id);
            if (userMessageElement) {
                userMessageElement.dataset.conversationId = String(activeConversationId);
            }
        }
        addMessage("AI", data.reply, "ai", {
            messageId: data.assistant_message_id,
            conversationId: data.conversation_id || activeConversationId,
            generatedFiles: data.generated_files || [],
            deliveryIntents: data.delivery_intents || ["normal"],
        });
        setAskTerminalState(requestState, ASK_TERMINAL_STATE.SUCCESS);
        sendSucceeded = true;
        pendingRateLimitedRequest = null;
        clearUpstreamRateLimitError();
    } catch (err) {
        if (requestState.cancelled) {
            return;
        }
        if (requestState.timedOut || !requestState.responseReceived) {
            pendingRateLimitedRequest = {
                message,
                attachments,
                responseMode: snapshot.responseMode,
                thinkEnabled: snapshot.thinkEnabled,
                deepResearchEnabled: snapshot.deepResearchEnabled,
                selectedContext: snapshot.selectedContext,
                element: userMessageElement,
            };
            setAskTerminalState(requestState, ASK_TERMINAL_STATE.RETRYABLE_ERROR);
            if (wasEditing) {
                setEditResendMode(message);
            }
            showAttachmentError(
                requestState.timedOut
                    ? "The AI request timed out. Your message and attachments are ready to retry."
                    : "AI service is unavailable. Your message and attachments are ready to retry."
            );
        } else {
            setAskTerminalState(requestState, ASK_TERMINAL_STATE.ABORTED);
            showAttachmentError("The message could not be completed. Please start a new send.");
        }
    } finally {
        finishAskRequest(requestState);

        if (sendSucceeded && !requestState.cancelled && sendBtn) {
            sendBtn.classList.add("is-sent");
            sendSuccessResetTimer = window.setTimeout(function () {
                if (sendBtn) {
                    sendBtn.classList.remove("is-sent");
                }
                sendSuccessResetTimer = null;
            }, 280);
        }
    }
}
// ======================================================
// CHAT ACTION MENU
// ======================================================

function showChatActionMenu(chatItem, chatButton, includeDelete = false) {

    closeMessageActionMenu();
    clearNativeTextSelection();

    const existing = document.getElementById("chatActionMenu");

    if (existing) {
        existing.remove();
    }

    const menu = document.createElement("div");
    menu.id = "chatActionMenu";
    menu.className = "chat-action-menu";
    menu.setAttribute("role", "menu");

    const actions = [
        {
            label: "Rename",
            icon: "fa-pen",
            run: function () {
                renameChat(chatItem.id);
            }
        },
        {
            label: chatItem.tag ? "Edit Tag" : "Tag",
            icon: "fa-tag",
            run: function () {
                editChatTag(chatItem.id, chatItem.tag || "");
            }
        },
        {
            label: chatItem.pinned ? "Unpin" : "Pin",
            icon: chatItem.pinned ? "fa-thumbtack-slash" : "fa-thumbtack",
            run: function () {
                togglePinChat(chatItem.id, Boolean(chatItem.pinned));
            }
        }
    ];

    if (includeDelete) {
        actions.push({
            label: "Delete Chat",
            icon: "fa-trash-can",
            run: function () {
                deleteChat(chatItem.id, chatButton, chatItem.title);
            }
        });
    }

    actions.forEach(function (action) {
        const button = document.createElement("button");
        button.type = "button";
        button.setAttribute("role", "menuitem");
        button.innerHTML = `
            <i class="fa-solid ${action.icon}"></i>
            <span>${action.label}</span>
        `;

        button.addEventListener("click", function (event) {
            event.preventDefault();
            event.stopPropagation();
            menu.remove();
            action.run();
        });

        menu.appendChild(button);
    });

    document.body.appendChild(menu);

    const rect = chatButton.getBoundingClientRect();
    const menuRect = menu.getBoundingClientRect();
    const padding = 8;
    const left = Math.min(
        Math.max(padding, rect.left),
        window.innerWidth - menuRect.width - padding
    );
    const top = Math.min(
        Math.max(padding, rect.bottom),
        window.innerHeight - menuRect.height - padding
    );

    menu.style.left = `${left}px`;
    menu.style.top = `${top}px`;

    function closeMenu(event) {
        if (event && menu.contains(event.target)) {
            return;
        }

        menu.remove();
        document.removeEventListener("click", closeMenu);
        document.removeEventListener("touchstart", closeMenu);
        document.removeEventListener("keydown", handleKeydown);
    }

    function handleKeydown(event) {
        if (event.key === "Escape") {
            closeMenu();
        }
    }

    document.addEventListener("click", closeMenu);
    document.addEventListener("touchstart", closeMenu, { passive: true });
    document.addEventListener("keydown", handleKeydown);

    const firstButton = menu.querySelector("button");
    if (firstButton && window.innerWidth > 768) {
        firstButton.focus();
    }
}
// ======================================================
// LOAD CONVERSATIONS
// ======================================================

async function loadConversations() {
    closeMessageActionMenu();

    if (!recentChats) return;

    try {

        const res = await fetch("/conversations");

        if (isUnauthorized(res)) {
            return;
        }

        if (res.status === 403) {
            showForbiddenError();
            return;
        }

        const chats = await res.json();

        recentChats.innerHTML = "";

        chats.forEach(chatItem => {

            const btn = document.createElement("div");
            btn.className = "recent-chat";
            btn.dataset.chatId = String(chatItem.id);
            btn.setAttribute("role", "button");
            btn.setAttribute("tabindex", "0");
            btn._veyroChatItem = chatItem;
            btn.classList.toggle("active", Number(chatItem.id) === activeConversationId);

            const chatContent = document.createElement("div");
            chatContent.className = "recent-chat-content";

            const deleteBtn = document.createElement("button");
            deleteBtn.type = "button";
            deleteBtn.className = "recent-chat-delete";
            deleteBtn.setAttribute("aria-label", "Delete Chat");
            deleteBtn.innerHTML = `
                <i class="fa-regular fa-trash-can" aria-hidden="true"></i>
                <span>Delete Chat</span>
            `;

            const icon = document.createElement("i");
            icon.className = "fa-regular fa-comment";

            const textWrap = document.createElement("div");
            textWrap.className = "recent-chat-text";

            const title = document.createElement("span");
            title.className = "recent-chat-title";
            title.textContent = chatItem.title;
            textWrap.appendChild(title);

            if (chatItem.tag) {
                const tagBadge = document.createElement("span");
                tagBadge.className = "recent-chat-tag";
                tagBadge.textContent = String(chatItem.tag).trim();
                textWrap.appendChild(tagBadge);
            }

            // This shared row renderer serves both desktop and the mobile
            // drawer, so a persisted pin is visible after every list refresh.
            let pinIndicator = null;
            if (chatItem.pinned) {
                pinIndicator = document.createElement("i");
                pinIndicator.className = "fa-solid fa-thumbtack recent-chat-pin";
                pinIndicator.setAttribute("role", "img");
                pinIndicator.setAttribute("aria-label", "Pinned chat");
                pinIndicator.title = "Pinned chat";
            }

            chatContent.appendChild(icon);
            chatContent.appendChild(textWrap);
            if (pinIndicator) {
                chatContent.appendChild(pinIndicator);
            }
            btn.appendChild(chatContent);
            btn.appendChild(deleteBtn);

            const actionButton = document.createElement("button");
            actionButton.type = "button";
            actionButton.className = "recent-chat-actions";
            actionButton.setAttribute("aria-label", "More chat actions");
            actionButton.innerHTML = '<span aria-hidden="true">&hellip;</span>';
            btn.appendChild(actionButton);

            let swipeStartX = 0;
            let swipeStartY = 0;
            let swipeCurrentX = 0;
            let swipeTracking = false;
            let suppressRecentChatActivationUntil = 0;

            chatContent.addEventListener("touchstart", function (e) {
                if (window.innerWidth > 768 || !e.touches || !e.touches.length) {
                    return;
                }

                resetChatSwipeStates();
                activeSwipeChat = btn;
                swipeStartX = e.touches[0].clientX;
                swipeStartY = e.touches[0].clientY;
                swipeCurrentX = swipeStartX;
                swipeTracking = true;
                suppressRecentChatActivationUntil = 0;

                chatContent.style.transform = "translate3d(0, 0, 0)";
                deleteBtn.style.opacity = "0";
                deleteBtn.style.pointerEvents = "none";
            }, { passive: true });

            chatContent.addEventListener("touchmove", function (e) {
                if (!swipeTracking || window.innerWidth > 768 || !e.touches || !e.touches.length) {
                    return;
                }

                swipeCurrentX = e.touches[0].clientX;
                const deltaX = swipeCurrentX - swipeStartX;
                const deltaY = Math.abs(e.touches[0].clientY - swipeStartY);

                if (deltaY > Math.abs(deltaX)) {
                    swipeTracking = false;
                    resetChatSwipeStates();
                    return;
                }

                if (deltaX > 0) {
                    const distance = Math.min(deltaX, 108);
                    chatContent.style.transform = `translate3d(${distance}px, 0, 0)`;
                }
            }, { passive: true });

            chatContent.addEventListener("touchend", function () {
                if (!swipeTracking || window.innerWidth > 768) {
                    return;
                }

                const deltaX = swipeCurrentX - swipeStartX;
                swipeTracking = false;

                if (deltaX >= 70) {
                    suppressRecentChatActivationUntil = Date.now() + 750;
                    chatContent.style.transform = "translate3d(108px, 0, 0)";
                    deleteBtn.style.opacity = "1";
                    deleteBtn.style.pointerEvents = "auto";
                    activeSwipeChat = btn;
                } else {
                    resetChatSwipeStates();
                }
            });

            deleteBtn.addEventListener("click", function (e) {
                e.preventDefault();
                e.stopPropagation();
                resetChatSwipeStates();
                deleteChat(chatItem.id, btn, chatItem.title);
            });

            if (!btn._veyroRecentChatBound) {
                btn._veyroRecentChatBound = true;

                btn.addEventListener("contextmenu", function (e) {
                    e.preventDefault();
                    e.stopPropagation();
                    showChatActionMenu(chatItem, btn);
                });

                let longPressTimer = null;
                let longPressFired = false;

                btn.addEventListener("touchstart", function () {
                    longPressFired = false;
                    longPressTimer = setTimeout(function () {
                        longPressFired = true;
                        suppressRecentChatActivationUntil = Date.now() + 750;
                        veyroVibrate(12);
                        showChatActionMenu(chatItem, btn);
                    }, 600);
                }, { passive: true });

                function cancelLongPress() {
                    if (longPressTimer) {
                        clearTimeout(longPressTimer);
                        longPressTimer = null;
                    }
                }

                btn.addEventListener("touchend", function (e) {
                    cancelLongPress();
                    if (longPressFired) {
                        e.preventDefault();
                        e.stopPropagation();
                    }
                });

                btn.addEventListener("touchmove", function () {
                    cancelLongPress();
                });

                async function activateRecentChat(event) {
                    if (event.target.closest(".recent-chat-actions, .recent-chat-delete")) {
                        return;
                    }
                    if (Date.now() < suppressRecentChatActivationUntil) {
                        event.preventDefault();
                        event.stopPropagation();
                        return;
                    }
                    await openConversation(chatItem.id, btn);
                }

                btn.addEventListener("click", activateRecentChat);
                btn.addEventListener("keydown", function (event) {
                    if (event.target !== btn || !["Enter", " ", "Spacebar"].includes(event.key)) {
                        return;
                    }
                    event.preventDefault();
                    activateRecentChat(event);
                });
            }

            recentChats.appendChild(btn);
        });

    }

    catch (err) {

        console.error(err);

    }

}
// ======================================================
// LOAD SINGLE CONVERSATION
// ======================================================

async function loadConversation(id) {
    closeMessageActionMenu();
    dismissAskVeyroSelection(true);
    clearSelectedContext();
    resetComposerMediaMode();
    abortActiveAskRequest();
    abortActiveAssistantRegenerations();
    clearComposerAttachments();

    try {

        activeConversationId = Number(id);

        const res = await fetch(

            "/conversation/" + id

        );

        if (isUnauthorized(res)) {
            return;
        }

        if (res.status === 403) {
            showForbiddenError();
            return;
        }

        const messages = await res.json();

        chat.innerHTML = "";
        chatWasNearLatest = true;
        scheduleJumpToLatestStateUpdate();

        messages.forEach(msg => {

            addMessage(

                msg.role === "user"
                    ? "You"
                    : "AI",

                msg.content,

                msg.role === "user"
                    ? "user"
                    : "ai",
                {
                    messageId: msg.id,
                    conversationId: activeConversationId,
                    feedback: msg.feedback || null,
                    attachments: msg.attachments || [],
                    selectedContext: msg.selected_context || null,
                    generatedFiles: msg.generated_files || [],
                }

            );

        });

        scheduleJumpToLatestStateUpdate();

    }

    catch (err) {

        console.error(err);

    }

}


// ======================================================
// NEW CHAT
// ======================================================

if (newChatBtn) {

    newChatBtn.onclick = async function () {
        closeMessageActionMenu();
        dismissAskVeyroSelection(true);
        clearSelectedContext();
        abortActiveAskRequest();
        abortActiveAssistantRegenerations();
        resetComposerMediaMode();
        clearComposerAttachments();

        try {

            const res = await fetch("/new_chat", {

                method: "POST"

            });

            if (isUnauthorized(res)) {
                return;
            }

            if (res.status === 403) {
                showForbiddenError();
                return;
            }

            location.reload();

        }

        catch (err) {

            console.error(err);

        }

    };

}


// ======================================================
// INITIAL LOAD
// ======================================================

window.addEventListener(

    "load",

    function () {

        loadConversations();

    }

);
// ======================================================
// PIN CHAT
// ======================================================

async function togglePinChat(id, currentlyPinned) {

    try {

        const res = await fetch("/pin_chat", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                id: id,
                pinned: !currentlyPinned
            })

        });

        if (isUnauthorized(res)) {
            return;
        }

        if (res.status === 403) {
            showForbiddenError();
            return;
        }

        const data = await res.json();

        if (!data.success) {

            alert(
                data.error ||
                "Could not update pin status."
            );

            return;
        }

        await loadConversations();

    } catch (error) {

        console.error(
            "PIN CHAT ERROR:",
            error
        );

    }

}


// ======================================================
// TAG CHAT
// ======================================================

async function editChatTag(id, currentTag) {

    showChatInputModal({
        title: "Tag chat",
        titleSubtitle: "Add or update a short label for this conversation.",
        value: currentTag || "",
        placeholder: "e.g. Work, Study, Personal",
        saveText: "Save tag",
        clearText: "Clear tag",
        iconClass: "fa-tag",
        helperText: "Tag up to 24 characters.",
        fieldMaxLength: 24,
        allowClear: true,
        onSave: async function (tag) {
            const trimmed = tag.trim();

            if (trimmed.length > 24) {
                return {
                    ok: false,
                    error: "Tag must be 24 characters or less."
                };
            }

            try {
                const res = await fetch("/tag_chat", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        id: id,
                        tag: trimmed
                    })
                });

                if (isUnauthorized(res)) {
                    return { ok: false, error: "Please log in again." };
                }

                if (res.status === 403) {
                    showForbiddenError();
                    return { ok: false, error: "Forbidden." };
                }

                const data = await res.json();

                if (!data.success) {
                    return {
                        ok: false,
                        error: data.error || "Could not update tag."
                    };
                }

                await loadConversations();
                return { ok: true, cleared: trimmed.length === 0 };
            } catch (error) {
                console.error("TAG CHAT ERROR:", error);
                return { ok: false, error: "Could not update tag." };
            }
        }
    });

}
// ======================================================
// CHAT INPUT MODAL
// ======================================================

function showChatInputModal({
    title,
    titleSubtitle = "Make a change to this chat.",
    value = "",
    placeholder = "",
    saveText = "Save",
    clearText = "Clear",
    iconClass = "fa-pen",
    helperText = "",
    fieldMaxLength = 60,
    allowClear = false,
    onSave,
    overlayClass = "",
    onClose = null,
}) {

    const existing = document.getElementById("chatInputModal");

    if (existing) {
        existing.remove();
    }

    const overlay = document.createElement("div");
    overlay.id = "chatInputModal";
    overlay.className = `chat-input-modal ${overlayClass}`.trim();

    overlay.innerHTML = `
        <div class="chat-input-modal-card" role="dialog" aria-modal="true">
            <div class="chat-input-modal-header">
                <div class="chat-input-modal-icon ${title.toLowerCase().includes("tag") ? "tag" : ""}">
                    <i class="fa-solid ${iconClass}"></i>
                </div>
                <div>
                    <h3>${title}</h3>
                    <p>${titleSubtitle}</p>
                </div>
                <button type="button" class="chat-input-modal-close" aria-label="Close">
                    <i class="fa-solid fa-xmark"></i>
                </button>
            </div>

            <div class="chat-input-modal-body">
                ${helperText ? `<div class="chat-input-modal-helper">${helperText}</div>` : ""}
                <input
                    type="text"
                    class="chat-input-modal-field"
                    maxlength="${fieldMaxLength}"
                    placeholder="${placeholder}"
                    value="${value.replace(/"/g, "&quot;")}"
                    autocomplete="off"
                >
                <div class="chat-input-modal-status" aria-live="polite"></div>
            </div>

            <div class="chat-input-modal-actions">
                ${allowClear ? `<button type="button" class="chat-input-modal-clear">${clearText}</button>` : ""}
                <button type="button" class="chat-input-modal-cancel">Cancel</button>
                <button type="button" class="chat-input-modal-save">${saveText}</button>
            </div>
        </div>
    `;

    document.body.appendChild(overlay);

    const field = overlay.querySelector(".chat-input-modal-field");
    const closeBtn = overlay.querySelector(".chat-input-modal-close");
    const cancelBtn = overlay.querySelector(".chat-input-modal-cancel");
    const saveBtn = overlay.querySelector(".chat-input-modal-save");
    const clearBtn = overlay.querySelector(".chat-input-modal-clear");
    const statusEl = overlay.querySelector(".chat-input-modal-status");

    function setStatus(type, text) {
        if (!statusEl) return;
        statusEl.className = "chat-input-modal-status";
        if (type) {
            statusEl.classList.add(type);
        }
        statusEl.textContent = text || "";
    }

    function close() {
        if (!overlay.isConnected) return;
        overlay.remove();
        onClose?.();
    }

    closeBtn.addEventListener("click", close);
    cancelBtn.addEventListener("click", close);

    if (clearBtn) {
        clearBtn.addEventListener("click", function () {
            field.value = "";
            setStatus("info", "Tag cleared when you save.");
            field.focus();
        });
    }

    overlay.addEventListener("click", function (event) {
        if (event.target === overlay) {
            close();
        }
    });

    saveBtn.addEventListener("click", async function () {
        const rawValue = field.value.trim();
        const originalText = saveBtn.textContent;

        saveBtn.disabled = true;
        saveBtn.textContent = "Saving...";
        setStatus("info", "");

        try {
            const result = await onSave(rawValue);

            if (result && typeof result === "object" && result.ok === false) {
                setStatus("error", result.error || "Could not save.");
                return;
            }

            if (result === false) {
                setStatus("error", "Could not save.");
                return;
            }

            if (result && typeof result === "object" && result.cleared) {
                setStatus("success", "Tag cleared.");
                setTimeout(close, 500);
                return;
            }

            setStatus("success", "Saved successfully.");
            setTimeout(close, 500);
        } catch (error) {
            console.error("CHAT MODAL SAVE ERROR:", error);
            setStatus("error", "Unable to save right now.");
        } finally {
            saveBtn.disabled = false;
            saveBtn.textContent = originalText;
        }
    });

    field.addEventListener("keydown", function (event) {
        if (event.key === "Enter") {
            event.preventDefault();
            saveBtn.click();
        }

        if (event.key === "Escape") {
            event.preventDefault();
            event.stopPropagation();
            close();
        }
    });

    requestAnimationFrame(function () {
        field.focus();
        field.select();
    });
}
// ======================================================
// RENAME CHAT
// ======================================================

async function renameChat(id) {

    showChatInputModal({

        title: "Rename chat",

        value: "",

        placeholder: "Enter chat name",

        saveText: "Rename",

        onSave: async function (title) {

            if (!title) {
                return false;
            }

            try {

                const res = await fetch("/rename_chat", {

                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        id: id,
                        title: title
                    })

                });

                if (isUnauthorized(res)) {
                    return false;
                }

                if (res.status === 403) {
                    showForbiddenError();
                    return false;
                }

                const data = await res.json();

                if (!data.success) {

                    alert(
                        data.error ||
                        "Could not rename chat."
                    );

                    return false;
                }

                await loadConversations();

                return true;

            } catch (error) {

                console.error(
                    "RENAME CHAT ERROR:",
                    error
                );

                return false;

            }

        }

    });

}

// ======================================================
// DELETE CHAT
// ======================================================

function showDeleteChatModal(title, onConfirm, {
    overlayClass = "",
    onClose = null,
} = {}) {
    dismissAskVeyroSelection();

    const existing = document.getElementById("chatDeleteModal");

    if (existing) {
        return;
    }

    const overlay = document.createElement("div");
    overlay.id = "chatDeleteModal";
    overlay.className = `chat-delete-modal ${overlayClass}`.trim();
    overlay.setAttribute("role", "dialog");
    overlay.setAttribute("aria-modal", "true");
    overlay.setAttribute("aria-labelledby", "chatDeleteModalTitle");
    overlay.setAttribute("aria-describedby", "chatDeleteModalDescription");

    overlay.innerHTML = `
        <div class="chat-delete-modal-card">
            <div class="chat-delete-modal-header">
                <div class="chat-delete-modal-icon" aria-hidden="true">
                    <i class="fa-solid fa-trash-can"></i>
                </div>
                <div class="chat-delete-modal-heading">
                    <h3 id="chatDeleteModalTitle">Delete this chat?</h3>
                    <p class="chat-delete-modal-chat-title"></p>
                </div>
                <button type="button" class="chat-delete-modal-close" aria-label="Close">
                    <i class="fa-solid fa-xmark"></i>
                </button>
            </div>

            <div class="chat-delete-modal-body">
                <p id="chatDeleteModalDescription">
                    This conversation and all of its messages will be permanently removed.
                    This action cannot be undone.
                </p>
                <p class="chat-delete-modal-status" aria-live="polite"></p>
            </div>

            <div class="chat-delete-modal-actions">
                <button type="button" class="chat-delete-modal-cancel">Cancel</button>
                <button type="button" class="chat-delete-modal-confirm">Delete Chat</button>
            </div>
        </div>
    `;

    overlay.querySelector(".chat-delete-modal-chat-title").textContent =
        String(title || "this chat");

    document.body.appendChild(overlay);
    document.body.classList.add("chat-delete-modal-open");

    const closeBtn = overlay.querySelector(".chat-delete-modal-close");
    const cancelBtn = overlay.querySelector(".chat-delete-modal-cancel");
    const confirmBtn = overlay.querySelector(".chat-delete-modal-confirm");
    const statusEl = overlay.querySelector(".chat-delete-modal-status");

    function close() {
        document.removeEventListener("keydown", handleKeydown);
        document.body.classList.remove("chat-delete-modal-open");
        overlay.remove();
        onClose?.();
    }

    function handleKeydown(event) {
        if (event.key === "Escape") {
            event.preventDefault();
            event.stopPropagation();
            close();
        }
    }

    function setStatus(text) {
        statusEl.textContent = text || "";
    }

    closeBtn.addEventListener("click", close);
    cancelBtn.addEventListener("click", close);
    document.addEventListener("keydown", handleKeydown);

    confirmBtn.addEventListener("click", async function () {
        confirmBtn.disabled = true;
        cancelBtn.disabled = true;
        closeBtn.disabled = true;
        confirmBtn.textContent = "Deleting...";
        setStatus("");

        try {
            const result = await onConfirm();

            if (result && result.ok === false) {
                if (result.close) {
                    close();
                    return;
                }

                setStatus(result.error || "Could not delete this chat.");
                confirmBtn.disabled = false;
                cancelBtn.disabled = false;
                closeBtn.disabled = false;
                confirmBtn.textContent = "Delete Chat";
                return;
            }

            close();
        } catch (error) {
            console.error("DELETE MODAL ERROR:", error);
            setStatus("Could not delete this chat. Please try again.");
            confirmBtn.disabled = false;
            cancelBtn.disabled = false;
            closeBtn.disabled = false;
            confirmBtn.textContent = "Delete Chat";
        }
    });

    requestAnimationFrame(function () {
        cancelBtn.focus();
    });
}

function deleteChat(id, button = null, chatTitle = "") {

    const chatButton =
        button ||
        document.querySelector(
            `.recent-chat[data-chat-id="${id}"]`
        );

    const title =
        chatTitle ||
        chatButton?._veyroChatItem?.title ||
        chatButton?.querySelector(".recent-chat-title")?.textContent ||
        "this chat";

    const performDelete = async function () {

        try {

        const res = await fetch("/delete_chat", {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                id: id
            })
        });

        if (isUnauthorized(res)) {
            return { ok: false, close: true };
        }

        if (res.status === 403) {
            showForbiddenError();
            return { ok: false, close: true };
        }

        const data = await res.json();

        if (!data.success) {
            return {
                ok: false,
                error: data.error || "Could not delete this chat."
            };
        }

        abortAssistantRegenerationsForConversation(Number(id));
        if (Number(id) === activeConversationId) {
            clearSelectedContext();
        }

        if (chatButton) {

            chatButton.style.transform =
                "translateX(35px) scale(0.98)";

            chatButton.style.opacity = "0";

            chatButton.style.pointerEvents =
                "none";

            setTimeout(function () {

                chatButton.remove();

            }, 220);

        } else {

            await loadConversations();

        }

        return { ok: true };

        } catch (error) {

            console.error(
                "DELETE CHAT ERROR:",
                error
            );

            return {
                ok: false,
                error: "Could not delete this chat. Please try again."
            };
        }
    };

    if (!userPreferences.confirm_chat_delete) {
        performDelete().then(function (result) {
            if (!result?.ok) {
                window.alert(result?.error || "Could not delete this chat. Please try again.");
            }
        });
        return;
    }

    showDeleteChatModal(title, performDelete);

}

// ======================================================
// AUTO REFRESH HISTORY
// ======================================================

const originalSendMessage = sendMessage;

sendMessage = async function (...args) {

    if (isMediaComposerMode()) {
        await submitComposerMediaGeneration();
        return;
    }

    await originalSendMessage(...args);

    loadConversations();

};


// ======================================================
// ACTIVE CHAT HIGHLIGHT
// ======================================================

function highlightChat(button) {

    document
        .querySelectorAll(".recent-chat")
        .forEach(item => {

            item.classList.remove("active");

        });

    button.classList.add("active");

}


// ======================================================
// UPDATE LOAD CONVERSATION
// ======================================================

async function openConversation(id, button) {

    highlightChat(button);

    if (isMobileSidebarLayout()) {
        closeMobileSidebar();
    }

    await loadConversation(id);

}


// ======================================================
// RELOAD HISTORY EVERY 10 SECONDS
// ======================================================

setInterval(

    loadConversations,

    10000

);
// ======================================================
// CLOSE ATTACH MENU
// ======================================================

if (attachMenu) {

    attachMenu.onclick = function (e) {

        e.stopPropagation();

    };

}

document.addEventListener("click", function (e) {

    if (!attachMenu || !attachBtn) return;

    if (

        !attachMenu.contains(e.target) &&

        !attachBtn.contains(e.target)

    ) {

        attachMenu.classList.remove("show");

    }

});

// ======================================================
// MEDIA GENERATION UI
// Provider-neutral: this layer knows only public media types and job states.
// ======================================================

const mediaGenerationPanel = document.getElementById("mediaGenerationPanel");
const mediaGenerationForm = document.getElementById("mediaGenerationForm");
const mediaGenerationClose = document.getElementById("mediaGenerationClose");
const mediaGenerationCancel = document.getElementById("mediaGenerationCancel");
const mediaGenerationStatus = document.getElementById("mediaGenerationStatus");
const mediaGenerationSubmit = document.getElementById("mediaGenerationSubmit");
const mediaAspectRatio = document.getElementById("mediaAspectRatio");
const mediaQuality = document.getElementById("mediaQuality");
const mediaDuration = document.getElementById("mediaDuration");
const mediaNegativePrompt = document.getElementById("mediaNegativePrompt");
const mediaSeed = document.getElementById("mediaSeed");
const mediaNarrationFields = document.getElementById("mediaNarrationFields");
const useMyScript = document.getElementById("useMyScript");
const mediaNarrationText = document.getElementById("mediaNarrationText");
const mediaNarrationLanguage = document.getElementById("mediaNarrationLanguage");
const mediaNarrationProfile = document.getElementById("mediaNarrationProfile");
const generateImage = document.getElementById("generateImage");
const generateVideo = document.getElementById("generateVideo");
const generateVideoWithVoice = document.getElementById("generateVideoWithVoice");

const MEDIA_POLL_INTERVAL_MS = 6000;
const mediaPollers = new Map();
let mediaGenerationMode = "image";
let composerMode = "chat";
let mediaCapabilities = null;
let mediaPanelPreviousFocus = null;

function mediaModeLabel(mode) {
    return {
        image: "Image",
        video: "Video",
        video_with_voice: "Video + Voice",
    }[mode] || "Media";
}

function isMediaComposerMode() {
    return ["image", "video", "video_with_voice"].includes(composerMode);
}

function mediaComposerPlaceholder(mode) {
    return {
        image: "Describe the image you want to create…",
        video: "Describe the video you want to create…",
        video_with_voice: "Describe the video and voice you want to create…",
    }[mode] || "Message Veyro…";
}

function renderMediaComposerMode() {
    const active = isMediaComposerMode();
    if (mediaComposerMode) mediaComposerMode.hidden = !active;
    if (mediaComposerModeLabel) {
        mediaComposerModeLabel.textContent = active
            ? `Generate ${mediaModeLabel(composerMode)}`
            : "";
    }
    if (input) input.placeholder = active ? mediaComposerPlaceholder(composerMode) : "Message Veyro…";
    if (sendBtn) {
        sendBtn.setAttribute("aria-label", active ? `Generate ${mediaModeLabel(composerMode)}` : "Send message");
        sendBtn.title = active ? `Generate ${mediaModeLabel(composerMode)}` : "Send message";
    }
}

function resetComposerMediaMode() {
    composerMode = "chat";
    renderMediaComposerMode();
}

function enterMediaComposerMode(mode) {
    if (!["image", "video", "video_with_voice"].includes(mode)) return;
    closeMessageActionMenu();
    dismissAskVeyroSelection(true);
    clearSelectedContext();
    if (composerAttachments.length) clearComposerAttachments();
    if (attachMenu) attachMenu.classList.remove("show");
    composerMode = mode;
    syncMediaGenerationMode(mode);
    renderMediaComposerMode();
    requestAnimationFrame(function () { input?.focus(); });
}

function setMediaGenerationStatus(message, kind = "info") {
    if (!mediaGenerationStatus) return;
    mediaGenerationStatus.textContent = message || "";
    mediaGenerationStatus.dataset.state = kind;
}

function setSelectOptions(select, values) {
    if (!select || !Array.isArray(values) || !values.length) return;
    const current = select.value;
    select.replaceChildren();
    values.forEach(function (value) {
        const option = document.createElement("option");
        option.value = String(value);
        option.textContent = String(value);
        select.appendChild(option);
    });
    select.value = values.includes(current) ? current : String(values[0]);
}

async function loadMediaCapabilities() {
    try {
        const response = await fetch("/api/media/capabilities");
        if (isUnauthorized(response)) return null;
        const data = await response.json().catch(function () { return {}; });
        if (!response.ok || !data || typeof data.capabilities !== "object") return null;
        mediaCapabilities = data.capabilities;
        const options = mediaCapabilities.supported_options || {};
        setSelectOptions(mediaAspectRatio, options.aspect_ratios);
        setSelectOptions(mediaQuality, options.qualities);
        return mediaCapabilities;
    } catch (error) {
        console.debug("Media capabilities unavailable", error);
        return null;
    }
}

function syncMediaGenerationMode(mode) {
    mediaGenerationMode = ["image", "video", "video_with_voice"].includes(mode)
        ? mode
        : "image";
    const isImage = mediaGenerationMode === "image";
    const isVideoWithVoice = mediaGenerationMode === "video_with_voice";
    document.querySelectorAll("[data-media-mode]").forEach(function (button) {
        const selected = button.dataset.mediaMode === mediaGenerationMode;
        button.classList.toggle("active", selected);
        button.setAttribute("aria-selected", String(selected));
    });
    document.querySelectorAll(".media-video-option").forEach(function (field) {
        field.hidden = isImage;
    });
    document.querySelectorAll(".media-image-only").forEach(function (field) {
        field.hidden = !isImage;
    });
    if (mediaNarrationFields) mediaNarrationFields.hidden = !isVideoWithVoice;
    if (mediaGenerationSubmit) mediaGenerationSubmit.textContent = `Generate ${mediaModeLabel(mediaGenerationMode)}`;
}

function syncNarrationScriptField() {
    if (!mediaNarrationText || !useMyScript) return;
    mediaNarrationText.disabled = !useMyScript.checked;
    mediaNarrationText.placeholder = useMyScript.checked
        ? "Add narration for the video"
        : "Add a script when you are ready";
}

function closeMediaGenerationPanel() {
    if (!mediaGenerationPanel || mediaGenerationPanel.hidden) return;
    mediaGenerationPanel.hidden = true;
    if (mediaPanelPreviousFocus && mediaPanelPreviousFocus.isConnected) {
        mediaPanelPreviousFocus.focus();
    }
    mediaPanelPreviousFocus = null;
    scheduleBreakReminderPresentation();
}

async function openMediaGenerationPanel(mode) {
    // The attach-menu routes into the main composer; there is no second
    // prompt surface for image or video requests.
    enterMediaComposerMode(mode);

    /*
    if (!mediaGenerationPanel) return;
    closeMessageActionMenu();
    dismissAskVeyroSelection();
    if (attachMenu) attachMenu.classList.remove("show");
    mediaPanelPreviousFocus = document.activeElement;
    syncMediaGenerationMode(mode);
    syncNarrationScriptField();
    setMediaGenerationStatus("Checking media availability…", "info");
    mediaGenerationPanel.hidden = false;
    const capabilities = await loadMediaCapabilities();
    if (!mediaGenerationPanel || mediaGenerationPanel.hidden) return;
    const available = capabilities && capabilities[mediaGenerationMode] === true;
    setMediaGenerationStatus(
        available
            ? "Ready to create media."
            : "Media generation is not available yet. You can still prepare a request.",
        available ? "success" : "info",
    );
}

    */
}

function mediaJobStatusLabel(status) {
    return {
        queued: "Queued",
        submitted: "Generating",
        processing: "Generating",
        completed: "Completed",
        failed: "Failed",
        cancelled: "Cancelled",
        unavailable: "Unavailable",
    }[status] || "Generating";
}

function mediaJobIsTerminal(status) {
    return ["completed", "failed", "cancelled", "unavailable"].includes(status);
}

function updateMediaGenerationCard(card, job) {
    if (!card || !job) return;
    const status = job.status || "submitted";
    card.dataset.status = status;
    const statusElement = card.querySelector(".media-generation-job-status");
    if (statusElement) statusElement.textContent = mediaJobStatusLabel(status);
    const detailElement = card.querySelector(".media-generation-job-detail");
    if (detailElement) {
        detailElement.textContent = status === "completed"
            ? "Your media result is ready."
            : status === "failed"
                ? "This media request could not be completed."
                : status === "cancelled"
                    ? "This media request was cancelled."
                    : status === "unavailable"
                        ? "Media generation is not available yet."
                        : "Veyro is preparing this request.";
    }
    const cancelButton = card.querySelector("[data-media-cancel]");
    const canCancel = !mediaJobIsTerminal(status) && job.cancellation_supported === true;
    if (cancelButton) cancelButton.hidden = !canCancel;
}

function showMediaGenerationCardError(card, message) {
    const errorElement = card && card.querySelector(".media-generation-job-error");
    if (errorElement) errorElement.textContent = message || "";
}

function addMediaGenerationCard(job, mode, unavailable = false) {
    if (!chat) return null;
    hideWelcome();
    const card = document.createElement("article");
    card.className = "media-generation-job";
    card.dataset.jobId = job && job.job_id ? job.job_id : "";
    const header = document.createElement("div");
    header.className = "media-generation-job-header";
    const title = document.createElement("strong");
    title.textContent = `${mediaModeLabel(mode)} generation`;
    const status = document.createElement("span");
    status.className = "media-generation-job-status";
    const detail = document.createElement("p");
    detail.className = "media-generation-job-detail";
    const error = document.createElement("p");
    error.className = "media-generation-job-error";
    error.setAttribute("role", "status");
    header.append(title, status);
    card.append(header, detail, error);
    const cancel = document.createElement("button");
    cancel.type = "button";
    cancel.dataset.mediaCancel = "true";
    cancel.textContent = "Cancel";
    cancel.hidden = true;
    cancel.addEventListener("click", function () {
        cancelMediaGeneration(job && job.job_id, card);
    });
    card.appendChild(cancel);
    chat.appendChild(card);
    updateMediaGenerationCard(card, unavailable ? { status: "unavailable" } : job);
    scrollChatToLatest();
    return card;
}

function stopMediaGenerationPolling(jobId) {
    const entry = mediaPollers.get(jobId);
    if (entry && entry.timer) window.clearTimeout(entry.timer);
    mediaPollers.delete(jobId);
}

function pollMediaGeneration(jobId, card) {
    if (!jobId || !card || mediaPollers.has(jobId)) return;
    const poll = async function () {
        if (!card.isConnected) {
            stopMediaGenerationPolling(jobId);
            return;
        }
        try {
            const response = await fetch(`/api/media/generations/${encodeURIComponent(jobId)}`);
            if (isUnauthorized(response)) {
                stopMediaGenerationPolling(jobId);
                return;
            }
            const data = await response.json().catch(function () { return {}; });
            if (!card.isConnected) {
                stopMediaGenerationPolling(jobId);
                return;
            }
            if (!response.ok || !data.generation) {
                updateMediaGenerationCard(card, { status: "failed" });
                stopMediaGenerationPolling(jobId);
                return;
            }
            updateMediaGenerationCard(card, data.generation);
            if (mediaJobIsTerminal(data.generation.status)) {
                stopMediaGenerationPolling(jobId);
                return;
            }
        } catch (error) {
            console.debug("Media job polling failed", error);
        }
        if (!card.isConnected) {
            stopMediaGenerationPolling(jobId);
            return;
        }
        mediaPollers.set(jobId, {
            card,
            timer: window.setTimeout(poll, MEDIA_POLL_INTERVAL_MS),
        });
    };
    mediaPollers.set(jobId, {
        card,
        timer: window.setTimeout(poll, MEDIA_POLL_INTERVAL_MS),
    });
}

async function cancelMediaGeneration(jobId, card) {
    if (!jobId || !card) return;
    const cancelButton = card.querySelector("[data-media-cancel]");
    if (!cancelButton || cancelButton.disabled) return;
    cancelButton.disabled = true;
    showMediaGenerationCardError(card, "");
    try {
        const response = await fetch(`/api/media/generations/${encodeURIComponent(jobId)}/cancel`, {
            method: "POST",
        });
        if (isUnauthorized(response)) return;
        const data = await response.json().catch(function () { return {}; });
        if (response.ok && data.generation) {
            updateMediaGenerationCard(card, data.generation);
            if (mediaJobIsTerminal(data.generation.status)) stopMediaGenerationPolling(jobId);
        } else {
            showMediaGenerationCardError(
                card,
                data.error_code === "generation_cancel_not_supported"
                    ? "Cancellation is not available for this request."
                    : "Cancellation could not be completed. Please try again.",
            );
        }
    } catch (error) {
        console.debug("Media cancellation failed", error);
        showMediaGenerationCardError(card, "Cancellation could not be completed. Please try again.");
    } finally {
        if (
            cancelButton.isConnected
            && !cancelButton.hidden
            && !mediaJobIsTerminal(card.dataset.status)
        ) {
            cancelButton.disabled = false;
        }
    }
}

function buildMediaGenerationRequest() {
    const prompt = (input && input.value || "").trim();
    if (!prompt) return null;
    const payload = {
        type: mediaGenerationMode,
        prompt,
        aspect_ratio: mediaAspectRatio ? mediaAspectRatio.value : "1:1",
        quality: mediaQuality ? mediaQuality.value : "standard",
    };
    if (mediaGenerationMode !== "image" && mediaDuration) {
        payload.duration_seconds = Number.parseInt(mediaDuration.value, 10);
    }
    const seedValue = (mediaSeed && mediaSeed.value || "").trim();
    if (seedValue) payload.seed = Number.parseInt(seedValue, 10);
    if (mediaGenerationMode === "image") {
        const negativePrompt = (mediaNegativePrompt && mediaNegativePrompt.value || "").trim();
        if (negativePrompt) payload.negative_prompt = negativePrompt;
    }
    if (mediaGenerationMode === "video_with_voice") {
        const narrationText = (mediaNarrationText && mediaNarrationText.value || "").trim();
        const narrationLanguage = (mediaNarrationLanguage && mediaNarrationLanguage.value || "").trim();
        const narrationProfile = (mediaNarrationProfile && mediaNarrationProfile.value || "").trim();
        if (useMyScript && useMyScript.checked && narrationText) payload.narration_text = narrationText;
        if (narrationLanguage) payload.narration_language = narrationLanguage;
        if (narrationProfile) payload.narration_profile = narrationProfile;
    }
    if (Number.isInteger(activeConversationId)) payload.conversation_id = activeConversationId;
    return payload;
}

async function submitComposerMediaGeneration() {
    const payload = buildMediaGenerationRequest();
    if (!payload) {
        showAttachmentError("Describe what you want to create first.");
        input?.focus();
        return;
    }
    if (composerAttachments.length) {
        showAttachmentError("Attachments cannot be included with media generation.");
        return;
    }
    const submittedMode = composerMode;
    sendBtn.disabled = true;
    sendBtn.classList.toggle("is-sending", true);
    setMediaGenerationStatus("Sending your media request…", "info");
    try {
        const response = await fetch("/api/media/generations", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        });
        if (isUnauthorized(response)) return;
        const data = await response.json().catch(function () { return {}; });
        if (!response.ok || !data.generation) {
            if (handleSubscriptionLimitReached(data)) {
                return;
            }
            const unavailable = data.error_code === "media_provider_not_configured";
            const message = unavailable
                ? "Media generation is not configured for this Veyro environment."
                : "This media request could not be started. Please review it and try again.";
            showAttachmentError(message);
            if (unavailable) addMediaGenerationCard(null, submittedMode, true);
            return;
        }
        addMessage("You", payload.prompt, "user", { mediaMode: submittedMode });
        const card = addMediaGenerationCard(data.generation, submittedMode);
        if (data.generation.job_id && !mediaJobIsTerminal(data.generation.status)) {
            pollMediaGeneration(data.generation.job_id, card);
        }
        input.value = "";
        input.style.height = "28px";
        resetComposerMediaMode();
        loadConversations();
    } catch (error) {
        showAttachmentError("Media generation is not available yet. Please try again.");
    } finally {
        sendBtn.disabled = false;
        sendBtn.classList.toggle("is-sending", false);
    }
}

if (mediaGenerationForm) mediaGenerationForm.addEventListener("submit", function (event) {
    event.preventDefault();
    submitComposerMediaGeneration();
});
if (mediaGenerationClose) mediaGenerationClose.addEventListener("click", closeMediaGenerationPanel);
if (mediaGenerationCancel) mediaGenerationCancel.addEventListener("click", closeMediaGenerationPanel);
if (useMyScript) useMyScript.addEventListener("change", syncNarrationScriptField);
if (generateImage) generateImage.addEventListener("click", function () { openMediaGenerationPanel("image"); });
if (generateVideo) generateVideo.addEventListener("click", function () { openMediaGenerationPanel("video"); });
if (generateVideoWithVoice) generateVideoWithVoice.addEventListener("click", function () { openMediaGenerationPanel("video_with_voice"); });
if (cancelMediaComposerMode) cancelMediaComposerMode.addEventListener("click", function () {
    resetComposerMediaMode();
    input?.focus();
});
document.querySelectorAll("[data-media-mode]").forEach(function (button) {
    button.addEventListener("click", function () { syncMediaGenerationMode(button.dataset.mediaMode); });
});
if (mediaGenerationPanel) {
    mediaGenerationPanel.addEventListener("click", function (event) {
        if (event.target === mediaGenerationPanel) closeMediaGenerationPanel();
    });
}
if (chat && typeof MutationObserver !== "undefined") {
    new MutationObserver(function () {
        mediaPollers.forEach(function (entry, jobId) {
            if (!entry.card || !entry.card.isConnected) {
                stopMediaGenerationPolling(jobId);
            }
        });
    }).observe(chat, { childList: true, subtree: true });
}
document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") closeMediaGenerationPanel();
});
window.addEventListener("beforeunload", function () {
    mediaPollers.forEach(function (_timer, jobId) { stopMediaGenerationPolling(jobId); });
});
let lastKeyboardInset = 0;
let mobileClosedViewportHeight = 0;
let mobileViewportSyncFrame = null;
let mobileViewportPostRenderFrame = null;
let mobileViewportRenderVersion = 0;
let mobileKeyboardOpenAnchor = null;
let lastAppliedMobileViewportGeometry = null;
let lastAppliedComposerHeight = null;
let pendingTouchSendCompatibilityClick = false;
const MOBILE_VIEWPORT_GEOMETRY_TOLERANCE = 0.5;
const mobileViewportDebugCounters = {
    events: 0,
    renders: 0,
    geometryWrites: 0,
    geometrySkips: 0,
};
const MOBILE_KEYBOARD_STATE = Object.freeze({
    CLOSED: "closed",
    OPENING: "opening",
    OPEN: "open",
    DISMISSING: "dismissing",
});
let mobileKeyboardState = MOBILE_KEYBOARD_STATE.CLOSED;
let pendingMobileKeyboardControl = null;
const VIEWPORT_DEBUG_EVENT_LIMIT = 15;
let viewportDebugPanel = null;
let viewportDebugEvents = [];
let viewportDebugStartedAt = performance.now();
const MOBILE_KEYBOARD_DISMISS_CONTROL_SELECTOR = [
    "#responseModeButton", "#attachBtn", "#pluginBtn",
    "#attachImage", "#attachDocument", "#attachCamera",
    "#themeToggle", "#appearanceBtn", "#subscriptionButton",
    "#settingsBtn", "#accountProfileBtn", "#mobileMenuBtn", "#sidebarToggle",
    ".assistant-response-actions button", ".message-action-button",
    ".message-action-menu button", ".copyBtn", ".veyro-copy-button",
    "[data-feedback-rating]", ".sidebar button", ".sidebar a",
].join(", ");

function isMobileKeyboardLayout() {
    return window.innerWidth <= 768;
}

function setMobileKeyboardState(nextState) {
    const stateChanged = mobileKeyboardState !== nextState;
    if (!stateChanged && document.documentElement.dataset.mobileKeyboardState === nextState) {
        return false;
    }
    mobileKeyboardState = nextState;
    document.documentElement.dataset.mobileKeyboardState = nextState;
    if (stateChanged) recordViewportDebugEvent(nextState.toUpperCase());
    return stateChanged;
}

function readViewportDebugRect(selector) {
    const element = document.querySelector(selector);
    if (!element) return null;
    const rect = element.getBoundingClientRect();
    return {
        top: Math.round(rect.top),
        bottom: Math.round(rect.bottom),
        height: Math.round(rect.height),
    };
}

function readViewportDebugGeometry() {
    const viewport = window.visualViewport;
    const rootStyle = getComputedStyle(document.documentElement);
    const appShell = document.querySelector(".app");
    const mainShell = document.querySelector(".main");
    return {
        activeElement: document.activeElement?.id || document.activeElement?.tagName || "none",
        innerHeight: Math.round(window.innerHeight),
        windowScrollY: Math.round(window.scrollY || 0),
        rootScrollTop: Math.round(document.documentElement.scrollTop || 0),
        bodyScrollTop: Math.round(document.body?.scrollTop || 0),
        vvHeight: viewport ? Math.round(viewport.height) : null,
        vvWidth: viewport ? Math.round(viewport.width) : null,
        vvOffsetTop: viewport ? Math.round(viewport.offsetTop) : null,
        vvOffsetLeft: viewport ? Math.round(viewport.offsetLeft) : null,
        vvPageTop: viewport ? Math.round(viewport.pageTop) : null,
        vvPageLeft: viewport ? Math.round(viewport.pageLeft) : null,
        vvScale: viewport ? Number(viewport.scale || 1).toFixed(2) : null,
        keyboardOffset: rootStyle.getPropertyValue("--keyboard-offset").trim() || "0px",
        composerHeight: rootStyle.getPropertyValue("--composer-height").trim() || "unset",
        visibleTop: rootStyle.getPropertyValue("--veyro-visible-top").trim() || "0px",
        visibleHeight: rootStyle.getPropertyValue("--veyro-visible-height").trim() || "fallback",
        visibleWidth: rootStyle.getPropertyValue("--veyro-visible-width").trim() || "fallback",
        visibleViewportShell: document.documentElement.classList.contains("veyro-visual-viewport"),
        chatScrollTop: Math.round(chat?.scrollTop || 0),
        chatScrollHeight: Math.round(chat?.scrollHeight || 0),
        chatClientHeight: Math.round(chat?.clientHeight || 0),
        keyboardAnchorActive: Boolean(mobileKeyboardOpenAnchor?.shouldStickToBottom),
        keyboardAnchorBottomDistance: mobileKeyboardOpenAnchor?.bottomDistance ?? null,
        appCssHeight: appShell ? getComputedStyle(appShell).height : "n/a",
        mainCssHeight: mainShell ? getComputedStyle(mainShell).height : "n/a",
        app: readViewportDebugRect(".app"),
        header: readViewportDebugRect(".topbar"),
        chat: readViewportDebugRect("#chat"),
        composer: readViewportDebugRect(".composer-region"),
        orientation: screen.orientation?.type || `${window.innerWidth}x${window.innerHeight}`,
    };
}

function recordViewportDebugEvent(name) {
    if (!VIEWPORT_DEBUG_ENABLED) return;
    const geometry = readViewportDebugGeometry();
    viewportDebugEvents.push({
        name,
        delta: Math.round(performance.now() - viewportDebugStartedAt),
        windowScrollY: geometry.windowScrollY,
        vvOffsetTop: geometry.vvOffsetTop,
        vvPageTop: geometry.vvPageTop,
        vvHeight: geometry.vvHeight,
        composerTop: geometry.composer?.top ?? null,
        headerTop: geometry.header?.top ?? null,
    });
    if (viewportDebugEvents.length > VIEWPORT_DEBUG_EVENT_LIMIT) {
        viewportDebugEvents = viewportDebugEvents.slice(-VIEWPORT_DEBUG_EVENT_LIMIT);
    }
}

function renderViewportDebugPanel() {
    if (!VIEWPORT_DEBUG_ENABLED || !viewportDebugPanel) return;
    const geometry = readViewportDebugGeometry();
    const rectText = function (label, rect) {
        return `${label}: ${rect ? `${rect.top}/${rect.bottom}/${rect.height}` : "n/a"}`;
    };
    const events = viewportDebugEvents.map(function (entry) {
        return `${entry.delta}ms ${entry.name} y=${entry.windowScrollY} vv=${entry.vvOffsetTop}/${entry.vvPageTop}/${entry.vvHeight} comp=${entry.composerTop} head=${entry.headerTop}`;
    });
    viewportDebugPanel.textContent = [
        `state: ${mobileKeyboardState} active: ${geometry.activeElement}`,
        `window: h=${geometry.innerHeight} y=${geometry.windowScrollY} root=${geometry.rootScrollTop} body=${geometry.bodyScrollTop}`,
        `vv: h=${geometry.vvHeight} w=${geometry.vvWidth} off=${geometry.vvOffsetTop}/${geometry.vvOffsetLeft} page=${geometry.vvPageTop}/${geometry.vvPageLeft} scale=${geometry.vvScale}`,
        `css: shell=${geometry.visibleViewportShell} top=${geometry.visibleTop} h=${geometry.visibleHeight} w=${geometry.visibleWidth} keyboard=${geometry.keyboardOffset} composer=${geometry.composerHeight} app=${geometry.appCssHeight} main=${geometry.mainCssHeight} orientation=${geometry.orientation}`,
        `chat: top=${geometry.chatScrollTop} height=${geometry.chatScrollHeight}/${geometry.chatClientHeight} anchor=${geometry.keyboardAnchorActive}/${geometry.keyboardAnchorBottomDistance}`,
        `perf: events=${mobileViewportDebugCounters.events} raf=${mobileViewportDebugCounters.renders} writes=${mobileViewportDebugCounters.geometryWrites} skips=${mobileViewportDebugCounters.geometrySkips}`,
        rectText("app", geometry.app),
        rectText("header", geometry.header),
        rectText("chat", geometry.chat),
        rectText("composer", geometry.composer),
        "events:",
        ...events,
    ].join("\n");
}

function initialiseViewportDebugPanel() {
    if (!VIEWPORT_DEBUG_ENABLED || viewportDebugPanel) return;
    viewportDebugPanel = document.createElement("pre");
    viewportDebugPanel.className = "viewport-debug-panel";
    viewportDebugPanel.setAttribute("aria-hidden", "true");
    document.body.appendChild(viewportDebugPanel);
    recordViewportDebugEvent("DEBUG_READY");
    renderViewportDebugPanel();
}

function resetMobileViewportHeight() {

    lastKeyboardInset = 0;
    const root = document.documentElement;
    if (root.style.getPropertyValue("--keyboard-offset") !== "0px") {
        root.style.setProperty("--keyboard-offset", "0px");
    }
    if (root.classList.contains("keyboard-open")) {
        root.classList.remove("keyboard-open");
    }

}

function resetMobileVisibleViewportShell() {
    const root = document.documentElement;
    if (root.classList.contains("veyro-visual-viewport")) {
        root.classList.remove("veyro-visual-viewport");
    }
    [
        "--veyro-visible-top",
        "--veyro-visible-left",
        "--veyro-visible-height",
        "--veyro-visible-width",
    ].forEach(function (property) {
        if (root.style.getPropertyValue(property)) root.style.removeProperty(property);
    });
    lastAppliedMobileViewportGeometry = null;
    lastAppliedComposerHeight = null;
}

function formatMobileViewportCssPx(value) {
    return `${Math.round(value * 100) / 100}px`;
}

function getMobileVisibleViewportGeometry(viewport) {
    if (!viewport || !Number.isFinite(viewport.height) || viewport.height <= 0) {
        return null;
    }
    return {
        top: Math.max(0, Number(viewport.offsetTop || 0)),
        left: Math.max(0, Number(viewport.offsetLeft || 0)),
        height: Number(viewport.height),
        width: Number(viewport.width || window.innerWidth),
    };
}

function mobileViewportGeometryChanged(nextGeometry) {
    if (!lastAppliedMobileViewportGeometry) return true;
    return ["top", "left", "height", "width"].some(function (key) {
        return Math.abs(nextGeometry[key] - lastAppliedMobileViewportGeometry[key]) >= MOBILE_VIEWPORT_GEOMETRY_TOLERANCE;
    });
}

function syncMobileVisibleViewportShell(viewport, geometry = getMobileVisibleViewportGeometry(viewport)) {
    if (!geometry) {
        resetMobileVisibleViewportShell();
        return false;
    }

    const root = document.documentElement;
    if (!root.classList.contains("veyro-visual-viewport")) {
        root.classList.add("veyro-visual-viewport");
    }
    if (!mobileViewportGeometryChanged(geometry)) {
        if (VIEWPORT_DEBUG_ENABLED) mobileViewportDebugCounters.geometrySkips += 1;
        return false;
    }

    const properties = {
        "--veyro-visible-top": geometry.top,
        "--veyro-visible-left": geometry.left,
        "--veyro-visible-height": geometry.height,
        "--veyro-visible-width": geometry.width,
    };
    Object.entries(properties).forEach(function ([property, value]) {
        const cssValue = formatMobileViewportCssPx(value);
        if (root.style.getPropertyValue(property) !== cssValue) {
            root.style.setProperty(property, cssValue);
        }
    });
    lastAppliedMobileViewportGeometry = geometry;
    if (VIEWPORT_DEBUG_ENABLED) mobileViewportDebugCounters.geometryWrites += 1;
    return true;
}

function captureMobileKeyboardOpenAnchor() {
    if (!chat) {
        mobileKeyboardOpenAnchor = null;
        return;
    }
    const bottomDistance = getChatDistanceFromLatest();
    mobileKeyboardOpenAnchor = {
        shouldStickToBottom: bottomDistance <= CHAT_LATEST_THRESHOLD_PX,
        bottomDistance,
    };
    recordViewportDebugEvent("ANCHOR_CAPTURE");
}

function reconcileMobileKeyboardOpenAnchor() {
    if (!chat || !mobileKeyboardOpenAnchor?.shouldStickToBottom) {
        return false;
    }
    const maxScrollTop = Math.max(0, chat.scrollHeight - chat.clientHeight);
    const targetScrollTop = Math.max(
        0,
        Math.min(
            maxScrollTop,
            maxScrollTop - mobileKeyboardOpenAnchor.bottomDistance,
        ),
    );
    if (Math.abs(chat.scrollTop - targetScrollTop) < MOBILE_VIEWPORT_GEOMETRY_TOLERANCE) {
        return false;
    }
    chat.scrollTop = targetScrollTop;
    chatWasNearLatest = true;
    return true;
}

function beginMobileKeyboardDismissal({ blurComposer = true } = {}) {
    if (!isMobileKeyboardLayout()) return;
    mobileKeyboardOpenAnchor = null;
    setMobileKeyboardState(MOBILE_KEYBOARD_STATE.DISMISSING);
    cancelScheduledMobileViewportSync();
    cancelMobileViewportPostRender();
    resetMobileViewportHeight();
    if (blurComposer && document.activeElement === input) {
        input.blur();
    }
}

function cancelScheduledMobileViewportSync() {
    if (mobileViewportSyncFrame === null) return;
    window.cancelAnimationFrame(mobileViewportSyncFrame);
    mobileViewportSyncFrame = null;
}

function cancelMobileViewportPostRender() {
    if (mobileViewportPostRenderFrame === null) return;
    window.cancelAnimationFrame(mobileViewportPostRenderFrame);
    mobileViewportPostRenderFrame = null;
}

function scheduleMobileViewportPostRender() {
    if (mobileViewportPostRenderFrame !== null) return;
    const renderVersion = mobileViewportRenderVersion;
    mobileViewportPostRenderFrame = window.requestAnimationFrame(function () {
        mobileViewportPostRenderFrame = null;
        // Geometry always wins during Safari's native keyboard animation. A
        // quiet frame is the first safe point for scroll-derived UI work.
        if (
            mobileViewportSyncFrame !== null
            || mobileViewportRenderVersion !== renderVersion
        ) {
            scheduleMobileViewportPostRender();
            return;
        }
        scheduleJumpToLatestStateUpdate();
    });
}

function scheduleMobileViewportSync(eventName = "SYNC") {
    if (VIEWPORT_DEBUG_ENABLED) mobileViewportDebugCounters.events += 1;
    recordViewportDebugEvent(eventName);
    if (mobileViewportSyncFrame !== null) return;
    mobileViewportSyncFrame = window.requestAnimationFrame(function () {
        mobileViewportSyncFrame = null;
        mobileViewportRenderVersion += 1;
        if (VIEWPORT_DEBUG_ENABLED) mobileViewportDebugCounters.renders += 1;
        syncMobileViewportHeight();
        renderViewportDebugPanel();
    });
}

function beginSendButtonKeyboardDismissal() {
    if (
        !input
        || window.innerWidth > 768
        || document.activeElement !== input
    ) {
        return;
    }

    beginMobileKeyboardDismissal();
}

function hasValidComposerSendDraft() {
    if (!input || askInFlight) return false;
    const message = input.value.trim();
    if (composerSelectedContext && message === "") return false;
    if (message === "" && !composerAttachments.length) return false;
    return !composerAttachments.some(function (attachment) {
        return (
            !attachment.file
            || !attachmentKind(attachment.file)
            || attachment.file.size === 0
            || attachment.file.size > MAX_IMAGE_UPLOAD_BYTES
        );
    });
}

function handleSendButtonPointerDown(event) {
    const isTouchActivation = event.type === "touchstart"
        || event.pointerType === "touch"
        || event.pointerType === "pen";
    if (!isTouchActivation) {
        pendingTouchSendCompatibilityClick = false;
        return;
    }
    pendingTouchSendCompatibilityClick = false;
    if (!hasValidComposerSendDraft()) return;

    // Claim this gesture before the button can move. The compatibility click
    // is suppressed below if a browser still emits one after pointer-down.
    event.preventDefault();
    pendingTouchSendCompatibilityClick = true;
    sendMessage();
    beginSendButtonKeyboardDismissal();
}

function handleSendButtonClick(event) {
    // Keyboard activation has detail 0 and remains an ordinary button click.
    // A compatibility touch click is the same already-owned gesture, not a
    // second send. A new pointer-down always claims or clears this ownership.
    if (pendingTouchSendCompatibilityClick && event.detail !== 0) {
        pendingTouchSendCompatibilityClick = false;
        event.preventDefault();
        return;
    }
    pendingTouchSendCompatibilityClick = false;
    closeMessageActionMenu();
    sendMessage();
}

function mobileKeyboardControlFromTarget(target) {
    if (!(target instanceof Element)) return null;
    return target.closest(MOBILE_KEYBOARD_DISMISS_CONTROL_SELECTOR);
}

function isNonInteractiveMobileKeyboardDismissTarget(target, surface) {
    if (!(target instanceof Element) || !surface?.contains(target)) return false;
    if (mobileKeyboardControlFromTarget(target)) return false;
    if (target.closest("button, a, input, textarea, select, [role=button], [contenteditable=true]")) return false;
    // Preserve native assistant-text selection and message-level actions.
    return !target.closest(".message, .message-action-menu, [role=dialog], [role=alertdialog]");
}

function rememberMobileKeyboardControlActivation(event) {
    if (
        !isMobileKeyboardLayout()
        || document.activeElement !== input
        || event.pointerType === "mouse"
    ) {
        return;
    }
    const control = mobileKeyboardControlFromTarget(event.target);
    if (control && control !== sendBtn) {
        pendingMobileKeyboardControl = control;
    }
}

function completeMobileKeyboardControlActivation(event) {
    if (!pendingMobileKeyboardControl) return;
    const control = pendingMobileKeyboardControl;
    if (!control.contains(event.target)) return;
    pendingMobileKeyboardControl = null;
    // This microtask runs after the target's click handler (even one that
    // stops propagation), but before paint. The action cannot be lost to a
    // moving composer, and dismissal still begins in the same interaction.
    const run = function () { beginMobileKeyboardDismissal({ blurComposer: false }); };
    if (typeof queueMicrotask === "function") queueMicrotask(run);
    else Promise.resolve().then(run);
}

document.addEventListener("pointerdown", rememberMobileKeyboardControlActivation, true);
document.addEventListener("click", completeMobileKeyboardControlActivation, true);

if (chat) {
    chat.addEventListener("pointerdown", function (event) {
        if (mobileKeyboardOpenAnchor?.shouldStickToBottom) {
            // A new gesture in the chat is an explicit opportunity to read
            // elsewhere; do not keep an old focus-time bottom intent.
            mobileKeyboardOpenAnchor.shouldStickToBottom = false;
        }
        if (
            document.activeElement === input
            && isNonInteractiveMobileKeyboardDismissTarget(event.target, chat)
        ) {
            beginMobileKeyboardDismissal();
        }
    }, { passive: true });
}

if (sidebar) {
    sidebar.addEventListener("pointerdown", function (event) {
        if (
            document.activeElement === input
            && isNonInteractiveMobileKeyboardDismissTarget(event.target, sidebar)
        ) {
            beginMobileKeyboardDismissal();
        }
    }, { passive: true });
}

function measureComposerHeight() {

    const bottomEl = document.querySelector(".bottom");

    if (!bottomEl) {
        return 132;
    }

    return Math.max(
        96,
        Math.round(bottomEl.getBoundingClientRect().height)
    );

}

function setMobileComposerHeight(composerHeight) {
    if (composerHeight === null || composerHeight === lastAppliedComposerHeight) {
        return false;
    }
    document.documentElement.style.setProperty("--composer-height", `${composerHeight}px`);
    lastAppliedComposerHeight = composerHeight;
    return true;
}

function isChatNearLatest() {

    if (!chat) {
        return false;
    }

    return getChatDistanceFromLatest() <= CHAT_LATEST_THRESHOLD_PX;

}

function getKeyboardInset(viewport) {

    // The shell itself follows VisualViewport, so this value only identifies
    // keyboard state/safe-area treatment. The last closed visual height keeps
    // Android's resize behavior and Safari's focus-pan behavior distinguishable
    // without reading or moving the chat scroll position.
    const layoutHeight = Math.max(
        window.innerHeight || 0,
        document.documentElement.clientHeight || 0,
        mobileClosedViewportHeight || 0,
    );
    const reducedVisualHeight = Math.max(0, layoutHeight - viewport.height);
    const uncoveredLayoutHeight = Math.max(
        0,
        layoutHeight - viewport.height - viewport.offsetTop
    );

    let inset = Math.max(reducedVisualHeight, uncoveredLayoutHeight);

    inset = Math.round(inset);

    if (inset < 40) {
        return 0;
    }

    return inset;

}

function syncMobileViewportHeight() {

    if (window.innerWidth > 768) {

        resetMobileViewportHeight();
        mobileClosedViewportHeight = 0;
        resetMobileVisibleViewportShell();
        return;

    }

    const viewport = window.visualViewport;

    if (!viewport) {
        resetMobileVisibleViewportShell();
        return;
    }

    // Read every browser/layout value before writing any shell styles. Width
    // is the only viewport dimension that can change the composer footprint.
    const geometry = getMobileVisibleViewportGeometry(viewport);
    const shouldMeasureComposer = !lastAppliedMobileViewportGeometry
        || !geometry
        || Math.abs(geometry.width - lastAppliedMobileViewportGeometry.width) >= MOBILE_VIEWPORT_GEOMETRY_TOLERANCE;
    const composerHeight = shouldMeasureComposer ? measureComposerHeight() : null;
    const wasOpening = mobileKeyboardState === MOBILE_KEYBOARD_STATE.OPENING;
    const inset = getKeyboardInset(viewport);
    if (inset === 0 && document.activeElement !== input) {
        mobileClosedViewportHeight = Math.round(viewport.height);
    }
    const shellGeometryChanged = syncMobileVisibleViewportShell(viewport, geometry);
    const composerHeightChanged = setMobileComposerHeight(composerHeight);
    // This is essential layout anchoring, unlike the deferred jump-button UI.
    // It must run even for a small inset sample that the state machine treats
    // as jitter, because the visible chat height may still have changed.
   const anchorReconciled = (shellGeometryChanged || composerHeightChanged)
    && reconcileMobileKeyboardOpenAnchor();

    let keyboardStateChanged = false;
    if (mobileKeyboardState === MOBILE_KEYBOARD_STATE.DISMISSING) {
        if (inset >= 80) {
            // Ignore Safari's old keyboard-open geometry until it reports the
            // actual closed viewport. Otherwise a late resize/scroll can put
            // the composer back at its stale keyboard-open position.
            if (shellGeometryChanged || composerHeightChanged || anchorReconciled) scheduleMobileViewportPostRender();
            return;
        }
        keyboardStateChanged = setMobileKeyboardState(MOBILE_KEYBOARD_STATE.CLOSED);
    }

    const crossedZero = (inset === 0) !== (lastKeyboardInset === 0);
    const jitter = Math.abs(inset - lastKeyboardInset) < 8;

    if (jitter && !crossedZero) {
        if (shellGeometryChanged || composerHeightChanged || anchorReconciled) scheduleMobileViewportPostRender();
        return;
    }

    lastKeyboardInset = inset;

    // The visual-viewport shell is the modern geometry source of truth. It
    // already ends at the keyboard, so translating the composer by this
    // inset would apply the keyboard movement twice.
    if (document.documentElement.style.getPropertyValue("--keyboard-offset") !== "0px") {
        document.documentElement.style.setProperty("--keyboard-offset", "0px");
    }

    const keyboardOpen = inset >= 80;
    if (document.documentElement.classList.contains("keyboard-open") !== keyboardOpen) {
        document.documentElement.classList.toggle("keyboard-open", keyboardOpen);
    }
    if (inset >= 80) {
        keyboardStateChanged = setMobileKeyboardState(MOBILE_KEYBOARD_STATE.OPEN) || keyboardStateChanged;
    } else if (!wasOpening) {
        keyboardStateChanged = setMobileKeyboardState(MOBILE_KEYBOARD_STATE.CLOSED) || keyboardStateChanged;
    }
    if (shellGeometryChanged || composerHeightChanged || keyboardStateChanged || anchorReconciled) {
        scheduleMobileViewportPostRender();
    }

}

if (window.visualViewport) {

    window.visualViewport.addEventListener(
        "resize",
        function () { scheduleMobileViewportSync("VV_RESIZE"); }
    );

    window.visualViewport.addEventListener(
        "scroll",
        function () { scheduleMobileViewportSync("VV_SCROLL"); }
    );

    syncMobileViewportHeight();

}

window.addEventListener("resize", function () { scheduleMobileViewportSync("WINDOW_RESIZE"); });

window.addEventListener(
    "orientationchange",
    function () {
        if (document.activeElement !== input) {
            mobileClosedViewportHeight = 0;
        }
        scheduleMobileViewportSync("ORIENTATION");
    }
);

if (input) {

    input.addEventListener("focus", function () {
        pendingMobileKeyboardControl = null;
        // Capture before VisualViewport shrink changes chat.clientHeight.
        captureMobileKeyboardOpenAnchor();
        setMobileKeyboardState(MOBILE_KEYBOARD_STATE.OPENING);
        scheduleMobileViewportSync("FOCUS");
    });
    input.addEventListener("blur", function () {
        recordViewportDebugEvent("BLUR");
        if (
            mobileKeyboardState !== MOBILE_KEYBOARD_STATE.DISMISSING
            && !pendingMobileKeyboardControl
        ) {
            // Native Done has no Veyro control activation to finish later.
            beginMobileKeyboardDismissal({ blurComposer: false });
        }
        scheduleMobileViewportSync("BLUR_SYNC");
    });

}

initialiseViewportDebugPanel();

// ======================================================
// SKILLS + COMPLETE CHAT HISTORY
// Recent Chats stays a quick sidebar list; this is the paginated management
// surface and intentionally loads only conversation metadata.
// ======================================================

function setHistoryError(message = "") {
    if (!historyError) return;
    historyError.textContent = message;
    historyError.hidden = !message;
}

function formatHistoryDate(value) {
    if (!value) return "";
    const date = new Date(String(value).replace(" ", "T") + (String(value).includes("T") ? "" : "Z"));
    if (Number.isNaN(date.getTime())) return "";
    return date.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}

function renderHistorySelectionState() {
    const count = selectedHistoryConversationIds.size;
    if (historySelectionBar) historySelectionBar.hidden = !historySelectionMode;
    if (historySelectToggle) historySelectToggle.hidden = historySelectionMode;
    if (historySelectionCount) historySelectionCount.textContent = `${count} selected`;
    if (historyDeleteSelected) {
        historyDeleteSelected.disabled = count === 0;
        historyDeleteSelected.textContent = count === 1 ? "Delete 1 chat" : `Delete ${count} chats`;
    }
}

function closeHistoryRowMenu() {
    activeHistoryRowMenuClose?.();
    activeHistoryRowMenuClose = null;
}

function restoreHistoryActionFocus(control) {
    if (!historyPanel || historyPanel.hidden || !control?.isConnected) return;
    requestAnimationFrame(function () { control.focus(); });
}

function renderHistoryList() {
    if (!historyList) return;
    closeHistoryRowMenu();
    historyList.replaceChildren();
    if (!historyItems.length && !historyLoading) {
        const empty = document.createElement("p");
        empty.className = "history-empty";
        empty.textContent = "No chats yet.";
        historyList.appendChild(empty);
    }

    historyItems.forEach(function (item) {
        const row = document.createElement("article");
        row.className = "history-row";
        row.dataset.conversationId = String(item.id);
        const selected = selectedHistoryConversationIds.has(item.id);
        row.classList.toggle("is-selected", selected);

        if (historySelectionMode) {
            const selection = document.createElement("label");
            selection.className = "history-row-select";
            const checkbox = document.createElement("input");
            checkbox.type = "checkbox";
            checkbox.checked = selected;
            checkbox.setAttribute("aria-label", `Select ${item.title}`);
            checkbox.addEventListener("change", function () {
                toggleHistorySelection(item.id, checkbox.checked);
            });
            selection.appendChild(checkbox);
            row.appendChild(selection);
        }

        const open = document.createElement("button");
        open.type = "button";
        open.className = "history-row-open";
        open.setAttribute("aria-label", historySelectionMode ? `Select ${item.title}` : `Open ${item.title}`);
        const title = document.createElement("span");
        title.className = "history-row-title";
        title.textContent = item.title || "New Chat";
        const meta = document.createElement("span");
        meta.className = "history-row-meta";
        meta.textContent = formatHistoryDate(item.created_at);
        open.append(title, meta);
        if (item.pinned) {
            const pin = document.createElement("i");
            pin.className = "fa-solid fa-thumbtack history-row-pin";
            pin.setAttribute("aria-label", "Pinned chat");
            pin.setAttribute("title", "Pinned chat");
            open.appendChild(pin);
        }
        open.addEventListener("click", async function () {
            if (historySelectionMode) {
                toggleHistorySelection(item.id, !selectedHistoryConversationIds.has(item.id));
                return;
            }
            await loadConversation(item.id);
            closeHistoryPanel();
            await loadConversations();
        });
        row.appendChild(open);

        if (!historySelectionMode) {
            const actions = document.createElement("button");
            actions.type = "button";
            actions.className = "history-row-action";
            actions.setAttribute("aria-label", `Actions for ${item.title}`);
            const icon = document.createElement("i");
            icon.className = "fa-solid fa-ellipsis";
            icon.setAttribute("aria-hidden", "true");
            actions.appendChild(icon);
            actions.addEventListener("click", function (event) {
                event.stopPropagation();
                showHistoryRowMenu(item, actions);
            });
            row.appendChild(actions);
        }
        historyList.appendChild(row);
    });
    if (historyLoadMore) historyLoadMore.hidden = !historyNextCursor || historyLoading;
    renderHistorySelectionState();
}

function toggleHistorySelection(id, selected) {
    if (selected) selectedHistoryConversationIds.add(id);
    else selectedHistoryConversationIds.delete(id);
    renderHistoryList();
}

function exitHistorySelectionMode() {
    historySelectionMode = false;
    selectedHistoryConversationIds.clear();
    renderHistoryList();
}

async function loadHistoryPage(reset = false) {
    if (historyLoading) return;
    if (reset) {
        historyItems = [];
        historyNextCursor = null;
        selectedHistoryConversationIds.clear();
    }
    historyLoading = true;
    setHistoryError("");
    renderHistoryList();
    try {
        const cursor = reset || !historyNextCursor ? "" : `?cursor=${encodeURIComponent(historyNextCursor)}`;
        const response = await fetch(`/api/conversations/history${cursor}`);
        if (isUnauthorized(response)) return;
        const data = await response.json().catch(function () { return {}; });
        if (!response.ok || !Array.isArray(data.conversations)) {
            throw new Error(data.error || "history_load_failed");
        }
        const seen = new Set(historyItems.map(function (item) { return item.id; }));
        historyItems.push(...data.conversations.filter(function (item) {
            return item && Number.isInteger(Number(item.id)) && !seen.has(item.id);
        }));
        historyNextCursor = Number.isInteger(Number(data.next_cursor)) ? Number(data.next_cursor) : null;
    } catch (error) {
        console.error("HISTORY LOAD ERROR:", error);
        setHistoryError(error.message || "Could not load chat history.");
    } finally {
        historyLoading = false;
        renderHistoryList();
    }
}

function openHistoryPanel() {
    if (!historyPanel) return;
    closeMessageActionMenu();
    closeAppearancePanel();
    closeSettingsPanel();
    closeMobileSidebar();
    historyPreviousFocus = document.activeElement;
    historyPanel.hidden = false;
    skillsNav?.classList.remove("active");
    historyNav?.classList.add("active");
    historyNav?.setAttribute("aria-expanded", "true");
    exitHistorySelectionMode();
    loadHistoryPage(true);
    requestAnimationFrame(function () { historyClose?.focus(); });
}

function closeHistoryPanel() {
    if (!historyPanel || historyPanel.hidden) return;
    closeHistoryRowMenu();
    historyPanel.hidden = true;
    historyNav?.classList.remove("active");
    skillsNav?.classList.add("active");
    historyNav?.setAttribute("aria-expanded", "false");
    exitHistorySelectionMode();
    if (historyPreviousFocus?.isConnected) historyPreviousFocus.focus();
    historyPreviousFocus = null;
    scheduleBreakReminderPresentation();
}

function skillsViewportBounds() {
    const viewport = window.visualViewport;
    if (!viewport) return { left: 0, top: 0, right: window.innerWidth, bottom: window.innerHeight };
    return {
        left: viewport.offsetLeft,
        top: viewport.offsetTop,
        right: viewport.offsetLeft + viewport.width,
        bottom: viewport.offsetTop + viewport.height,
    };
}

function clampSkillsPanelPosition(value, minimum, maximum) {
    return Math.max(minimum, Math.min(value, Math.max(minimum, maximum)));
}

function refreshSkillsPanelAnchorFromTrigger() {
    if (!skillsPanelTrigger) return;
    // Closing the mobile drawer moves its trigger off canvas. Its opening
    // rectangle is intentionally retained until the menu closes; all other
    // triggers are remeasured for layout and visual-viewport changes.
    if (skillsPanelTrigger === skillsNav && isMobileSidebarLayout() && !sidebar?.classList.contains("mobile-open")) {
        return;
    }
    const rect = skillsPanelTrigger.getBoundingClientRect();
    skillsPanelAnchorRect = {
        left: rect.left, right: rect.right,
        top: rect.top, bottom: rect.bottom,
    };
}

function positionSkillsPanel() {
    if (!skillsPanel || skillsPanel.hidden || !skillsPanelAnchorRect) return;
    refreshSkillsPanelAnchorFromTrigger();
    const anchor = skillsPanelAnchorRect;
    const panelRect = skillsPanel.getBoundingClientRect();
    const viewport = skillsViewportBounds();
    const gutter = 10;
    const isSidebarTrigger = skillsPanelTrigger === skillsNav;
    const rightCandidate = anchor.right + gutter;
    const leftCandidate = anchor.left - panelRect.width - gutter;
    const preferredLeft = isSidebarTrigger
        ? (rightCandidate + panelRect.width <= viewport.right - gutter ? rightCandidate : leftCandidate)
        : anchor.right - panelRect.width;
    let preferredTop = isSidebarTrigger ? anchor.top : anchor.top - panelRect.height - gutter;
    const composerRect = composer?.getBoundingClientRect();
    if (!isSidebarTrigger && composerRect && preferredTop + panelRect.height > composerRect.top) {
        preferredTop = composerRect.top - panelRect.height - gutter;
    }
    const left = clampSkillsPanelPosition(preferredLeft, viewport.left + gutter, viewport.right - panelRect.width - gutter);
    const top = clampSkillsPanelPosition(preferredTop, viewport.top + gutter, viewport.bottom - panelRect.height - gutter);
    skillsPanel.style.left = `${Math.round(left)}px`;
    skillsPanel.style.top = `${Math.round(top)}px`;
}

function scheduleSkillsPanelPosition() {
    if (!skillsPanel || skillsPanel.hidden || skillsPanelPositionFrame) return;
    skillsPanelPositionFrame = requestAnimationFrame(function () {
        skillsPanelPositionFrame = null;
        positionSkillsPanel();
    });
}

function openSkillsPanel(trigger) {
    if (!skillsPanel || !trigger) return;
    if (!skillsPanel.hidden && skillsPanelTrigger === trigger) {
        closeSkillsPanel({ restoreFocus: false });
        return;
    }
    closeAppearancePanel();
    closeSettingsPanel();
    const triggerRect = trigger.getBoundingClientRect();
    skillsPanelAnchorRect = {
        left: triggerRect.left, right: triggerRect.right,
        top: triggerRect.top, bottom: triggerRect.bottom,
    };
    closeMobileSidebar();
    skillsPanelPreviousFocus = document.activeElement;
    skillsPanelTrigger = trigger;
    skillsPanel.hidden = false;
    historyNav?.classList.remove("active");
    skillsNav?.classList.add("active");
    [skillsNav, pluginBtn].forEach(function (control) {
        control?.setAttribute("aria-expanded", String(control === trigger));
    });
    requestAnimationFrame(function () {
        positionSkillsPanel();
        thinkToggle?.focus();
    });
}

function closeSkillsPanel({ restoreFocus = false } = {}) {
    if (!skillsPanel || skillsPanel.hidden) return;
    skillsPanel.hidden = true;
    skillsPanel.style.removeProperty("top");
    skillsPanel.style.removeProperty("left");
    [skillsNav, pluginBtn].forEach(function (control) {
        control?.setAttribute("aria-expanded", "false");
    });
    const previousFocus = skillsPanelPreviousFocus;
    skillsPanelTrigger = null;
    skillsPanelAnchorRect = null;
    skillsPanelPreviousFocus = null;
    if (restoreFocus && previousFocus?.isConnected) previousFocus.focus();
    scheduleBreakReminderPresentation();
}

window.addEventListener("resize", scheduleSkillsPanelPosition, { passive: true });
window.addEventListener("orientationchange", scheduleSkillsPanelPosition, { passive: true });
if (window.visualViewport) {
    window.visualViewport.addEventListener("resize", scheduleSkillsPanelPosition, { passive: true });
    window.visualViewport.addEventListener("scroll", scheduleSkillsPanelPosition, { passive: true });
}

function showHistoryRowMenu(item, anchor) {
    closeHistoryRowMenu();
    const menu = document.createElement("div");
    menu.id = "historyRowMenu";
    menu.className = "history-row-menu";
    menu.setAttribute("role", "menu");
    const rename = document.createElement("button");
    rename.type = "button";
    rename.setAttribute("role", "menuitem");
    rename.textContent = "Rename";
    rename.addEventListener("click", function () {
        close(false);
        renameHistoryConversation(item, anchor);
    });
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "history-row-menu-delete";
    remove.setAttribute("role", "menuitem");
    remove.textContent = "Delete";
    remove.addEventListener("click", function () {
        close(false);
        deleteHistoryConversation(item, anchor);
    });
    menu.append(rename, remove);
    document.body.appendChild(menu);
    const rect = anchor.getBoundingClientRect();
    menu.style.top = `${Math.min(window.innerHeight - menu.offsetHeight - 8, rect.bottom)}px`;
    menu.style.left = `${Math.max(8, Math.min(rect.right - menu.offsetWidth, window.innerWidth - menu.offsetWidth - 8))}px`;
    const close = function (restoreFocus = true) {
        document.removeEventListener("pointerdown", onPointerDown, true);
        document.removeEventListener("keydown", onKeydown, true);
        menu.remove();
        if (activeHistoryRowMenuClose === close) activeHistoryRowMenuClose = null;
        if (restoreFocus) restoreHistoryActionFocus(anchor);
    };
    const onPointerDown = function (event) {
        if (!menu.contains(event.target) && event.target !== anchor) close();
    };
    const onKeydown = function (event) {
        if (event.key !== "Escape") return;
        event.preventDefault();
        event.stopPropagation();
        close();
    };
    activeHistoryRowMenuClose = close;
    document.addEventListener("pointerdown", onPointerDown, true);
    document.addEventListener("keydown", onKeydown, true);
    rename.focus();
}

function renameHistoryConversation(item, origin) {
    showChatInputModal({
        title: "Rename chat",
        value: item.title || "",
        placeholder: "Enter chat name",
        saveText: "Rename",
        overlayClass: "history-child-dialog",
        onClose: function () { restoreHistoryActionFocus(origin); },
        onSave: async function (title) {
            if (!title) return { ok: false, error: "Enter a chat name." };
            try {
                const response = await fetch("/rename_chat", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ id: item.id, title }),
                });
                if (isUnauthorized(response)) return { ok: false, error: "Please log in again." };
                const data = await response.json().catch(function () { return {}; });
                if (!response.ok || !data.success) return { ok: false, error: data.error || "Could not rename this chat." };
                item.title = title;
                renderHistoryList();
                await loadConversations();
                return { ok: true };
            } catch (error) {
                return { ok: false, error: "Could not rename this chat." };
            }
        },
    });
}

async function applyHistoryDeletion(deletedIds, newConversationId) {
    const deleted = new Set(deletedIds.map(Number));
    historyItems = historyItems.filter(function (item) { return !deleted.has(Number(item.id)); });
    selectedHistoryConversationIds.clear();
    historySelectionMode = false;
    renderHistoryList();
    await loadConversations();
    if (Number.isInteger(Number(newConversationId))) {
        await loadConversation(Number(newConversationId));
    }
}

function deleteHistoryConversation(item, origin) {
    const performDelete = async function () {
        try {
            const response = await fetch("/delete_chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ id: item.id }),
            });
            if (isUnauthorized(response)) return { ok: false, close: true };
            const data = await response.json().catch(function () { return {}; });
            if (!response.ok || !data.success) return { ok: false, error: data.error || "Could not delete this chat." };
            await applyHistoryDeletion([item.id], data.new_conversation_id);
            return { ok: true };
        } catch (error) {
            return { ok: false, error: "Could not delete this chat." };
        }
    };
    if (userPreferences.confirm_chat_delete) {
        showDeleteChatModal(item.title, performDelete, {
            overlayClass: "history-child-dialog",
            onClose: function () { restoreHistoryActionFocus(origin); },
        });
    }
    else performDelete().then(function (result) { if (!result?.ok) setHistoryError(result?.error || "Could not delete this chat."); });
}

function showHistoryBulkDeleteConfirmation(count, onConfirm, origin = historyDeleteSelected) {
    const existing = document.getElementById("historyBulkDeleteDialog");
    if (existing) return;
    const overlay = document.createElement("div");
    overlay.id = "historyBulkDeleteDialog";
    overlay.className = "chat-delete-modal history-child-dialog";
    overlay.setAttribute("role", "dialog");
    overlay.setAttribute("aria-modal", "true");
    overlay.setAttribute("aria-labelledby", "historyBulkDeleteTitle");
    overlay.setAttribute("aria-describedby", "historyBulkDeleteDescription");
    const card = document.createElement("div");
    card.className = "chat-delete-modal-card";
    const heading = document.createElement("h3");
    heading.id = "historyBulkDeleteTitle";
    heading.textContent = `Delete ${count} chats?`;
    const copy = document.createElement("p");
    copy.id = "historyBulkDeleteDescription";
    copy.textContent = "These conversations and their messages will be permanently removed.";
    const actions = document.createElement("div");
    actions.className = "chat-delete-modal-actions";
    const cancel = document.createElement("button");
    cancel.type = "button";
    cancel.className = "chat-delete-modal-cancel";
    cancel.textContent = "Cancel";
    const confirm = document.createElement("button");
    confirm.type = "button";
    confirm.className = "chat-delete-modal-confirm";
    confirm.textContent = `Delete ${count} chats`;
    actions.append(cancel, confirm);
    card.append(heading, copy, actions);
    overlay.appendChild(card);
    const close = function () {
        document.removeEventListener("keydown", onKeydown, true);
        overlay.remove();
        restoreHistoryActionFocus(origin);
    };
    const onKeydown = function (event) {
        if (event.key !== "Escape") return;
        event.preventDefault();
        event.stopPropagation();
        close();
    };
    cancel.addEventListener("click", close);
    overlay.addEventListener("click", function (event) { if (event.target === overlay) close(); });
    confirm.addEventListener("click", async function () {
        confirm.disabled = true;
        cancel.disabled = true;
        const result = await onConfirm();
        if (result?.ok) close();
        else {
            setHistoryError(result?.error || "Could not delete selected chats.");
            confirm.disabled = false;
            cancel.disabled = false;
        }
    });
    document.body.appendChild(overlay);
    document.addEventListener("keydown", onKeydown, true);
    requestAnimationFrame(function () { cancel.focus(); });
}

async function deleteSelectedHistoryConversations() {
    const ids = Array.from(selectedHistoryConversationIds);
    if (!ids.length) return { ok: false };
    try {
        const response = await fetch("/api/conversations/bulk-delete", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ conversation_ids: ids }),
        });
        if (isUnauthorized(response)) return { ok: false, error: "Please log in again." };
        const data = await response.json().catch(function () { return {}; });
        if (!response.ok || !data.success) return { ok: false, error: data.error || "Could not delete selected chats." };
        await applyHistoryDeletion(data.deleted_ids || ids, data.new_conversation_id);
        return { ok: true };
    } catch (error) {
        return { ok: false, error: "Could not delete selected chats." };
    }
}

if (skillsNav) skillsNav.addEventListener("click", function () { openSkillsPanel(skillsNav); });
if (pluginBtn) pluginBtn.addEventListener("click", function () { openSkillsPanel(pluginBtn); });
if (thinkToggle) thinkToggle.addEventListener("click", toggleThink);
if (deepResearchToggle) deepResearchToggle.addEventListener("click", toggleDeepResearch);
if (historyNav) historyNav.addEventListener("click", openHistoryPanel);
if (historyClose) historyClose.addEventListener("click", closeHistoryPanel);
if (historySelectToggle) historySelectToggle.addEventListener("click", function () {
    historySelectionMode = true;
    renderHistoryList();
});
if (historyCancelSelection) historyCancelSelection.addEventListener("click", exitHistorySelectionMode);
if (historyDeleteSelected) historyDeleteSelected.addEventListener("click", function () {
    const count = selectedHistoryConversationIds.size;
    if (!count) return;
    if (userPreferences.confirm_chat_delete) showHistoryBulkDeleteConfirmation(count, deleteSelectedHistoryConversations, historyDeleteSelected);
    else deleteSelectedHistoryConversations().then(function (result) { if (!result?.ok) setHistoryError(result?.error || "Could not delete selected chats."); });
});
if (historyLoadMore) historyLoadMore.addEventListener("click", function () { loadHistoryPage(false); });
if (historyPanel) historyPanel.addEventListener("click", function (event) { if (event.target === historyPanel) closeHistoryPanel(); });
document.addEventListener("pointerdown", function (event) {
    if (
        skillsPanel
        && !skillsPanel.hidden
        && !skillsPanel.contains(event.target)
        && !skillsPanelTrigger?.contains(event.target)
    ) {
        closeSkillsPanel();
    }
});
document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
        if (document.querySelector(".history-child-dialog") || document.getElementById("historyRowMenu")) return;
        closeHistoryPanel();
        closeSkillsPanel({ restoreFocus: true });
    }
});

// Start after every existing modal/controller has been declared so a restored
// due reminder can safely coordinate with those layers on first paint.
initialiseWellbeingReminder();
