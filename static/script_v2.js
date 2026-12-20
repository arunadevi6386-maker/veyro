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
const attachPlugins = document.getElementById("attachPlugins");
const visionBtn = document.getElementById("visionBtn");
const mobileCompactActionCluster = document.getElementById("mobileCompactActionCluster");
const mobileCompactActionRail = document.getElementById("mobileCompactActionRail");
const imagePreview = document.getElementById("imagePreview");
const composerAttachmentLane = document.getElementById("composerAttachmentLane");
const attachmentError = document.getElementById("attachmentError");
const generatePromptBtn = document.getElementById("generatePromptBtn");
const promptGenerationUtility = document.getElementById("promptGenerationUtility");
const promptGenerationHint = document.getElementById("promptGenerationHint");
const compactComposerAuxStack = document.getElementById("compactComposerAuxStack");
const composerNoticeLane = document.getElementById("composerNoticeLane");
const composerStateLane = document.getElementById("composerStateLane");
const composerDropOverlay = document.getElementById("composerDropOverlay");
const responseModeControl = document.getElementById("responseModeControl");
const responseModeButton = document.getElementById("responseModeButton");
const responseModeLabel = document.getElementById("responseModeLabel");
const responseModePopover = document.getElementById("responseModePopover");
const responseModeSlider = document.getElementById("responseModeSlider");
const responseModeValue = document.getElementById("responseModeValue");
const responseModeOpticalSlider = document.getElementById("responseModeOpticalSlider");
const responseModeOpticalSvg = document.getElementById("responseModeOpticalSvg");
const responseModeScene = document.getElementById("responseModeScene");
const responseModeIndicator = document.getElementById("responseModeIndicator");
const responseModeOpticalLayer = document.getElementById("responseModeOpticalLayer");
const responseModeSceneSample = document.getElementById("responseModeSceneSample");
const responseModeDisplacementMap = document.getElementById("responseModeDisplacementMap");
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
const sidebarRestoreBtn = document.getElementById("sidebarRestoreBtn");
const searchBtn = document.getElementById("searchBtn");
const sidebarToggle = document.getElementById("sidebarToggle");
const sidebarSearchPanel = document.getElementById("sidebarSearchPanel");
const sidebarSearchInput = document.getElementById("sidebarSearchInput");
const sidebarSearchClear = document.getElementById("sidebarSearchClear");
const sidebarSearchStatus = document.getElementById("sidebarSearchStatus");
const sidebarSearchResults = document.getElementById("sidebarSearchResults");
const themeToggle = document.getElementById("themeToggle");
const appearanceBtn = document.getElementById("appearanceBtn");
const appearancePanel = document.getElementById("appearancePanel");
const appearancePanelContent = document.getElementById("appearancePanelContent");
const appearanceDirectClose = document.getElementById("appearanceDirectClose");
const settingsBtn = document.getElementById("settingsBtn");
const settingsPanel = document.getElementById("settingsPanel");
const settingsTabs = Array.from(settingsPanel?.querySelectorAll("[data-settings-section]") || []);
const settingsClose = document.getElementById("settingsClose");
const settingsError = document.getElementById("settingsError");
const settingsContent = document.querySelector(".settings-content");
const settingsAppearanceSection = document.getElementById("settingsAppearanceSection");
const settingsInterfaceSection = document.getElementById("settingsInterfaceSection");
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
const hapticFeedbackSetting = document.getElementById("hapticFeedbackSetting");
const hapticFeedbackDescription = document.getElementById("hapticFeedbackDescription");
const responseStyleSetting = document.getElementById("responseStyleSetting");
const responseStyleControl = document.getElementById("responseStyleControl");
const responseStyleTrigger = document.getElementById("responseStyleTrigger");
const responseStyleValue = document.getElementById("responseStyleValue");
const responseStyleOptions = document.getElementById("responseStyleOptions");
const skillsNav = document.getElementById("skillsNav");
const skillsPanel = document.getElementById("skillsPanel");
const skillsPanelMessage = document.getElementById("skillsPanelMessage");
const skillsPanelDismiss = document.getElementById("skillsPanelDismiss");
const thinkToggle = document.getElementById("thinkToggle");
const deepResearchToggle = document.getElementById("deepResearchToggle");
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

const DEFAULT_ACCENT = VeyroAppearance.defaultAccent;
const DEFAULT_GLASS_OPACITY = VeyroAppearance.defaultGlassOpacity;
const HAPTIC_FEEDBACK_STORAGE_KEY = "veyro-haptic-feedback";
const RESPONSE_MODE_STORAGE_KEY = "veyro-response-mode";
const RESPONSE_MODES = Object.freeze({
    fast: "Fast",
    normal: "Normal",
    smart: "Smart",
});
const EFFECTIVE_TEXT_MODE_LABELS = Object.freeze({
    ...RESPONSE_MODES,
    think: "Think",
    deep_think: "Deep Think",
    deep_research: "Deep Research",
});
const DEFAULT_USER_PREFERENCES = Object.freeze({
    send_with_enter: true,
    confirm_chat_delete: true,
    auto_scroll_latest: true,
    think_enabled: false,
    deep_research_enabled: false,
    text_size: "default",
    icon_size: "default",
    response_style: "default",
    desktop_topbar_mode: "normal",
    mobile_topbar_visible: true,
    desktop_topbar_height: 48,
    desktop_sidebar_mode: "normal",
    desktop_sidebar_width: 300,
    composer_mode: "normal",
    voice_profile: "female",
    voice_fallback_mode: "browser",
});
const INTERFACE_SIZE_VALUES = Object.freeze(["small", "default", "large"]);
const VIEWPORT_DIAGNOSTICS_ENABLED = document.documentElement.dataset.viewportDiagnosticsEnabled === "true";
const VIEWPORT_DEBUG_ENABLED = VIEWPORT_DIAGNOSTICS_ENABLED
    && new URLSearchParams(window.location.search).get("viewportDebug") === "1";
const ACCENT_PRESETS = [
    "#4f8cff",
    "#16a085",
    "#d9903d",
    "#cf6475",
    "#718096"
];

let responseMode = "normal";
let effectiveTextModeOverride = null;
const RESPONSE_MODE_X = Object.freeze([60, 180, 300]);
let responseModeX = RESPONSE_MODE_X[1];
let responseModeTargetX = RESPONSE_MODE_X[1];
let responseModeGlass = 0;
let responseModeGlassTarget = 0;
let responseModeStretch = 1;
let responseModeDragging = false;
let responseModeActivePointer = null;
let responseModeAnimationFrame = null;
let responseModeLastFrame = 0;
let responseModePulseTimer = null;
let responseModeDisplacementTexture = null;
let activeConversationId = null;
let hapticFeedbackEnabled = readHapticFeedbackPreference();

// Small read-only context adapter shared by voice today and future session-bound
// modalities. Ownership is always revalidated by the server.
window.VeyroConversationContext = Object.freeze({
    currentId() {
        const conversationId = Number(activeConversationId);
        return Number.isSafeInteger(conversationId) && conversationId > 0
            ? conversationId : null;
    },
    voiceSessionConfig() {
        return Object.freeze({
            response_mode: normaliseResponseMode(responseMode),
            think_enabled: Boolean(userPreferences.think_enabled),
            deep_research_enabled: Boolean(userPreferences.deep_research_enabled),
        });
    },
});
let editResendMode = false;
let activeMessageActionMenu = null;
let activeNativeTextSelection = null;
let activeMobileLongPressCancel = null;
let sidebarSearchDebounceTimer = null;
let sidebarSearchController = null;
let sidebarSearchRequestId = 0;
let sendSuccessResetTimer = null;
let sendFlight = null;
let userPreferences = {
    ...DEFAULT_USER_PREFERENCES,
    desktop_topbar_mode: document.documentElement.dataset.desktopTopbarMode || "normal",
    mobile_topbar_visible: document.documentElement.dataset.mobileTopbarVisible !== "false",
    desktop_topbar_height: Number(document.documentElement.dataset.desktopTopbarHeight) || 48,
    desktop_sidebar_mode: document.documentElement.dataset.desktopSidebarMode || "normal",
    desktop_sidebar_width: Number(document.documentElement.dataset.desktopSidebarWidth) || 300,
    composer_mode: document.documentElement.dataset.composerMode || "normal",
    voice_profile: document.documentElement.dataset.voiceProfile === "male" ? "male" : "female",
    voice_fallback_mode: document.documentElement.dataset.voiceFallbackMode === "text_only" ? "text_only" : "browser",
};
window.VeyroPreferences = Object.freeze({
    get: function (key) { return userPreferences[key]; },
});
const MIN_VISIBLE_SIDEBAR_WIDTH = 72;
const SIDEBAR_COMPACT_MIN_WIDTH = 120;
const SIDEBAR_FULL_MIN_WIDTH = 220;
const DEFAULT_SIDEBAR_WIDTH = 300;
const MAX_SIDEBAR_WIDTH = 440;
const SIDEBAR_HIDE_OVERSHOOT_PX = 28;
let lastExpandedSidebarWidth = userPreferences.desktop_sidebar_width >= SIDEBAR_COMPACT_MIN_WIDTH
    ? userPreferences.desktop_sidebar_width
    : DEFAULT_SIDEBAR_WIDTH;
const savingSettings = new Set();
const preferenceSaveVersions = new Map();
let currentSubscriptionState = null;
let pendingSubscriptionPlanCode = null;
let subscriptionChangeInFlight = false;
let activeSubscriptionLimitHit = null;
let pendingSubscriptionLimitDialog = null;
let currentProfile = null;
let profileSaveInFlight = false;
let appearancePanelPreviousFocus = null;
let historyItems = [];
let historyNextCursor = null;
let historySelectionMode = false;
let historyLoading = false;
const selectedHistoryConversationIds = new Set();
let historyPreviousFocus = null;
const pageScrollLockOwners = new Set();
let skillsPanelPreviousFocus = null;
let skillsPanelTrigger = null;
let skillsPanelAnchorRect = null;

document.addEventListener("veyro:conversation-title-updated", function (event) {
    const conversationId = Number(event.detail?.conversationId);
    const title = String(event.detail?.title || "").trim();
    if (!Number.isSafeInteger(conversationId) || !title) return;
    const item = historyItems.find(function (candidate) {
        return Number(candidate.id) === conversationId;
    });
    if (!item) return;
    item.title = title;
    if (historyPanel && !historyPanel.hidden) renderHistoryList();
});
let skillsPanelPositionFrame = null;
let researchProgressTimer = null;
let activeHistoryRowMenuClose = null;
let subscriptionLimitPreviousFocus = null;
let lastSubscriptionLimitDialogKey = null;
let lastSubscriptionLimitDialogAt = 0;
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

// These request and mobile-runtime bindings are used by handlers and async
// startup work installed below. Keep their single authoritative declarations
// ahead of every path that can invoke those handlers.
let authRedirecting = false;
let askInFlight = false;
let pendingRateLimitedRequest = null;
let rateLimitNotice = null;
let activeAskRequest = null;
let nextAskRequestId = 1;
const ASK_REQUEST_TIMEOUT_MS = 28_000;
const VOICE_STREAM_CONTENT_TYPE = "application/x-ndjson";
const CHAT_STREAM_CONTENT_TYPE = "application/x-ndjson";
const CHAT_STREAM_DEBUG = new URLSearchParams(window.location.search).get("chat_stream_debug") === "1";
const ASK_TERMINAL_STATE = Object.freeze({
    PENDING: "pending",
    SUCCESS: "success",
    VALIDATION_ERROR: "validation_error",
    RETRYABLE_ERROR: "retryable_error",
    ABORTED: "aborted",
});

let lastKeyboardInset = 0;
let mobileClosedViewportHeight = 0;
let mobileViewportSyncFrame = null;
let mobileViewportPostRenderFrame = null;
let mobileVisibleFrameWriteRaf = null;
let mobileViewportRenderVersion = 0;
let mobileViewportGeneration = 0;
let mobileViewportSampleSequence = 0;
let lastAppliedMobileViewportSampleSequence = 0;
let pendingMobileViewportSample = null;
let pendingMobileVisibleFrameGeometry = null;
let mobileComposerMeasurementVersion = 0;
let lastMeasuredMobileComposerVersion = -1;
let lastAcceptedMobileViewportGeometry = null;
let mobileViewportTransitionBaseline = null;
let pendingSuspiciousMobileViewportSample = null;
let mobileViewportStateStability = null;
let mobileViewportTransitionActive = false;
let pendingNonessentialChatScroll = false;
let mobileKeyboardOpenAnchor = null;
let lastAppliedMobileVisibleFrame = null;
let lastMeasuredMobileViewportWidth = null;
let pendingMobileVisibleFrameHeightChanged = false;
let lastAppliedComposerHeight = null;
let pendingTouchSendCompatibilityClick = false;
let pendingMobileCompactPrimaryClick = false;
let mobileCompactPrimaryGesture = null;
let primaryComposerActionUpdateQueued = false;
const MOBILE_COMPACT_PRIMARY_HOLD_MS = 300;
const MOBILE_VIEWPORT_GEOMETRY_TOLERANCE = 0.5;
const MOBILE_VIEWPORT_CLOSED_HEIGHT_TOLERANCE = 8;
const MOBILE_VIEWPORT_STATE_STABILITY_TOLERANCE = 4;
const MOBILE_VIEWPORT_STATE_STABLE_SAMPLE_COUNT = 2;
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
const VIEWPORT_DEBUG_EVENT_LIMIT = 100;
let viewportDebugPanel = null;
let viewportDebugEvents = [];
let viewportDebugStartedAt = performance.now();
const VIEWPORT_TRACE_VERSION = 1;
const VIEWPORT_TRACE_CAPACITY = 320;
let viewportTraceActive = false;
let viewportTraceEvents = null;
let viewportTraceWriteIndex = 0;
let viewportTraceEventCount = 0;
let viewportTraceAnchorReconciled = false;
let viewportTraceExportInFlight = false;
let viewportTraceBrandTapTimes = [];
let viewportTraceSessionId = null;
let viewportTraceSessionStartedAt = null;
const MOBILE_KEYBOARD_DISMISS_CONTROL_SELECTOR = [
    "#responseModeButton", "#attachBtn", "#pluginBtn",
    "#attachImage", "#attachDocument", "#attachCamera",
    "#themeToggle", "#appearanceBtn", "#subscriptionButton",
    "#settingsBtn", "#accountProfileBtn", "#mobileMenuBtn", "#sidebarToggle",
    ".assistant-response-actions button", ".message-action-button",
    ".message-action-menu-item", ".copyBtn", ".veyro-copy-button",
    ".veyro-code-tool-button", ".veyro-code-more-menu-item",
    "[data-feedback-rating]", ".sidebar button", ".sidebar a",
].join(", ");

const MAX_SELECTED_CONTEXT_CHARS = 4000;
const CHAT_LATEST_THRESHOLD_PX = 160;

const composerNoticeHomes = [promptGenerationHint, attachmentError, document.getElementById("speechStatus")]
    .filter(Boolean)
    .map(function (surface) {
        const marker = document.createComment(`veyro-${surface.id}-home`);
        surface.after(marker);
        surface.dataset.composerNotice = "true";
        return { surface, marker };
    });

const composerAttachmentHome = imagePreview ? document.createComment("veyro-imagePreview-home") : null;
if (imagePreview && composerAttachmentHome) imagePreview.after(composerAttachmentHome);

const composerStateHomes = [editResendNotice, selectedContextChip, mediaComposerMode]
    .filter(Boolean)
    .map(function (surface) {
        const marker = document.createComment(`veyro-${surface.id}-home`);
        surface.after(marker);
        surface.dataset.composerState = "true";
        return { surface, marker };
    });

function showVeyroNotice(options) {
    if (window.VeyroNoticeLifetime?.show) {
        window.VeyroNoticeLifetime.show(options);
        return;
    }
    const surface = options?.surface;
    if (!surface) return;
    surface.textContent = options.message || "";
    surface.hidden = !options.message;
    if (options.type) surface.dataset.state = options.type;
    else delete surface.dataset.state;
}

function clearVeyroNoticeLifetime(surface) {
    window.VeyroNoticeLifetime?.clear(surface);
}

function syncComposerNoticePlacement() {
    if (!composerNoticeLane) return;
    const compact = document.documentElement.dataset.composerMode === "compact";
    composerNoticeHomes.forEach(function ({ surface, marker }) {
        if (compact) composerNoticeLane.appendChild(surface);
        else marker.parentNode?.insertBefore(surface, marker);
    });
}

function syncComposerAttachmentPlacement() {
    if (!imagePreview || !composerAttachmentLane || !composerAttachmentHome) return;
    const compact = document.documentElement.dataset.composerMode === "compact";
    if (compact) composerAttachmentLane.appendChild(imagePreview);
    else composerAttachmentHome.parentNode?.insertBefore(imagePreview, composerAttachmentHome);
}

function syncComposerStatePlacement() {
    if (!composerStateLane) return;
    const compact = document.documentElement.dataset.composerMode === "compact";
    composerStateHomes.forEach(function ({ surface, marker }) {
        if (compact) composerStateLane.appendChild(surface);
        else marker.parentNode?.insertBefore(surface, marker);
    });
}

function updateCompactComposerAuxHeight() {
    const root = document.documentElement;
    const compact = root.dataset.composerMode === "compact";
    const height = compact && compactComposerAuxStack
        ? Math.ceil(compactComposerAuxStack.getBoundingClientRect().height)
        : 0;
    root.style.setProperty("--compact-composer-aux-height", `${height}px`);
}

if (compactComposerAuxStack && typeof ResizeObserver === "function") {
    const compactComposerAuxObserver = new ResizeObserver(updateCompactComposerAuxHeight);
    compactComposerAuxObserver.observe(compactComposerAuxStack);
}

function compactTextareaHasMultipleVisualLines() {
    if (
        !input
        || !input.value
        || document.documentElement.dataset.composerMode !== "compact"
    ) return false;
    const style = window.getComputedStyle(input);
    const lineHeight = Number.parseFloat(style.lineHeight);
    const padding = Number.parseFloat(style.paddingTop) + Number.parseFloat(style.paddingBottom);
    if (!Number.isFinite(lineHeight) || lineHeight <= 0) return false;
    return input.scrollHeight - padding > lineHeight + 1;
}

function updateCompactComposerExpansion() {
    if (!composerInputBox) return;
    const wasExpanded = composerInputBox.classList.contains("is-compact-expanded");

    // Every reconciliation starts from the authoritative one-row geometry.
    // This prevents a Normal-mode inline height (and a previous Compact class)
    // from becoming the input to the next Compact measurement.
    composerInputBox.classList.remove("is-compact-expanded");
    composerInputBox.dataset.compactExpanded = "false";
    if (input) input.style.height = "auto";

    if (document.documentElement.dataset.composerMode !== "compact") {
        // Normal mode retains autosizing for real draft text, while an empty
        // textarea stays one row regardless of how its placeholder wraps.
        if (input?.value) input.style.height = `${input.scrollHeight}px`;
        return;
    }

    const expanded = compactTextareaHasMultipleVisualLines();
    const changed = wasExpanded !== expanded;
    composerInputBox.classList.toggle("is-compact-expanded", expanded);
    composerInputBox.dataset.compactExpanded = String(expanded);
    if (expanded && input) {
        input.style.height = `${input.scrollHeight}px`;
    }
    if (changed && window.matchMedia("(max-width: 768px)").matches) {
        markMobileComposerLayoutDirty("COMPACT_MULTILINE");
    }
}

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

function applyGlassOpacity(value, persist = true) {
    const opacity = VeyroAppearance.applyGlassOpacity(value, persist);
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

function addMediaQueryChangeListener(query, listener) {
    if (!query || typeof listener !== "function") return;
    if (typeof query.addEventListener === "function") {
        query.addEventListener("change", listener);
    } else if (typeof query.addListener === "function") {
        query.addListener(listener);
    }
}

function applyTheme(theme, persist = true) {
    closeMessageActionMenu();
    const { preference, theme: nextTheme } = VeyroAppearance.applyTheme(theme, persist);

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
        const selected = button.dataset.themeChoice === preference;
        button.classList.toggle("active", selected);
        button.setAttribute("aria-pressed", String(selected));
    });

    updateGlassControls(nextTheme);
    window.dispatchEvent(new CustomEvent("veyro:appearance-changed", {
        detail: {
            preference,
            theme: nextTheme,
            accent: getComputedStyle(document.documentElement).getPropertyValue("--accent-color").trim() || DEFAULT_ACCENT,
        },
    }));
}

function applyAccent(color, persist = true) {
    const accent = VeyroAppearance.applyAccent(color, persist);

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
    window.dispatchEvent(new CustomEvent("veyro:appearance-changed", {
        detail: {
            preference: document.documentElement.dataset.themePreference || "dark",
            theme: document.documentElement.dataset.theme || "dark",
            accent,
        },
    }));
}

function restoreAppearanceSectionToSettings() {
    if (!settingsAppearanceSection || !settingsContent || settingsAppearanceSection.parentElement === settingsContent) {
        return;
    }
    settingsContent.insertBefore(settingsAppearanceSection, settingsInterfaceSection || settingsAccountSection || null);
    settingsAppearanceSection.setAttribute("aria-labelledby", "settingsAppearanceTab");
    settingsAppearanceSection.hidden = true;
}

function closeAppearancePanel({ restoreFocus = true } = {}) {
    if (!appearancePanel || appearancePanel.hidden) {
        appearanceBtn?.setAttribute("aria-expanded", "false");
        return;
    }
    appearancePanel.hidden = true;
    restoreAppearanceSectionToSettings();
    appearanceBtn?.setAttribute("aria-expanded", "false");
    const previousFocus = appearancePanelPreviousFocus;
    appearancePanelPreviousFocus = null;
    if (restoreFocus && previousFocus?.isConnected) {
        previousFocus.focus({ preventScroll: true });
    }
    scheduleBreakReminderPresentation();
}

function openAppearancePanel() {
    if (!appearancePanel || !appearancePanelContent || !settingsAppearanceSection) {
        openSettingsPanel("appearance");
        return;
    }
    appearancePanelPreviousFocus = document.activeElement;
    closeSettingsPanel();
    settingsAppearanceSection.hidden = false;
    settingsAppearanceSection.setAttribute("aria-labelledby", "appearanceDirectTitle");
    appearancePanelContent.appendChild(settingsAppearanceSection);
    appearancePanel.hidden = false;
    appearanceBtn?.setAttribute("aria-expanded", "true");
    window.requestAnimationFrame(function () { appearanceDirectClose?.focus(); });
}

const appearanceRoot = document.documentElement;
applyTheme(appearanceRoot.dataset.themePreference, false);
applyAccent(appearanceRoot.style.getPropertyValue("--send-accent-color"), false);
applyGlassOpacity(Math.round(Number(appearanceRoot.style.getPropertyValue("--glass-opacity")) * 100), false);
renderHapticFeedbackPreference();
VeyroAppearance.watch({ theme: applyTheme, accent: applyAccent, glass: applyGlassOpacity });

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

if (appearanceDirectClose) {
    appearanceDirectClose.addEventListener("click", function () {
        closeAppearancePanel();
    });
}

if (appearancePanel) {
    appearancePanel.addEventListener("click", function (event) {
        if (event.target === appearancePanel) closeAppearancePanel();
    });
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

settingsTabs.forEach(function (tab) {
    tab.addEventListener("click", function () {
        selectSettingsSection(tab.dataset.settingsSection, { focusTab: false });
    });
});

document.querySelectorAll("[data-setting]").forEach(function (control) {
    control.addEventListener("change", function () {
        saveUserPreference(
            control.dataset.setting,
            control.type === "checkbox" ? control.checked : control.value,
            control,
        );
    });
});

function responseStyleOptionButtons() {
    return Array.from(responseStyleOptions?.querySelectorAll("[data-response-style-value]") || []);
}

function isResponseStyleOpen() {
    return Boolean(responseStyleOptions && !responseStyleOptions.hidden);
}

function setResponseStyleOpen(open, { focusSelected = false, restoreFocus = false } = {}) {
    if (!responseStyleOptions || !responseStyleTrigger) return;
    const nextOpen = Boolean(open) && !responseStyleTrigger.disabled;
    responseStyleOptions.hidden = !nextOpen;
    responseStyleTrigger.setAttribute("aria-expanded", String(nextOpen));
    if (nextOpen && focusSelected) {
        const selected = responseStyleOptionButtons().find(function (option) {
            return option.getAttribute("aria-selected") === "true";
        });
        selected?.focus({ preventScroll: true });
    } else if (!nextOpen && restoreFocus) {
        responseStyleTrigger.focus({ preventScroll: true });
    }
}

function toggleResponseStyleSelect() {
    setResponseStyleOpen(!isResponseStyleOpen());
}

function renderResponseStyleSelect() {
    const value = userPreferences.response_style || "default";
    const selected = responseStyleOptionButtons().find(function (option) {
        return option.dataset.responseStyleValue === value;
    }) || responseStyleOptionButtons()[0];
    if (!selected) return;
    if (responseStyleSetting) responseStyleSetting.value = selected.dataset.responseStyleValue;
    if (responseStyleValue) responseStyleValue.textContent = selected.textContent;
    responseStyleOptionButtons().forEach(function (option) {
        option.setAttribute("aria-selected", String(option === selected));
    });
}

function chooseResponseStyle(value) {
    const selected = responseStyleOptionButtons().find(function (option) {
        return option.dataset.responseStyleValue === value;
    });
    if (!selected || savingSettings.has("response_style")) return;
    setResponseStyleOpen(false);
    saveUserPreference("response_style", value, responseStyleTrigger);
}

if (responseStyleTrigger) {
    responseStyleTrigger.addEventListener("click", function () {
        toggleResponseStyleSelect();
    });
    responseStyleTrigger.addEventListener("keydown", function (event) {
        if (["ArrowDown", "ArrowUp"].includes(event.key)) {
            event.preventDefault();
            setResponseStyleOpen(true, { focusSelected: true });
        } else if (event.key === "Escape") {
            setResponseStyleOpen(false);
        }
    });
}

responseStyleOptionButtons().forEach(function (option) {
    option.addEventListener("click", function () {
        chooseResponseStyle(option.dataset.responseStyleValue);
    });
    option.addEventListener("keydown", function (event) {
        const options = responseStyleOptionButtons();
        const index = options.indexOf(option);
        if (event.key === "Escape") {
            event.preventDefault();
            setResponseStyleOpen(false, { restoreFocus: true });
        } else if (["ArrowDown", "ArrowUp", "Home", "End"].includes(event.key)) {
            event.preventDefault();
            const nextIndex = event.key === "Home" ? 0
                : event.key === "End" ? options.length - 1
                    : (index + (event.key === "ArrowDown" ? 1 : -1) + options.length) % options.length;
            options[nextIndex]?.focus({ preventScroll: true });
        }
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

document.querySelectorAll("[data-voice-setting]").forEach(function (control) {
    control.addEventListener("click", function () {
        const value = control.dataset.voiceSetting;
        if (!["female", "male"].includes(value) || savingSettings.has("voice_profile")) return;
        saveUserPreference("voice_profile", value, control);
    });
});

document.querySelectorAll("[data-voice-fallback-setting]").forEach(function (control) {
    control.addEventListener("click", function () {
        const value = control.dataset.voiceFallbackSetting;
        if (!["browser", "text_only"].includes(value) || savingSettings.has("voice_fallback_mode")) return;
        saveUserPreference("voice_fallback_mode", value, control);
    });
});

document.querySelectorAll("[data-interface-setting]").forEach(function (control) {
    control.addEventListener("click", function () {
        const key = control.dataset.interfaceSetting;
        const choice = control.dataset.interfaceValue;
        if (savingSettings.has(key)) return;

        let value = choice;
        if (key === "mobile_topbar_visible") {
            value = choice === "true";
        } else if (key === "desktop_topbar_mode" || key === "desktop_sidebar_mode") {
            value = choice === "visible" ? "normal" : "hidden";
        }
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

if (hapticFeedbackSetting) {
    hapticFeedbackSetting.addEventListener("change", function () {
        setHapticFeedbackPreference(hapticFeedbackSetting.checked);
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
        responseStyleOptions &&
        isResponseStyleOpen() &&
        !responseStyleControl?.contains(event.target)
    ) {
        setResponseStyleOpen(false);
    }
    if (
        settingsPanel &&
        !settingsPanel.hidden &&
        !settingsPanel.contains(event.target) &&
        !settingsBtn?.contains(event.target) &&
        !accountProfileBtn?.contains(event.target)
    ) {
        closeSettingsPanel();
    }
    if (
        appearancePanel &&
        !appearancePanel.hidden &&
        !appearancePanel.contains(event.target) &&
        !appearanceBtn?.contains(event.target)
    ) {
        closeAppearancePanel({ restoreFocus: false });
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

function readHapticFeedbackPreference() {
    try {
        return localStorage.getItem(HAPTIC_FEEDBACK_STORAGE_KEY) === "true";
    } catch (_error) {
        return false;
    }
}

function supportsVibrationHaptics() {
    return typeof navigator.vibrate === "function";
}

function renderHapticFeedbackPreference() {
    if (hapticFeedbackSetting) hapticFeedbackSetting.checked = hapticFeedbackEnabled;
    if (!hapticFeedbackDescription) return;
    hapticFeedbackDescription.textContent = supportsVibrationHaptics()
        ? "Subtle typing pulses on devices with a vibration motor."
        : "Vibration is unavailable on this device or browser.";
}

function setHapticFeedbackPreference(enabled) {
    hapticFeedbackEnabled = enabled === true;
    try {
        localStorage.setItem(HAPTIC_FEEDBACK_STORAGE_KEY, String(hapticFeedbackEnabled));
    } catch (_error) {
        // The page-scoped preference still works when storage is unavailable.
    }
    renderHapticFeedbackPreference();
}

function veyroVibrate(pattern) {

    try {

        if (
            !hapticFeedbackEnabled ||
            !supportsVibrationHaptics() ||
            window.matchMedia("(prefers-reduced-motion: reduce)").matches
        ) {
            return false;
        }

        return navigator.vibrate(pattern) === true;

    } catch (error) {

        // Haptic feedback is optional.
        // Never let vibration break the UI.
        console.debug(
            "Veyro haptic unavailable:",
            error
        );
        return false;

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
const imageLightboxStage = document.getElementById("imageLightboxStage");
const lightboxCloseBtn = document.getElementById("lightboxCloseBtn");
const lightboxZoomOutBtn = document.getElementById("lightboxZoomOutBtn");
const lightboxZoomInBtn = document.getElementById("lightboxZoomInBtn");
const lightboxDownloadBtn = document.getElementById("lightboxDownloadBtn");
const lightboxShareBtn = document.getElementById("lightboxShareBtn");
const lightboxPreviousBtn = document.getElementById("lightboxPreviousBtn");
const lightboxNextBtn = document.getElementById("lightboxNextBtn");
const lightboxImagePosition = document.getElementById("lightboxImagePosition");
const LIGHTBOX_MIN_ZOOM = 1;
const LIGHTBOX_MAX_ZOOM = 5;
const LIGHTBOX_ZOOM_STEP = 0.25;

const imageViewerState = {
    images: [],
    index: 0,
    zoom: LIGHTBOX_MIN_ZOOM,
    panX: 0,
    panY: 0,
    previousFocus: null,
    pointers: new Map(),
    gesture: null,
    ignoreBackdropClick: false,
    suppressSwipe: false,
};

function isImageViewerOpen() {
    return Boolean(imageLightbox && !imageLightbox.hidden && imageLightbox.classList.contains("open"));
}

function imageSourceFromElement(image) {
    if (!image || image === lightboxImg || image.closest("#imageLightbox")) {
        return "";
    }
    return image.currentSrc || image.src || "";
}

function viewerImagesFor(image) {
    const group = image.closest("[data-image-gallery], .sent-user-image-gallery")
        || image.closest(".message");
    const candidates = group ? Array.from(group.querySelectorAll("img")) : [image];
    const images = candidates.filter(function (candidate) {
        return Boolean(imageSourceFromElement(candidate));
    }).map(function (candidate) {
        return {
            src: imageSourceFromElement(candidate),
            alt: candidate.alt || "Image",
        };
    });
    return images.length ? images : [{ src: imageSourceFromElement(image), alt: image.alt || "Image" }];
}

function resetImageViewerTransform() {
    imageViewerState.zoom = LIGHTBOX_MIN_ZOOM;
    imageViewerState.panX = 0;
    imageViewerState.panY = 0;
    imageViewerState.pointers.clear();
    imageViewerState.gesture = null;
    imageViewerState.ignoreBackdropClick = false;
    imageViewerState.suppressSwipe = false;
    updateImageViewerTransform();
}

function imageViewerPanBounds(zoom = imageViewerState.zoom) {
    if (!imageLightboxStage || !lightboxImg) return { x: 0, y: 0 };
    const imageWidth = lightboxImg.offsetWidth || 0;
    const imageHeight = lightboxImg.offsetHeight || 0;
    return {
        x: Math.max(0, (imageWidth * zoom - imageLightboxStage.clientWidth) / 2),
        y: Math.max(0, (imageHeight * zoom - imageLightboxStage.clientHeight) / 2),
    };
}

function constrainImageViewerPan() {
    const bounds = imageViewerPanBounds();
    imageViewerState.panX = Math.max(-bounds.x, Math.min(bounds.x, imageViewerState.panX));
    imageViewerState.panY = Math.max(-bounds.y, Math.min(bounds.y, imageViewerState.panY));
}

function updateImageViewerTransform() {
    if (!lightboxImg) return;
    constrainImageViewerPan();
    lightboxImg.style.transform = `translate3d(${imageViewerState.panX}px, ${imageViewerState.panY}px, 0) scale(${imageViewerState.zoom})`;
    lightboxImg.classList.toggle("is-zoomed", imageViewerState.zoom > LIGHTBOX_MIN_ZOOM);
    if (imageLightboxStage) {
        imageLightboxStage.classList.toggle("is-pannable", imageViewerState.zoom > LIGHTBOX_MIN_ZOOM);
    }
    if (lightboxZoomOutBtn) lightboxZoomOutBtn.disabled = imageViewerState.zoom <= LIGHTBOX_MIN_ZOOM;
    if (lightboxZoomInBtn) lightboxZoomInBtn.disabled = imageViewerState.zoom >= LIGHTBOX_MAX_ZOOM;
}

function setImageViewerZoom(nextZoom) {
    const boundedZoom = Math.max(LIGHTBOX_MIN_ZOOM, Math.min(LIGHTBOX_MAX_ZOOM, nextZoom));
    imageViewerState.zoom = boundedZoom <= LIGHTBOX_MIN_ZOOM + 0.005
        ? LIGHTBOX_MIN_ZOOM
        : boundedZoom;
    if (imageViewerState.zoom === LIGHTBOX_MIN_ZOOM) {
        imageViewerState.panX = 0;
        imageViewerState.panY = 0;
    }
    updateImageViewerTransform();
}

function setImageViewerZoomAtPoint(nextZoom, clientX, clientY) {
    if (!imageLightboxStage) {
        setImageViewerZoom(nextZoom);
        return;
    }
    const previousZoom = imageViewerState.zoom;
    const boundedZoom = Math.max(LIGHTBOX_MIN_ZOOM, Math.min(LIGHTBOX_MAX_ZOOM, nextZoom));
    const zoom = boundedZoom <= LIGHTBOX_MIN_ZOOM + 0.005
        ? LIGHTBOX_MIN_ZOOM
        : boundedZoom;
    if (previousZoom === zoom) return;
    const stage = imageLightboxStage.getBoundingClientRect();
    const pointX = clientX - stage.left - imageLightboxStage.clientWidth / 2;
    const pointY = clientY - stage.top - imageLightboxStage.clientHeight / 2;
    const scaleChange = zoom / previousZoom;
    imageViewerState.zoom = zoom;
    if (zoom === LIGHTBOX_MIN_ZOOM) {
        imageViewerState.panX = 0;
        imageViewerState.panY = 0;
    } else {
        imageViewerState.panX += pointX * (1 - scaleChange);
        imageViewerState.panY += pointY * (1 - scaleChange);
    }
    updateImageViewerTransform();
}

function updateImageViewerNavigation() {
    const multiple = imageViewerState.images.length > 1;
    [lightboxPreviousBtn, lightboxNextBtn].forEach(function (button) {
        if (button) button.hidden = !multiple;
    });
    if (lightboxImagePosition) {
        lightboxImagePosition.hidden = !multiple;
        lightboxImagePosition.textContent = multiple
            ? `${imageViewerState.index + 1} of ${imageViewerState.images.length}`
            : "";
    }
}

function displayImageViewerItem(index) {
    const images = imageViewerState.images;
    if (!images.length || !lightboxImg) return;
    imageViewerState.index = (index + images.length) % images.length;
    const item = images[imageViewerState.index];
    resetImageViewerTransform();
    lightboxImg.alt = item.alt || "Full size image";
    lightboxImg.src = item.src;
    updateImageViewerNavigation();
}

function openImageLightbox(src, opener, gallery) {
    if (!imageLightbox || !lightboxImg || !src) return;
    const images = Array.isArray(gallery) && gallery.length ? gallery : [{ src, alt: "Full size image" }];
    imageViewerState.images = images.filter(function (item) { return item && item.src; });
    const selectedIndex = imageViewerState.images.findIndex(function (item) { return item.src === src; });
    imageViewerState.index = selectedIndex >= 0 ? selectedIndex : 0;
    if (opener instanceof HTMLElement) opener.tabIndex = -1;
    imageViewerState.previousFocus = opener instanceof HTMLElement ? opener : document.activeElement;
    document.documentElement.classList.add("image-lightbox-open");
    document.body.classList.add("image-lightbox-open");
    imageLightbox.hidden = false;
    imageLightbox.classList.add("open");
    displayImageViewerItem(imageViewerState.index);
    window.requestAnimationFrame(function () {
        (lightboxCloseBtn || imageLightbox).focus({ preventScroll: true });
    });
}

function closeImageLightbox() {
    if (!isImageViewerOpen() || !lightboxImg) return;
    const previousFocus = imageViewerState.previousFocus;
    imageLightbox.classList.remove("open");
    imageLightbox.hidden = true;
    lightboxImg.removeAttribute("src");
    resetImageViewerTransform();
    imageViewerState.images = [];
    document.documentElement.classList.remove("image-lightbox-open");
    document.body.classList.remove("image-lightbox-open");
    if (previousFocus && previousFocus.isConnected && typeof previousFocus.focus === "function") {
        previousFocus.focus({ preventScroll: true });
    }
    imageViewerState.previousFocus = null;
}

function moveImageViewer(direction) {
    if (imageViewerState.images.length > 1) {
        displayImageViewerItem(imageViewerState.index + direction);
    }
}

function imageViewerFilename(src, type) {
    const extensionByType = { "image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/gif": "gif" };
    try {
        const filename = new URL(src, window.location.href).pathname.split("/").pop();
        if (filename && /\.(?:jpe?g|png|webp|gif)$/i.test(filename)) return filename;
    } catch (error) {
        // A data URL has no filename; use the content type fallback below.
    }
    return `veyro-image.${extensionByType[type] || "png"}`;
}

function triggerImageDownload(href, filename) {
    const link = document.createElement("a");
    link.href = href;
    link.download = filename;
    link.rel = "noopener";
    link.style.display = "none";
    document.body.appendChild(link);
    link.click();
    link.remove();
}

async function downloadLightboxImage() {
    const src = lightboxImg && lightboxImg.currentSrc;
    if (!src) return;
    try {
        const response = await fetch(src);
        if (!response.ok) throw new Error("Image download was unavailable");
        const blob = await response.blob();
        const objectUrl = URL.createObjectURL(blob);
        triggerImageDownload(objectUrl, imageViewerFilename(src, blob.type));
        window.setTimeout(function () { URL.revokeObjectURL(objectUrl); }, 1000);
    } catch (error) {
        // Browsers may block cross-origin fetches. Let their native download handling try.
        try { triggerImageDownload(src, imageViewerFilename(src)); } catch (fallbackError) { /* optional action */ }
    }
}

function shareableImageUrl(src) {
    try {
        const url = new URL(src, window.location.href);
        return ["http:", "https:"].includes(url.protocol) ? url.href : "";
    } catch (error) {
        return "";
    }
}

async function copyImageViewerUrl(url) {
    if (!url) return false;
    try {
        if (navigator.clipboard && navigator.clipboard.writeText && window.isSecureContext) {
            await navigator.clipboard.writeText(url);
            return true;
        }
        const textarea = document.createElement("textarea");
        textarea.value = url;
        textarea.style.position = "fixed";
        textarea.style.left = "-9999px";
        document.body.appendChild(textarea);
        textarea.select();
        const copied = document.execCommand("copy");
        textarea.remove();
        return copied;
    } catch (error) {
        return false;
    }
}

async function shareLightboxImage() {
    const src = lightboxImg && lightboxImg.currentSrc;
    if (!src) return;
    const url = shareableImageUrl(src);
    try {
        if (navigator.share) {
            try {
                const response = await fetch(src);
                if (!response.ok) throw new Error("Image sharing was unavailable");
                const blob = await response.blob();
                const file = new File([blob], imageViewerFilename(src, blob.type), { type: blob.type || "image/png" });
                if (!navigator.canShare || navigator.canShare({ files: [file] })) {
                    await navigator.share({ files: [file], title: "Veyro image" });
                    return;
                }
            } catch (error) {
                if (error && error.name === "AbortError") return;
            }
            if (url) {
                await navigator.share({ title: "Veyro image", url });
                return;
            }
        }
        await copyImageViewerUrl(url);
    } catch (error) {
        // Sharing is optional. The viewer remains usable if a browser rejects it.
    }
}

function imageViewerDistance(first, second) {
    return Math.hypot(first.clientX - second.clientX, first.clientY - second.clientY);
}

function imageViewerCenter(first, second) {
    return {
        clientX: (first.clientX + second.clientX) / 2,
        clientY: (first.clientY + second.clientY) / 2,
    };
}

function suppressImageViewerBackdropClick() {
    imageViewerState.ignoreBackdropClick = true;
    window.setTimeout(function () { imageViewerState.ignoreBackdropClick = false; }, 0);
}

function clearImageViewerGestureState(suppressBackdrop = true) {
    imageViewerState.pointers.clear();
    imageViewerState.gesture = null;
    imageViewerState.suppressSwipe = false;
    if (suppressBackdrop) suppressImageViewerBackdropClick();
}

function startImageViewerGesture(event) {
    if (
        !isImageViewerOpen()
        || (event.target instanceof Element && event.target.closest("button"))
    ) return;
    imageViewerState.pointers.set(event.pointerId, event);
    if (typeof event.pointerId === "number") {
        try {
            imageLightboxStage.setPointerCapture?.(event.pointerId);
        } catch (error) {
            // Pointer capture is an enhancement; Safari can decline a stale pointer.
        }
    }
    const points = Array.from(imageViewerState.pointers.values());
    if (points.length === 1) {
        imageViewerState.ignoreBackdropClick = false;
        imageViewerState.suppressSwipe = false;
        imageViewerState.gesture = {
            kind: "drag",
            startX: event.clientX,
            startY: event.clientY,
            panX: imageViewerState.panX,
            panY: imageViewerState.panY,
            moved: false,
        };
    } else if (points.length === 2) {
        imageViewerState.gesture = {
            kind: "pinch",
            pinchDistance: Math.max(1, imageViewerDistance(points[0], points[1])),
            pinchZoom: imageViewerState.zoom,
            moved: false,
        };
        imageViewerState.suppressSwipe = true;
    }
}

function moveImageViewerGesture(event) {
    if (!imageViewerState.pointers.has(event.pointerId)) return;
    imageViewerState.pointers.set(event.pointerId, event);
    const points = Array.from(imageViewerState.pointers.values());
    const gesture = imageViewerState.gesture;
    if (!gesture) return;
    if (points.length >= 2 && gesture.pinchDistance) {
        gesture.moved = true;
        imageViewerState.suppressSwipe = true;
        event.preventDefault();
        const center = imageViewerCenter(points[0], points[1]);
        setImageViewerZoomAtPoint(
            gesture.pinchZoom * imageViewerDistance(points[0], points[1]) / gesture.pinchDistance,
            center.clientX,
            center.clientY,
        );
        return;
    }
    if (points.length === 1) {
        const deltaX = event.clientX - gesture.startX;
        const deltaY = event.clientY - gesture.startY;
        const moved = Math.hypot(deltaX, deltaY) > 4;
        gesture.moved = gesture.moved || moved;
        if (moved) event.preventDefault();
        if (imageViewerState.zoom <= LIGHTBOX_MIN_ZOOM) return;
        imageViewerState.suppressSwipe = true;
        imageViewerState.panX = gesture.panX + deltaX;
        imageViewerState.panY = gesture.panY + deltaY;
        updateImageViewerTransform();
    }
}

function endImageViewerGesture(event) {
    const gesture = imageViewerState.gesture;
    imageViewerState.pointers.delete(event.pointerId);
    if (typeof event.pointerId === "number") {
        try {
            if (imageLightboxStage?.hasPointerCapture?.(event.pointerId)) {
                imageLightboxStage.releasePointerCapture(event.pointerId);
            }
        } catch (error) {
            // The browser may have released capture before pointerup/cancel.
        }
    }
    if (imageViewerState.pointers.size === 1) {
        const remaining = Array.from(imageViewerState.pointers.values())[0];
        imageViewerState.gesture = {
            kind: "drag",
            startX: remaining.clientX,
            startY: remaining.clientY,
            panX: imageViewerState.panX,
            panY: imageViewerState.panY,
            moved: true,
        };
        imageViewerState.suppressSwipe = true;
        return;
    }
    if (!imageViewerState.pointers.size && gesture) {
        const horizontalDistance = event.clientX - gesture.startX;
        const verticalDistance = event.clientY - gesture.startY;
        const backdropTap = event.target === imageLightboxStage && !gesture.moved;
        if (
            gesture.kind === "drag"
            &&
            imageViewerState.zoom === LIGHTBOX_MIN_ZOOM
            && !imageViewerState.suppressSwipe
            && Math.abs(horizontalDistance) > 52
            && Math.abs(verticalDistance) < 50
        ) {
            moveImageViewer(horizontalDistance > 0 ? -1 : 1);
        }
        const suppressBackdrop = gesture.moved || imageViewerState.suppressSwipe;
        clearImageViewerGestureState(suppressBackdrop);
        if (backdropTap) closeImageLightbox();
    }
}

function cancelImageViewerGesture(event) {
    if (!imageViewerState.pointers.has(event.pointerId)) return;
    clearImageViewerGestureState(true);
}

function touchPointForImageViewer(touch, target) {
    return {
        pointerId: `touch-${touch.identifier}`,
        clientX: touch.clientX,
        clientY: touch.clientY,
        target,
        preventDefault: function () {},
    };
}

function handleImageViewerTouch(event, action) {
    if (window.PointerEvent) return;
    Array.from(event.changedTouches || []).forEach(function (touch) {
        action(touchPointForImageViewer(touch, event.target));
    });
    if (event.cancelable) event.preventDefault();
}

if (imageLightbox && imageLightboxStage) {
    imageLightbox.addEventListener("click", function (event) {
        if (
            (event.target === imageLightbox || event.target === imageLightboxStage)
            && !imageViewerState.ignoreBackdropClick
        ) closeImageLightbox();
    });
    imageLightboxStage.addEventListener("wheel", function (event) {
        if (!isImageViewerOpen()) return;
        event.preventDefault();
        setImageViewerZoom(imageViewerState.zoom + (event.deltaY < 0 ? LIGHTBOX_ZOOM_STEP : -LIGHTBOX_ZOOM_STEP));
    }, { passive: false });
    imageLightboxStage.addEventListener("pointerdown", startImageViewerGesture, { passive: false });
    imageLightboxStage.addEventListener("pointermove", moveImageViewerGesture, { passive: false });
    imageLightboxStage.addEventListener("pointerup", endImageViewerGesture, { passive: false });
    imageLightboxStage.addEventListener("pointercancel", cancelImageViewerGesture, { passive: false });
    imageLightboxStage.addEventListener("lostpointercapture", cancelImageViewerGesture);
    // iOS Safari has supported Pointer Events since 13.4. This fallback is
    // deliberately enabled only for older WebKit, so the two gesture systems
    // never compete on a modern phone.
    imageLightboxStage.addEventListener("touchstart", function (event) {
        handleImageViewerTouch(event, startImageViewerGesture);
    }, { passive: false });
    imageLightboxStage.addEventListener("touchmove", function (event) {
        handleImageViewerTouch(event, moveImageViewerGesture);
    }, { passive: false });
    imageLightboxStage.addEventListener("touchend", function (event) {
        handleImageViewerTouch(event, endImageViewerGesture);
    }, { passive: false });
    imageLightboxStage.addEventListener("touchcancel", function (event) {
        handleImageViewerTouch(event, cancelImageViewerGesture);
    }, { passive: false });
}

if (chat) chat.addEventListener("click", function (event) {
    const image = event.target instanceof Element ? event.target.closest("img") : null;
    if (!image || !imageSourceFromElement(image) || image.closest("#imagePreview")) return;
    openImageLightbox(imageSourceFromElement(image), image, viewerImagesFor(image));
});
if (lightboxCloseBtn) lightboxCloseBtn.addEventListener("click", closeImageLightbox);
if (lightboxZoomOutBtn) lightboxZoomOutBtn.addEventListener("click", function () { setImageViewerZoom(imageViewerState.zoom - LIGHTBOX_ZOOM_STEP); });
if (lightboxZoomInBtn) lightboxZoomInBtn.addEventListener("click", function () { setImageViewerZoom(imageViewerState.zoom + LIGHTBOX_ZOOM_STEP); });
if (lightboxPreviousBtn) lightboxPreviousBtn.addEventListener("click", function () { moveImageViewer(-1); });
if (lightboxNextBtn) lightboxNextBtn.addEventListener("click", function () { moveImageViewer(1); });
if (lightboxDownloadBtn) lightboxDownloadBtn.addEventListener("click", downloadLightboxImage);
if (lightboxShareBtn) lightboxShareBtn.addEventListener("click", shareLightboxImage);

document.addEventListener("keydown", function (event) {
    if (!isImageViewerOpen()) return;
    if (event.key === "Escape") {
        event.preventDefault();
        closeImageLightbox();
    } else if (event.key === "ArrowLeft") {
        event.preventDefault();
        moveImageViewer(-1);
    } else if (event.key === "ArrowRight") {
        event.preventDefault();
        moveImageViewer(1);
    } else if (event.key === "Tab") {
        const controls = [
            lightboxCloseBtn,
            lightboxZoomOutBtn,
            lightboxZoomInBtn,
            lightboxDownloadBtn,
            lightboxShareBtn,
            lightboxPreviousBtn,
            lightboxNextBtn,
        ].filter(function (control) {
            return control && !control.hidden && !control.disabled;
        });
        if (!controls.length) return;
        const currentIndex = controls.indexOf(document.activeElement);
        const nextIndex = event.shiftKey
            ? (currentIndex <= 0 ? controls.length - 1 : currentIndex - 1)
            : (currentIndex === controls.length - 1 ? 0 : currentIndex + 1);
        event.preventDefault();
        controls[nextIndex].focus();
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
const PHONE_SHELL_MAX_WIDTH = 768;
const RESPONSIVE_SIDEBAR_MAX_WIDTH = 1180;
const responsiveSidebarQuery = window.matchMedia(`(max-width: ${RESPONSIVE_SIDEBAR_MAX_WIDTH}px)`);
let mobileSidebarSwipeStart = null;

function isMobileSidebarLayout() {
    return responsiveSidebarQuery.matches;
}

function responsiveShellMode() {
    if (window.innerWidth <= PHONE_SHELL_MAX_WIDTH) return "phone";
    return isMobileSidebarLayout() ? "tablet" : "desktop";
}

function syncSidebarToggleState() {
    if (!sidebarToggle || !sidebar) return;
    const drawer = isMobileSidebarLayout();
    const expanded = drawer ? sidebar.classList.contains("mobile-open") : !sidebar.classList.contains("collapsed");
    const action = drawer ? (expanded ? "Close" : "Open") : (expanded ? "Collapse" : "Expand");
    const label = `${action} sidebar`;
    sidebarToggle.setAttribute("aria-expanded", String(expanded));
    sidebarToggle.setAttribute("aria-label", label);
    sidebarToggle.title = label;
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
    document.getElementById("hiddenTopbarMenuBtn")?.setAttribute("aria-expanded", String(open));

    if (mobileMenuBtn) {
        mobileMenuBtn.setAttribute("aria-expanded", String(open));
        mobileMenuBtn.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    }
    if (isMobileSidebarLayout()) syncSidebarToggleState();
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

function setSidebarSearchStatus(message = "") {
    if (sidebarSearchStatus) sidebarSearchStatus.textContent = message;
}

function renderSidebarSearchState(message = "", retryable = false) {
    if (!sidebarSearchResults) return;
    sidebarSearchResults.replaceChildren();
    if (!message) return;
    const state = document.createElement("p");
    state.className = "sidebar-search-state";
    state.textContent = message;
    sidebarSearchResults.appendChild(state);
    if (retryable) {
        const retry = document.createElement("button");
        retry.type = "button";
        retry.className = "sidebar-search-retry";
        retry.textContent = "Try again";
        retry.addEventListener("click", function () {
            searchSidebarConversations(sidebarSearchInput?.value || "");
        });
        sidebarSearchResults.appendChild(retry);
    }
}

function cancelSidebarSearchRequest() {
    if (sidebarSearchDebounceTimer) window.clearTimeout(sidebarSearchDebounceTimer);
    sidebarSearchDebounceTimer = null;
    sidebarSearchController?.abort();
    sidebarSearchController = null;
    sidebarSearchRequestId += 1;
    sidebarSearchResults?.removeAttribute("aria-busy");
}

function setSidebarSearchOpen(open, focus = false) {
    const visible = Boolean(open);
    if (!sidebarSearchPanel) return;
    sidebarSearchPanel.hidden = !visible;
    searchBtn?.setAttribute("aria-expanded", String(visible));
    if (!visible) {
        cancelSidebarSearchRequest();
        sidebarSearchInput.value = "";
        setSidebarSearchStatus("");
        renderSidebarSearchState();
    } else if (focus) {
        window.requestAnimationFrame(function () { sidebarSearchInput?.focus(); });
    }
}

async function openSidebarSearchResult(result) {
    const conversationId = Number(result?.conversation_id);
    if (!Number.isInteger(conversationId)) return;
    setSidebarSearchOpen(false);
    if (isMobileSidebarLayout()) closeMobileSidebar();

    const loaded = await loadConversation(conversationId);
    if (!loaded) return;
    await loadConversations();
}

function renderSidebarSearchResults(results) {
    if (!sidebarSearchResults) return;
    sidebarSearchResults.replaceChildren();
    results.forEach(function (result) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "sidebar-search-result";
        button.dataset.conversationId = String(result.conversation_id);
        const title = document.createElement("strong");
        title.textContent = result.title || "New Chat";
        button.appendChild(title);
        button.addEventListener("click", function () { openSidebarSearchResult(result); });
        sidebarSearchResults.appendChild(button);
    });
}

async function searchSidebarConversations(rawQuery) {
    const query = typeof rawQuery === "string" ? rawQuery.trim() : "";
    if (!query) {
        setSidebarSearchStatus("");
        renderSidebarSearchState();
        return;
    }
    if (query.length < 2) {
        setSidebarSearchStatus("Enter at least 2 characters.");
        renderSidebarSearchState();
        return;
    }
    sidebarSearchController?.abort();
    const controller = new AbortController();
    sidebarSearchController = controller;
    const requestId = ++sidebarSearchRequestId;
    sidebarSearchResults?.setAttribute("aria-busy", "true");
    setSidebarSearchStatus("Searching chats…");
    try {
        const response = await fetch(`/api/conversations/search?q=${encodeURIComponent(query)}`, {
            signal: controller.signal,
        });
        if (isUnauthorized(response) || requestId !== sidebarSearchRequestId) return;
        const data = await response.json().catch(function () { return {}; });
        if (requestId !== sidebarSearchRequestId || sidebarSearchPanel?.hidden) return;
        if (!response.ok || !Array.isArray(data.results)) throw new Error("sidebar_search_failed");
        if (data.results.length) {
            setSidebarSearchStatus(`${data.results.length} chat${data.results.length === 1 ? "" : "s"} found.`);
            renderSidebarSearchResults(data.results);
        } else {
            setSidebarSearchStatus("");
            renderSidebarSearchState("No chats found.");
        }
    } catch (error) {
        if (error?.name === "AbortError" || requestId !== sidebarSearchRequestId || sidebarSearchPanel?.hidden) return;
        console.error("SIDEBAR SEARCH ERROR:", error);
        setSidebarSearchStatus("");
        renderSidebarSearchState("Could not search chats.", true);
    } finally {
        if (requestId === sidebarSearchRequestId) {
            sidebarSearchResults?.removeAttribute("aria-busy");
        }
    }
}

if (searchBtn) {
    searchBtn.addEventListener("click", function () {
        closeMessageActionMenu();
        closeSkillsPanel();
        setSidebarSearchOpen(sidebarSearchPanel?.hidden, true);
    });
}

if (sidebarSearchInput) {
    sidebarSearchInput.addEventListener("input", function () {
        const query = sidebarSearchInput.value.trim();
        if (sidebarSearchDebounceTimer) window.clearTimeout(sidebarSearchDebounceTimer);
        if (!query || query.length < 2) {
            sidebarSearchController?.abort();
            sidebarSearchController = null;
            searchSidebarConversations(query);
            return;
        }
        sidebarSearchDebounceTimer = window.setTimeout(function () {
            sidebarSearchDebounceTimer = null;
            searchSidebarConversations(query);
        }, 240);
    });
    sidebarSearchInput.addEventListener("keydown", function (event) {
        if (event.key === "Escape") {
            event.preventDefault();
            setSidebarSearchOpen(false);
            searchBtn?.focus();
        }
    });
}

if (sidebarSearchClear) {
    sidebarSearchClear.addEventListener("click", function () {
        setSidebarSearchOpen(false);
        searchBtn?.focus();
    });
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
        if (
            responsiveShellMode() === "tablet"
            && normaliseDesktopSidebarMode(userPreferences.desktop_sidebar_mode) === "hidden"
        ) {
            void saveUserPreference("desktop_sidebar_mode", "normal");
            openMobileSidebar();
            return;
        }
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

function normaliseDesktopSidebarMode(value) {
    return ["normal", "hidden"].includes(value) ? value : "normal";
}

function normaliseDesktopSidebarWidth(value) {
    return Math.min(
        MAX_SIDEBAR_WIDTH,
        Math.max(MIN_VISIBLE_SIDEBAR_WIDTH, Number(value) || DEFAULT_SIDEBAR_WIDTH),
    );
}

function updateSidebarWidthPresentation(width) {
    if (!sidebar) return;
    if (responsiveShellMode() === "phone") {
        sidebar.classList.remove(
            "sidebar-width-full",
            "sidebar-width-compact",
            "sidebar-width-collapsed",
            "collapsed",
        );
        syncSidebarToggleState();
        return;
    }
    const renderedWidth = normaliseDesktopSidebarWidth(width);
    const presentation = renderedWidth >= SIDEBAR_FULL_MIN_WIDTH
        ? "full"
        : renderedWidth >= SIDEBAR_COMPACT_MIN_WIDTH ? "compact" : "collapsed";
    sidebar.classList.toggle("sidebar-width-full", presentation === "full");
    sidebar.classList.toggle("sidebar-width-compact", presentation === "compact");
    sidebar.classList.toggle("sidebar-width-collapsed", presentation === "collapsed");
    sidebar.classList.toggle("collapsed", presentation === "collapsed");
    syncSidebarToggleState();
}

function updateDesktopSidebar() {

    if (!sidebar) {
        return;
    }

    if (isMobileSidebarLayout()) {
        document.getElementById("searchToggle")?.style.removeProperty("display");
        document.getElementById("sidebarBrand")?.style.removeProperty("display");
        document.querySelector(".page-title")?.style.removeProperty("display");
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


function renderDesktopSidebarPreferences() {
    const root = document.documentElement;
    const shellMode = responsiveShellMode();
    const responsive = shellMode !== "desktop";
    const tablet = shellMode === "tablet";
    const mode = normaliseDesktopSidebarMode(userPreferences.desktop_sidebar_mode);
    const width = normaliseDesktopSidebarWidth(userPreferences.desktop_sidebar_width);
    const hidden = mode === "hidden" && shellMode !== "phone";
    const focused = document.activeElement;
    const focusWasInSidebar = sidebar?.contains(focused);
    const presentation = width >= SIDEBAR_FULL_MIN_WIDTH
        ? "full"
        : width >= SIDEBAR_COMPACT_MIN_WIDTH ? "compact" : "collapsed";

    root.dataset.desktopSidebarMode = mode;
    root.dataset.desktopSidebarWidth = String(width);
    root.dataset.shellMode = shellMode;
    root.dataset.responsiveSidebarPresentation = hidden ? "hidden" : presentation;
    root.style.setProperty("--veyro-desktop-sidebar-width", `${width}px`);

    if (sidebar) {
        if (tablet && hidden) setMobileSidebarOpen(false);
        sidebar.hidden = hidden;
        updateSidebarWidthPresentation(width);
        if (!hidden && !responsive && width >= SIDEBAR_COMPACT_MIN_WIDTH) {
            lastExpandedSidebarWidth = width;
        }
    }
    if (sidebarRestoreBtn) {
        const desktopRestoreVisible = hidden && !responsive;
        sidebarRestoreBtn.hidden = !desktopRestoreVisible;
        sidebarRestoreBtn.setAttribute("aria-hidden", String(!desktopRestoreVisible));
        sidebarRestoreBtn.setAttribute("aria-disabled", String(savingSettings.has("desktop_sidebar_mode")));
    }
    if (mobileMenuBtn && tablet) {
        const drawerOpen = Boolean(sidebar?.classList.contains("mobile-open"));
        mobileMenuBtn.setAttribute("aria-label", hidden
            ? "Restore and open menu"
            : drawerOpen ? "Close menu" : "Open menu");
        mobileMenuBtn.setAttribute("aria-expanded", String(!hidden && drawerOpen));
    }
    updateDesktopSidebar();
    updateHiddenTopbarRestoreState();

    if (hidden && focusWasInSidebar) sidebarRestoreBtn?.focus({ preventScroll: true });
    else if (!hidden && focused === sidebarRestoreBtn) sidebarToggle?.focus({ preventScroll: true });
}

function setupDesktopSidebarResize() {
    const resizeEdge = sidebar?.querySelector(".sidebar-resize-edge");
    if (!sidebar || !resizeEdge || !window.PointerEvent) return;
    let resize = null;

    function finishResize() {
        if (!resize) return;
        const finalWidth = Math.round(resize.width);
        const shouldHide = resize.hideIntent === true
            || resize.rawWidth <= MIN_VISIBLE_SIDEBAR_WIDTH - SIDEBAR_HIDE_OVERSHOOT_PX;
        const pointerId = resize.pointerId;
        resize = null;
        sidebar.classList.remove("is-resizing");
        document.documentElement.classList.remove("sidebar-resizing");
        sidebar.style.removeProperty("--veyro-desktop-sidebar-width");
        if (resizeEdge.hasPointerCapture?.(pointerId)) resizeEdge.releasePointerCapture(pointerId);

        if (shouldHide) {
            void saveUserPreference("desktop_sidebar_mode", "hidden");
            return;
        }
        if (finalWidth >= SIDEBAR_COMPACT_MIN_WIDTH) lastExpandedSidebarWidth = finalWidth;
        void saveUserPreference("desktop_sidebar_width", finalWidth);
    }

    resizeEdge.addEventListener("pointerdown", function (event) {
        const isPrimaryButton = event.button === 0;
        if (isMobileSidebarLayout() || !isPrimaryButton) return;
        const startWidth = normaliseDesktopSidebarWidth(sidebar.getBoundingClientRect().width);
        resize = {
            pointerId: event.pointerId,
            startX: event.clientX,
            startWidth,
            width: startWidth,
            rawWidth: startWidth,
            hideIntent: false,
        };
        sidebar.classList.add("is-resizing");
        document.documentElement.classList.add("sidebar-resizing");
        resizeEdge.setPointerCapture(event.pointerId);
        event.preventDefault();
    });

    resizeEdge.addEventListener("pointermove", function (event) {
        if (!resize || event.pointerId !== resize.pointerId) return;
        if ((event.buttons & 1) !== 1) {
            finishResize();
            return;
        }
        const deltaX = event.clientX - resize.startX;
        const rawWidth = resize.startWidth + deltaX;
        resize.rawWidth = rawWidth;
        resize.width = Math.min(
            MAX_SIDEBAR_WIDTH,
            Math.max(MIN_VISIBLE_SIDEBAR_WIDTH, rawWidth),
        );
        resize.hideIntent = MIN_VISIBLE_SIDEBAR_WIDTH - rawWidth >= SIDEBAR_HIDE_OVERSHOOT_PX;
        updateSidebarWidthPresentation(resize.width);
        sidebar.style.setProperty("--veyro-desktop-sidebar-width", `${resize.width}px`);
    });

    resizeEdge.addEventListener("pointerup", function (event) {
        if (!resize || event.pointerId !== resize.pointerId) return;
        finishResize();
    });
    resizeEdge.addEventListener("pointercancel", finishResize);
    resizeEdge.addEventListener("lostpointercapture", function () {
        if (resize) finishResize();
    });
    window.addEventListener("blur", function () {
        if (resize) finishResize();
    });
}

function prepareSidebarToggleArtwork() {
    const brand = sidebar?.querySelector(".sidebar-header .logo");
    if (!brand || !sidebarToggle) return;

    // A running Flask process may retain the older Jinja header while static
    // files are already current. Keep the existing button and its handler.
    let logoImage = sidebarToggle.querySelector(".sidebar-toggle-logo");
    if (!logoImage) {
        const oldActions = sidebarToggle.closest(".sidebar-actions");
        const oldMark = brand.querySelector(":scope > span.sidebar-brand-mark, :scope > i");
        if (oldMark) oldMark.replaceWith(sidebarToggle);
        else if (sidebarToggle.parentElement !== brand) brand.prepend(sidebarToggle);
        if (oldActions && !oldActions.childElementCount) oldActions.remove();

        logoImage = document.createElement("img");
        logoImage.className = "sidebar-toggle-logo";
        logoImage.alt = "";
        logoImage.width = 28;
        logoImage.height = 28;
        logoImage.setAttribute("aria-hidden", "true");
        const menuIcon = document.createElement("i");
        menuIcon.className = "sidebar-toggle-icon";
        menuIcon.setAttribute("aria-hidden", "true");
        sidebarToggle.replaceChildren(logoImage, menuIcon);
        logoImage.src = document.querySelector('link[rel="icon"]')?.href || "/static/favicon.svg";
    }
    if (!brand.querySelector(".sidebar-brand-image")) {
        const brandImage = logoImage.cloneNode();
        brandImage.className = "sidebar-brand-image";
        brand.prepend(brandImage);
    }
    sidebarToggle.classList.add("sidebar-brand-mark");
    sidebarToggle.dataset.iconMotion = "off";
    sidebarToggle.setAttribute("aria-controls", sidebar.id);

    function showLoadedLogo() {
        sidebarToggle.classList.toggle("is-logo-ready", logoImage.naturalWidth > 0);
    }
    logoImage.addEventListener("load", showLoadedLogo);
    logoImage.addEventListener("error", showLoadedLogo);
    showLoadedLogo();
}

if (sidebarToggle && sidebar) {
    prepareSidebarToggleArtwork();

    sidebarToggle.onclick = function (event) {

        event.preventDefault();
        event.stopPropagation();

        if (isMobileSidebarLayout()) {
            closeMobileSidebar();
            const opener = document.querySelector("#hiddenTopbarMenuBtn:not([hidden])") || mobileMenuBtn;
            opener?.focus({ preventScroll: true });
            return;

        }

        const collapsed = sidebar.classList.contains("collapsed");
        let targetWidth = MIN_VISIBLE_SIDEBAR_WIDTH;
        if (collapsed) {
            targetWidth = normaliseDesktopSidebarWidth(lastExpandedSidebarWidth);
            if (targetWidth === MIN_VISIBLE_SIDEBAR_WIDTH) targetWidth = DEFAULT_SIDEBAR_WIDTH;
        } else {
            const currentWidth = normaliseDesktopSidebarWidth(sidebar.getBoundingClientRect().width);
            if (currentWidth > MIN_VISIBLE_SIDEBAR_WIDTH) lastExpandedSidebarWidth = currentWidth;
        }
        void saveUserPreference("desktop_sidebar_width", Math.round(targetWidth));
    };
}

if (visionBtn) {
    visionBtn.addEventListener("click", function (event) {
        event.preventDefault();
        showSkillsPanelNotice(visionBtn, "Veyro Vision is coming soon.");
    });
}


// First load
renderDesktopSidebarPreferences();
setupDesktopSidebarResize();
setMobileSidebarOpen(Boolean(sidebar && sidebar.classList.contains("mobile-open")));
sidebarRestoreBtn?.addEventListener("click", function () {
    void saveUserPreference("desktop_sidebar_mode", "normal");
});
addMediaQueryChangeListener(responsiveSidebarQuery, function (event) {
    if (!event.matches) closeMobileSidebar();
    renderDesktopSidebarPreferences();
});


// Window resize
window.addEventListener("resize", function () {
    const nextShellMode = responsiveShellMode();
    if (nextShellMode !== document.documentElement.dataset.shellMode) {
        if (nextShellMode === "desktop") closeMobileSidebar();
        renderDesktopSidebarPreferences();
    } else if (nextShellMode === "desktop") {
        closeMobileSidebar();
    }
    updateCompactComposerExpansion();
});

window.addEventListener("orientationchange", function () {
    closeMobileSidebar();
    renderDesktopSidebarPreferences();
    updateCompactComposerExpansion();
}, { passive: true });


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

        window.VeyroPremiumWelcome?.dispose?.();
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
        sendBtn.addEventListener("pointermove", handleMobileCompactPrimaryPointerMove, {
            passive: false,
        });
        sendBtn.addEventListener("pointerup", handleMobileCompactPrimaryPointerUp, {
            passive: false,
        });
        sendBtn.addEventListener("pointercancel", cancelMobileCompactPrimaryGesture);
        sendBtn.addEventListener("lostpointercapture", cancelMobileCompactPrimaryGesture);
    } else {
        sendBtn.addEventListener("touchstart", handleSendButtonPointerDown, {
            passive: false,
        });
    }

    sendBtn.addEventListener("keydown", handleMobileCompactPrimaryKeydown);

}

document.querySelectorAll("[data-mobile-compact-quick-action]").forEach(function (control) {
    control.addEventListener("click", function () {
        const action = control.dataset.mobileCompactQuickAction;
        closeMobileCompactActionRail();
        invokeMobileCompactQuickAction(action);
    });
});

mobileCompactActionRail?.addEventListener("keydown", function (event) {
    if (event.key !== "Escape") return;
    event.preventDefault();
    closeMobileCompactActionRail({ restoreFocus: true });
});

["contextmenu", "dragstart"].forEach(function (eventName) {
    mobileCompactActionCluster?.addEventListener(eventName, function (event) {
        if (isMobileCompactPrimaryActionLayout()) event.preventDefault();
    });
});

const monochromeTypewriterCleanups = new WeakMap();

function setupMonochromeTypewriter(textarea) {
    monochromeTypewriterCleanups.get(textarea)?.();
    const listeners = new AbortController();
    const listen = (target, name, handler, options = {}) =>
        target?.addEventListener(name, handler, { ...options, signal: listeners.signal });
    let disposed = false;
    let composing = false;
    let compositionStartValue = "";
    let compositionInput = null;
    let committedValue = null;
    const root = document.documentElement;
    const quietAppearance = window.matchMedia(
        "(prefers-reduced-motion: reduce), (prefers-reduced-transparency: reduce), (forced-colors: active)"
    );
    let typewriterEnabled = true;
    try { typewriterEnabled = localStorage.getItem("veyro-typewriter-enabled") !== "false"; } catch (_error) {}
    root.dataset.typewriterEnabled = String(typewriterEnabled);
    let monochrome = typewriterEnabled && root.dataset.theme === "monochrome";
    const typebar = textarea.nextElementSibling?.matches(".composer-typebar")
        ? textarea.nextElementSibling : null;
    const arm = typebar?.querySelector(".composer-typebar-arm") || null;
    const carriage = typebar?.querySelector(".composer-typewriter-carriage");
    const indicator = typebar?.querySelector(".composer-typewriter-indicators");
    const soundToggle = document.getElementById("typewriterSoundSetting");
    const spotlightToggle = document.getElementById("typewriterSpotlightSetting");
    const typewriterToggle = document.getElementById("typewriterEnabledSetting");
    let soundEnabled = false;
    let spotlightEnabled = true;
    try { soundEnabled = localStorage.getItem("veyro-typewriter-sound") === "true"; } catch (_error) {}
    try { spotlightEnabled = localStorage.getItem("veyro-typewriter-spotlight") !== "false"; } catch (_error) {}
    if (soundToggle) soundToggle.checked = soundEnabled;
    if (spotlightToggle) spotlightToggle.checked = spotlightEnabled;
    if (typewriterToggle) typewriterToggle.checked = typewriterEnabled;
    let audioContext = null;
    let audioSource = null;
    let audioGain = null;
    let audioGeneration = 0;
    const clickBuffers = new Map();
    let lastTypingHaptic = -Infinity;
    let settling = null;
    let reflection = null;
    let pendingStrike = null;
    function stopClick() {
        audioGeneration += 1;
        try { audioSource?.stop(); } catch (_error) {}
        try { audioSource?.disconnect(); audioGain?.disconnect(); } catch (_error) {}
        audioSource = audioGain = null;
    }
    listen(soundToggle, "change", function (event) {
        soundEnabled = soundToggle.checked;
        try { localStorage.setItem("veyro-typewriter-sound", String(soundEnabled)); } catch (_error) {}
        if (!soundEnabled) stopClick();
        else if (event.isTrusted && monochrome) prepareAudio();
    });
    listen(spotlightToggle, "change", function () {
        spotlightEnabled = spotlightToggle.checked;
        try { localStorage.setItem("veyro-typewriter-spotlight", String(spotlightEnabled)); } catch (_error) {}
        if (!spotlightEnabled) cancelSpotlight();
    });
    listen(typewriterToggle, "change", function () {
        typewriterEnabled = typewriterToggle.checked;
        root.dataset.typewriterEnabled = String(typewriterEnabled);
        try { localStorage.setItem("veyro-typewriter-enabled", String(typewriterEnabled)); } catch (_error) {}
        syncTypewriterAppearance();
    });
    function prepareAudio() {
        if (!soundEnabled || quietAppearance.matches) return;
        try {
            const Context = window.AudioContext || window.webkitAudioContext;
            if (!Context) return;
            audioContext ||= new Context();
            // Resume in the trusted typing gesture, before the rendering frame.
            if (audioContext.state !== "running") audioContext.resume().catch(function () {});
        } catch (_error) { /* Optional audio must never affect editing. */ }
    }
    function clickBuffer(strong) {
        if (clickBuffers.has(strong)) return clickBuffers.get(strong);
        const duration = strong ? .028 : .018;
        const buffer = audioContext.createBuffer(1, Math.ceil(audioContext.sampleRate * duration), audioContext.sampleRate);
        const samples = buffer.getChannelData(0);
        for (let i = 0; i < samples.length; i += 1) {
            const t = i / audioContext.sampleRate;
            const noise = Math.random() * 2 - 1;
            const attack = Math.min(1, t / .0002);
            const latch = Math.max(0, t - .005);
            const impact = noise * .45 + Math.sin(t * 2 * Math.PI * 1850) * .2
                + Math.sin(t * 2 * Math.PI * 3100) * .1;
            const body = Math.sin(t * 2 * Math.PI * 420) * .22 * Math.exp(-t * 160);
            const release = t >= .005 ? noise * .15 * Math.exp(-latch * 700) : 0;
            samples[i] = (attack * impact * Math.exp(-t * 240) + body + release)
                * Math.min(1, (duration - t) / .003);
        }
        clickBuffers.set(strong, buffer);
        return buffer;
    }
    function playClick(strong) {
        stopClick();
        if (!soundEnabled || quietAppearance.matches) return;
        const generation = audioGeneration;
        try {
            if (!audioContext) return;
            const started = performance.now();
            const emit = function () {
                if (generation !== audioGeneration || !soundEnabled || quietAppearance.matches
                    || !monochrome || document.activeElement !== textarea || performance.now() - started > 80) return;
                audioSource = audioContext.createBufferSource();
                audioGain = audioContext.createGain();
                audioGain.gain.value = strong ? .09 : .05;
                audioSource.buffer = clickBuffer(strong);
                audioSource.connect(audioGain).connect(audioContext.destination);
                const source = audioSource;
                const gain = audioGain;
                source.onended = function () {
                    source.disconnect();
                    gain.disconnect();
                    if (audioSource === source) audioSource = audioGain = null;
                };
                audioSource.start();
            };
            if (audioContext.state !== "running") audioContext.resume().then(emit).catch(function () {});
            else emit();
        } catch (_error) { /* Audio is optional; never affect native editing. */ }
    }
    function playTypingHaptic(strong) {
        const now = performance.now();
        // Coalesce very fast input; navigator.vibrate replaces, never queues.
        if (now - lastTypingHaptic >= 45 && veyroVibrate(strong ? 11 : 6)) lastTypingHaptic = now;
    }
    const composer = textarea.closest(".input-box");
    const completionBoundary = /[\s\p{P}\p{S}]/u;
    const mirror = document.createElement("div");
    const beforeMarker = document.createTextNode("");
    const marker = document.createElement("span");
    const afterMarker = document.createTextNode("");
    marker.textContent = "\u200b";
    mirror.append(beforeMarker, marker, afterMarker);
    let pulse = null;
    let motion = null;
    let positionFrame = 0;

    mirror.setAttribute("aria-hidden", "true");
    mirror.style.cssText = "position:fixed;left:-100000px;top:0;visibility:hidden;pointer-events:none;overflow:hidden;contain:layout style;";

    function hideTypebar() {
        pendingStrike = null;
        cancelSpotlight();
        if (!typebar) return;
        typebar.hidden = true;
        typebar.dataset.caretVisible = "false";
    }

    function caretIndex() {
        if (!(textarea instanceof HTMLTextAreaElement || textarea instanceof HTMLInputElement)) return null;
        if (!Number.isInteger(textarea.selectionStart)) return null;
        return textarea.selectionDirection === "backward" ? textarea.selectionStart : textarea.selectionEnd;
    }

    function measureTextareaCaret() {
        const index = caretIndex();
        if (index === null) return null;
        const css = getComputedStyle(textarea);
        const fieldRect = textarea.getBoundingClientRect();
        const boxRect = composer.getBoundingClientRect();
        const scaleX = boxRect.width / composer.offsetWidth;
        const scaleY = boxRect.height / composer.offsetHeight;
        const copiedProperties = [
            "boxSizing", "width", "borderTopWidth", "borderRightWidth", "borderBottomWidth", "borderLeftWidth",
            "paddingTop", "paddingRight", "paddingBottom", "paddingLeft", "fontStyle", "fontVariant",
            "fontWeight", "fontStretch", "fontSize", "fontSizeAdjust", "lineHeight", "fontFamily",
            "letterSpacing", "wordSpacing", "textAlign", "textIndent", "textTransform", "tabSize",
            "direction", "wordBreak", "overflowWrap"
        ];
        copiedProperties.forEach(function (property) { mirror.style[property] = css[property]; });
        // Match the text viewport when a long draft has a native scrollbar.
        const scrollbar = textarea.offsetWidth - textarea.clientWidth
            - parseFloat(css.borderLeftWidth) - parseFloat(css.borderRightWidth);
        mirror.style.width = `${parseFloat(css.width) - Math.max(0, scrollbar)}px`;
        mirror.style.height = "auto";
        mirror.style.minHeight = css.height;
        mirror.style.whiteSpace = textarea instanceof HTMLInputElement ? "pre" : "pre-wrap";

        beforeMarker.data = textarea.value.slice(0, index);
        afterMarker.data = textarea.value.slice(index) || "\u200b";
        if (!mirror.isConnected) document.body.appendChild(mirror);
        const mirrorRect = mirror.getBoundingClientRect();
        const markerRect = marker.getBoundingClientRect();
        const lineHeight = Number.parseFloat(css.lineHeight) || Number.parseFloat(css.fontSize) * 1.2 || 16;
        const measurement = {
            left: (fieldRect.left - boxRect.left) / scaleX + markerRect.left - mirrorRect.left - textarea.scrollLeft,
            top: (fieldRect.top - boxRect.top) / scaleY + markerRect.top - mirrorRect.top - textarea.scrollTop,
            lineHeight,
            fontSize: parseFloat(css.fontSize),
        };
        // The mirror is a measurement surface, never a second draft store.
        beforeMarker.data = afterMarker.data = "";
        return measurement;
    }

    function measureContentEditableCaret() {
        if (!textarea.isContentEditable) return null;
        const selection = document.getSelection();
        if (!selection?.rangeCount || !selection.isCollapsed || !textarea.contains(selection.anchorNode)) return null;
        const range = selection.getRangeAt(0).cloneRange();
        range.collapse(selection.direction !== "backward");
        const rect = range.getClientRects()[0] || range.getBoundingClientRect();
        if (!rect || (!rect.width && !rect.height)) return null;
        const boxRect = composer.getBoundingClientRect();
        const css = getComputedStyle(textarea);
        return {
            left: rect.left - boxRect.left,
            top: rect.top - boxRect.top,
            lineHeight: rect.height || Number.parseFloat(css.lineHeight) || 16,
        };
    }

    function positionTypebar() {
        positionFrame = 0;
        if (disposed || document.hidden || !typebar || !arm || !composer || !monochrome || quietAppearance.matches
            || document.activeElement !== textarea || textarea.classList.contains("is-speech-feedback-visible")) {
            hideTypebar();
            return;
        }
        const caret = measureTextareaCaret() || measureContentEditableCaret();
        if (!caret || !Number.isFinite(caret.left) || !Number.isFinite(caret.top)) {
            hideTypebar();
            return;
        }

        const boxRect = composer.getBoundingClientRect();
        const fieldRect = textarea.getBoundingClientRect();
        const scaleX = boxRect.width / composer.offsetWidth;
        const scaleY = boxRect.height / composer.offsetHeight;
        const compact = root.dataset.composerMode === "compact";
        const inlineCompact = compact && !composer.classList.contains("is-compact-expanded");
        const width = fieldRect.width / scaleX - 12;
        const localX = (fieldRect.left - boxRect.left) / scaleX + 6;
        // Single-row Compact uses lower field padding; expanded drafts use
        // the existing gap above the toolbar so the head clears the last line.
        let localY = (fieldRect.bottom - boxRect.top) / scaleY + (inlineCompact ? -19 : -3);
        if (!inlineCompact) {
            // Leave room for the carriage's one-pixel settling stroke above
            // the existing toolbar, including the tighter phone layout.
            for (const button of composer.querySelectorAll('button')) {
                const rect = button.getBoundingClientRect();
                if (rect.width && rect.height && rect.top >= fieldRect.bottom
                    && rect.right > fieldRect.left && rect.left < fieldRect.right) {
                    localY = Math.min(localY, (rect.top - boxRect.top) / scaleY - 21);
                }
            }
        }
        if (width < 34 || localY < 0 || localY + 18 > boxRect.height / scaleY
            || caret.top + caret.lineHeight < (fieldRect.top - boxRect.top) / scaleY
            || caret.top > (fieldRect.bottom - boxRect.top) / scaleY) {
            hideTypebar();
            return;
        }
        // Absolute children of a grid can retain a static grid-area origin.
        // Convert the clamped composer-local target back from that real layout
        // origin so the transform remains correct in Normal and Compact modes.
        const parent = typebar.offsetParent || composer;
        const offsetParentRect = parent.getBoundingClientRect();
        const baseLeft = offsetParentRect.left + (parent.clientLeft + typebar.offsetLeft) * scaleX;
        const baseTop = offsetParentRect.top + (parent.clientTop + typebar.offsetTop) * scaleY;
        const x = (boxRect.left - baseLeft) / scaleX + localX;
        const y = (boxRect.top - baseTop) / scaleY + localY;
        const carriageWidth = compact ? 26 : 28;
        const lampY = caret.top + caret.lineHeight / 2;

        typebar.style.setProperty("--typebar-x", `${Math.round(x * 10) / 10}px`);
        typebar.style.setProperty("--typebar-y", `${Math.round(y * 10) / 10}px`);
        typebar.style.setProperty("--typewriter-width", `${width}px`);
        // The rail is inset six pixels; the carriage may use that clearance,
        // but its full width stays inside the native writing field.
        typebar.style.setProperty("--typewriter-carriage-x", `${Math.max(-6, Math.min(width - carriageWidth + 6, caret.left - localX - carriageWidth / 2))}px`);
        textarea.style.setProperty("--typewriter-light-x", `${caret.left - (fieldRect.left - boxRect.left) / scaleX}px`);
        textarea.style.setProperty("--typewriter-light-y", `${lampY - (fieldRect.top - boxRect.top) / scaleY}px`);
        typebar.dataset.caretVisible = "true";
        typebar.hidden = false;
        if (pendingStrike !== null) {
            const strike = pendingStrike;
            pendingStrike = null;
            // A send, script update or caret move may have happened before this
            // frame. Never animate feedback at a stale typing position.
            if (composing || textarea.value !== strike.value || caretIndex() !== strike.index) return;
            const completedWord = strike.completedWord;
            // The top of the hammer head meets the lower edge of the active
            // line at the caret, including a partially visible scrolled line.
            const impactY = Math.max(fieldRect.top, Math.min(fieldRect.bottom,
                boxRect.top + (lampY + (caret.fontSize || 14) * .32) * scaleY));
            playMechanicalFeedback(completedWord, impactY, scaleY);
            playSpotlightPressure(completedWord);
            playClick(completedWord);
            playTypingHaptic(completedWord);
        }
    }

    function scheduleTypebarPosition() {
        if (disposed || positionFrame) return;
        positionFrame = window.requestAnimationFrame(positionTypebar);
    }

    function cancelSpotlight() {
        pulse?.cancel();
        pulse = null;
    }

    function playSpotlightPressure(completedWord) {
        if (!spotlightEnabled || typeof textarea.animate !== "function") return;
        cancelSpotlight();
        const pressure = completedWord ? ".30" : ".25";
        pulse = textarea.animate(
            [
                { "--veyro-typewriter-pressure": pressure },
                { "--veyro-typewriter-pressure": pressure, offset: 0.15, easing: "ease-out" },
                { "--veyro-typewriter-pressure": "0" }
            ],
            { id: "veyro-typewriter-feedback", duration: 650 }
        );
    }

    function playMechanicalFeedback(completedWord, impactY, scaleY) {
        if (!arm || typeof arm.animate !== "function" || quietAppearance.matches) return;
        motion?.cancel();
        settling?.cancel();
        // Measure the actual mounted shaft after placement. Animate only its
        // length so the head keeps its metallic profile throughout the stroke.
        const rest = arm.getBoundingClientRect();
        const base = getComputedStyle(arm).height;
        const settlingAtImpact = completedWord ? .38 / .45 : 0;
        const reach = Math.max(5, (rest.bottom - impactY) / scaleY + settlingAtImpact);
        typebar.dataset.striking = "true";
        motion = arm.animate([
            { height: base, easing: "ease-out" },
            { height: `${reach}px`, offset: .38, easing: "ease-in-out" },
            { height: base }
        ], {
            id: completedWord ? "veyro-typebar-strike" : "veyro-typebar-tap",
            duration: completedWord ? 150 : 95,
        });
        const strike = motion;
        strike.onfinish = strike.oncancel = function () {
            if (motion === strike) delete typebar.dataset.striking;
        };
        reflection?.cancel();
        reflection = indicator?.animate([{opacity: 1}, {opacity: .65}],
            {duration: completedWord ? 150 : 95});
        if (completedWord) settling = carriage?.animate([{translate: "0 0"}, {translate: "0 1px", offset: .45}, {translate: "0 0"}], {duration: 150});
    }

    function completedWordAtCaret() {
        const index = caretIndex();
        if (index === null) return false;
        const characters = Array.from(textarea.value.slice(Math.max(0, index - 4), index));
        if (characters.length < 2 || !completionBoundary.test(characters.at(-1))) return false;
        return !completionBoundary.test(characters.at(-2));
    }

    function cancelTypewriterAnimations() {
        cancelSpotlight();
        motion?.cancel();
        motion = null;
        settling?.cancel();
        reflection?.cancel();
        pendingStrike = null;
        if (typebar) delete typebar.dataset.striking;
        stopClick();
    }

    function syncTypewriterAppearance() {
        const active = typewriterEnabled && root.dataset.theme === "monochrome";
        if (active === monochrome) return;
        monochrome = active;
        cancelTypewriterAnimations();
        scheduleTypebarPosition();
        // Font changes can rewrap a draft. Use the same sizing path as typing.
        if (!textarea.matches(":placeholder-shown")) {
            updateCompactComposerExpansion();
            markMobileComposerLayoutDirty("COMPOSER_APPEARANCE");
        }
    }
    listen(window, "veyro:appearance-changed", syncTypewriterAppearance);

    listen(textarea, "focus", scheduleTypebarPosition);
    listen(textarea, "blur", function () {
        composing = false;
        compositionInput = null;
        committedValue = null;
        cancelTypewriterAnimations();
        hideTypebar();
    });
    ["keyup", "click", "select", "scroll", "compositionupdate"].forEach(function (eventName) {
        listen(textarea, eventName, scheduleTypebarPosition, { passive: true });
    });
    listen(document, "selectionchange", function () {
        if (document.activeElement === textarea) scheduleTypebarPosition();
    });
    listen(window, "resize", scheduleTypebarPosition, { passive: true });
    let observer = null;
    if (typeof ResizeObserver === "function") {
        observer = new ResizeObserver(scheduleTypebarPosition);
        observer.observe(textarea);
        if (composer !== textarea) observer.observe(composer);
    }
    const appearanceChanged = function () {
        cancelTypewriterAnimations();
        scheduleTypebarPosition();
    };
    addMediaQueryChangeListener(quietAppearance, appearanceChanged);

    function queueTypingFeedback(event) {
        if (!monochrome || quietAppearance.matches || document.hidden
            || document.activeElement !== textarea || !event.isTrusted
            || !event.data || /[\r\n]/u.test(event.data)) return;
        pendingStrike = { completedWord: completedWordAtCaret(), value: textarea.value, index: caretIndex() };
        prepareAudio();
        scheduleTypebarPosition();
    }
    listen(textarea, "compositionstart", function () {
        composing = true;
        compositionStartValue = textarea.value;
        compositionInput = null;
        committedValue = null;
        cancelTypewriterAnimations();
        scheduleTypebarPosition();
    });
    listen(textarea, "compositionend", function (event) {
        composing = false;
        // Some engines finish with a composing input; others follow this with
        // a final input event. Coalesce both orders into one committed strike.
        if (textarea.value !== compositionStartValue && event.data) {
            // A native composing input remains the source of truth when an
            // input method ends composition through an untrusted end event.
            const committedInput = compositionInput?.value === textarea.value
                && compositionInput.event.data === event.data ? compositionInput.event : event;
            queueTypingFeedback(committedInput);
        }
        compositionInput = null;
        committedValue = textarea.value;
        scheduleTypebarPosition();
    });
    listen(textarea, "input", function (event) {
        scheduleTypebarPosition();
        if (composing || event.isComposing) {
            if (event.isTrusted) compositionInput = { event, value: textarea.value };
            return;
        }
        const typingInputTypes = ["insertText", "insertCompositionText", "insertFromComposition"];
        if (committedValue !== null && textarea.value === committedValue && event.isTrusted
            && typingInputTypes.includes(event.inputType)) {
            committedValue = null;
            return;
        }
        committedValue = null;
        pendingStrike = null;
        if (typingInputTypes.includes(event.inputType)) queueTypingFeedback(event);
    }, { passive: true });

    function suspendTypewriter() {
        cancelTypewriterAnimations();
        if (positionFrame) window.cancelAnimationFrame(positionFrame);
        positionFrame = 0;
        hideTypebar();
    }
    function destroyTypewriter() {
        disposed = true;
        suspendTypewriter();
        listeners.abort();
        observer?.disconnect();
        if (quietAppearance.removeEventListener) quietAppearance.removeEventListener("change", appearanceChanged);
        else quietAppearance.removeListener?.(appearanceChanged);
        mirror.remove();
        try { audioContext?.close()?.catch(function () {}); } catch (_error) {}
        audioContext = null;
        clickBuffers.clear();
        monochromeTypewriterCleanups.delete(textarea);
    }
    listen(document, "visibilitychange", function () {
        if (document.hidden) suspendTypewriter();
        else scheduleTypebarPosition();
    });
    listen(window, "pagehide", event => event.persisted ? suspendTypewriter() : destroyTypewriter());
    listen(window, "pageshow", scheduleTypebarPosition);
    monochromeTypewriterCleanups.set(textarea, destroyTypewriter);
    scheduleTypebarPosition();
}

if (input) {
    setupMonochromeTypewriter(input);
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
        updateCompactComposerExpansion();
        updateGeneratePromptAvailability();
        schedulePrimaryComposerActionUpdate();
        markMobileComposerLayoutDirty("COMPOSER_INPUT");

    });

    updateCompactComposerExpansion();

}

if (generatePromptBtn) {
    generatePromptBtn.addEventListener("click", generatePromptFromComposer);
}


// ======================================================
// ATTACH BUTTON
// ======================================================

function isAttachMenuOpen() {
    return Boolean(attachMenu?.classList.contains("show"));
}

function syncAttachMenuLayout({ media = false } = {}) {
    if (!attachMenu) return;
    const compact = document.documentElement.dataset.composerMode === "compact";
    const inMedia = compact && media;
    const focused = document.activeElement;
    const restore = isAttachMenuOpen() && attachMenu.contains(focused);
    attachMenu.querySelectorAll("[data-attach-top]").forEach(section => { section.hidden = inMedia; });
    attachMenu.querySelectorAll("[data-attach-compact]").forEach(section => { section.hidden = !compact || inMedia; });
    attachMenu.querySelectorAll("[data-attach-media]").forEach(section => { section.hidden = !inMedia; });
    if (restore && focused.closest("[hidden]")) visibleAttachMenuItems()[0]?.focus({ preventScroll: true });
}

function visibleAttachMenuItems() {
    return Array.from(attachMenu.querySelectorAll('[role="menuitem"]'))
        .filter(item => !item.disabled && !item.closest("[hidden]"));
}

function fitOpenAttachMenu() {
    if (!isAttachMenuOpen()) return;
    const viewportTop = window.visualViewport?.offsetTop || 0;
    const room = Math.max(44, Math.floor(attachMenu.getBoundingClientRect().bottom - viewportTop - 8));
    attachMenu.style.setProperty("--attach-menu-room", `${room}px`);
}

function syncAttachMenuState() {
    const open = isAttachMenuOpen();
    attachBtn?.classList.toggle("is-menu-open", open);
    attachBtn?.setAttribute("aria-expanded", String(open));
    attachBtn?.setAttribute("aria-label", open ? "Close tools" : "Open tools");
    if (attachBtn) attachBtn.title = open ? "Close tools" : "Tools";
    attachMenu?.setAttribute("aria-hidden", String(!open));
}

function setAttachMenuOpen(open, { focusFirst = false, restoreFocus = false } = {}) {
    if (!attachBtn || !attachMenu) return;
    attachMenu.classList.toggle("show", Boolean(open));
    syncAttachMenuLayout();
    syncAttachMenuState();
    fitOpenAttachMenu();
    if (open && document.documentElement.dataset.composerMode === "compact") void refreshAttachMediaAvailability();
    if (open && focusFirst) {
        visibleAttachMenuItems()[0]?.focus({ preventScroll: true });
    } else if (!open && restoreFocus) {
        attachBtn.focus({ preventScroll: true });
    }
}

function closeAttachMenu(options) {
    setAttachMenuOpen(false, options);
}

if (attachBtn && attachMenu) {
    attachBtn.onclick = function (e) {
        e.stopPropagation();
        closeMessageActionMenu();
        if (!isAttachMenuOpen()) closeSkillsPanel();
        setAttachMenuOpen(!isAttachMenuOpen(), { focusFirst: e.detail === 0 });
    };

    attachMenu.addEventListener("keydown", function (event) {
        const items = visibleAttachMenuItems();
        const index = items.indexOf(document.activeElement);
        let nextIndex = null;
        if (event.key === "ArrowDown") nextIndex = (index + 1 + items.length) % items.length;
        if (event.key === "ArrowUp") nextIndex = index === -1 ? items.length - 1 : (index - 1 + items.length) % items.length;
        if (event.key === "Home") nextIndex = 0;
        if (event.key === "End") nextIndex = items.length - 1;
        if (nextIndex === null || !items.length) return;
        event.preventDefault();
        items[nextIndex].focus({ preventScroll: true });
    });
    document.getElementById("attachGenerateMedia")?.addEventListener("click", function () {
        syncAttachMenuLayout({ media: true });
        document.getElementById("generateImage")?.focus({ preventScroll: true });
    });
    document.getElementById("attachMediaBack")?.addEventListener("click", function () {
        syncAttachMenuLayout();
        document.getElementById("attachGenerateMedia")?.focus({ preventScroll: true });
    });
}

syncAttachMenuState();
window.addEventListener("resize", fitOpenAttachMenu);
window.visualViewport?.addEventListener("resize", fitOpenAttachMenu);
window.visualViewport?.addEventListener("scroll", fitOpenAttachMenu);

document.addEventListener("keydown", function (event) {
    if (event.key !== "Escape" || !isAttachMenuOpen()) return;
    event.preventDefault();
    closeAttachMenu({ restoreFocus: true });
});
// ======================================================
// ATTACH IMAGE
// ======================================================

if (attachImage && imageInput) {

    attachImage.onclick = function () {

        closeMessageActionMenu();
        imageInput.click();
        closeAttachMenu();
    };

}
// ======================================================
// ATTACH DOCUMENT
// ======================================================

if (attachDocument && documentInput) {

    attachDocument.onclick = function () {

        closeMessageActionMenu();
        documentInput.click();
        closeAttachMenu();

    };

}
// ======================================================
// CAMERA
// ======================================================

if (attachCamera && cameraInput) {

    attachCamera.onclick = function () {

        closeMessageActionMenu();
        cameraInput.click();
        closeAttachMenu();

    };

}

if (attachPlugins) {
    attachPlugins.onclick = function () {
        closeAttachMenu({ restoreFocus: true });
        openSkillsPanel(attachBtn);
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

function showAttachmentError(message, options = {}) {
    showVeyroNotice({
        surface: attachmentError,
        message: message || "",
        type: message ? "error" : "",
        reloadRequired: Boolean(options.reloadRequired),
        dismissLabel: "Dismiss attachment notice",
    });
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

function setPromptGenerationHint(message = "", state = "", options = {}) {
    showVeyroNotice({
        surface: promptGenerationHint,
        message,
        type: state,
        action: options.action || null,
        onDismiss: options.onDismiss || null,
        dismissLabel: "Dismiss prompt notice",
    });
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

updateGeneratePromptAvailability();

function clearGeneratedPromptUndo({ hideHint = false } = {}) {
    generatedPromptUndo = null;
    if (hideHint && promptGenerationHint?.dataset.state === "success") {
        setPromptGenerationHint("");
    }
}

function currentPromptGenerationMode() {
    if (typeof isMediaComposerMode === "function" && isMediaComposerMode()) return composerMode;
    const mode = currentEffectiveTextMode();
    if (mode === "deep_research") return mode;
    return ["smart", "think", "deep_think"].includes(mode) ? "think" : "chat";
}

function showPromptGenerationUndo(original, generated) {
    generatedPromptUndo = { original, generated };
    if (!promptGenerationHint) return;
    setPromptGenerationHint("Prompt generated.", "success", {
        action: {
            label: "Undo",
            ariaLabel: "Restore your original prompt draft",
            onActivate: function () {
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
            },
        },
        onDismiss: function () { generatedPromptUndo = null; },
    });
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
    if (composerAttachmentLane) composerAttachmentLane.hidden = !composerAttachments.length;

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
        markMobileComposerLayoutDirty("ATTACHMENT_LAYOUT");
    }
    schedulePrimaryComposerActionUpdate();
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
            // Clipboard API is unavailable in a few older/insecure contexts.
            // Keep its focus/selection work completely outside the viewport and
            // never restore focus to the composer (which could reopen a mobile
            // keyboard after a message-action tap).
            const activeElement = document.activeElement;
            const scrollX = window.scrollX;
            const scrollY = window.scrollY;
            const selection = window.getSelection ? window.getSelection() : null;
            const ranges = selection
                ? Array.from({ length: selection.rangeCount }, function (_, index) {
                    return selection.getRangeAt(index).cloneRange();
                })
                : [];
            const temp = document.createElement("textarea");
            temp.value = exactText;
            temp.setAttribute("readonly", "");
            temp.setAttribute("aria-hidden", "true");
            temp.tabIndex = -1;
            temp.style.position = "fixed";
            temp.style.left = "-9999px";
            temp.style.top = "0";
            temp.style.opacity = "0";
            temp.style.pointerEvents = "none";
            document.body.appendChild(temp);
            try {
                temp.focus({ preventScroll: true });
                temp.select();
                const copied = document.execCommand("copy");
                if (!copied) {
                    throw new Error("Copy command was rejected");
                }
            } finally {
                temp.remove();
                if (
                    activeElement instanceof HTMLElement
                    && activeElement !== input
                    && activeElement.isConnected
                ) {
                    activeElement.focus({ preventScroll: true });
                }
                if (selection) {
                    selection.removeAllRanges();
                    ranges.forEach(function (range) { selection.addRange(range); });
                }
                window.scrollTo(scrollX, scrollY);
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
        menu.querySelectorAll(".message-action-menu-item").forEach(function (item) {
            if (item._veyroMenuCloseTimer) {
                clearTimeout(item._veyroMenuCloseTimer);
                item._veyroMenuCloseTimer = null;
            }
            if (item._veyroCopyResetTimer) {
                clearTimeout(item._veyroCopyResetTimer);
                item._veyroCopyResetTimer = null;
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

function inspectMessageActionMenuGeometry(menu) {
    window.requestAnimationFrame(function () {
        if (!menu.isConnected) return;
        const rows = Array.from(menu.querySelectorAll(".message-action-menu-item"));
        const bounds = rows.map(function (row) {
            const rect = row.getBoundingClientRect();
            const style = window.getComputedStyle(row);
            return {
                label: row.textContent.trim(),
                top: rect.top,
                bottom: rect.bottom,
                height: rect.height,
                display: style.display,
                position: style.position,
                transform: style.transform,
            };
        });
        const valid = bounds.every(function (rect, index) {
            const next = bounds[index + 1];
            return rect.height >= 44 && (!next || rect.bottom <= next.top + 0.5);
        });
        menu.dataset.layoutIntegrity = valid ? "valid" : "invalid";
        if (!valid) {
            console.error("Veyro message action menu layout invalid", {
                menu: menu.getBoundingClientRect().toJSON?.() || menu.getBoundingClientRect(),
                rows: bounds,
            });
        }
    });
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
    const list = document.createElement("ul");
    list.className = "message-action-menu-list";
    list.setAttribute("role", "none");

    actions.forEach(function (action) {
        const row = document.createElement("li");
        row.className = "message-action-menu-row message-action-menu-item";
        row.setAttribute("role", "menuitem");
        row.tabIndex = -1;
        if (action.icon) {
            const icon = document.createElement("i");
            icon.className = `message-action-menu-icon fa-${action.icon}`;
            icon.setAttribute("aria-hidden", "true");
            row.appendChild(icon);
            const label = document.createElement("span");
            label.className = "message-action-menu-label";
            label.textContent = action.label;
            row.appendChild(label);
        } else {
            row.textContent = action.label;
        }
        row.title = action.label;
        row.setAttribute("aria-label", action.label);
        row.addEventListener("click", async function (event) {
            event.preventDefault();
            event.stopPropagation();
            if (action.keepOpen) {
                const succeeded = await action.run(row);
                if (succeeded) {
                    if (row._veyroMenuCloseTimer) {
                        clearTimeout(row._veyroMenuCloseTimer);
                    }
                    row._veyroMenuCloseTimer = window.setTimeout(function () {
                        if (
                            activeMessageActionMenu
                            && activeMessageActionMenu.menu === menu
                        ) {
                            closeMessageActionMenu();
                        }
                        row._veyroMenuCloseTimer = null;
                    }, 1500);
                }
                return;
            }
            closeMessageActionMenu();
            action.run(row);
        });
        row.addEventListener("keydown", function (event) {
            if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                row.click();
            }
        });
        list.appendChild(row);
    });
    menu.appendChild(list);

    document.body.append(scrim, menu);
    positionMessageActionMenu(menu, anchor);
    inspectMessageActionMenuGeometry(menu);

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
    const firstItem = menu.querySelector(".message-action-menu-item");
    if (firstItem && window.innerWidth > 768) {
        firstItem.focus();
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

[attachBtn, pluginBtn].forEach(function (control) {
    if (control) control.addEventListener("click", closeResponseModePopover);
});

if (input) input.addEventListener("focus", closeResponseModePopover);

function normaliseResponseMode(value) {
    const candidate = typeof value === "string" ? value.toLowerCase() : "";
    return Object.hasOwn(RESPONSE_MODES, candidate) ? candidate : "normal";
}

function currentEffectiveTextMode() {
    if (effectiveTextModeOverride) return effectiveTextModeOverride;
    if (userPreferences.deep_research_enabled) return "deep_research";
    if (userPreferences.think_enabled) {
        return responseMode === "smart" ? "deep_think" : "think";
    }
    return responseMode;
}

function responseModeIndex(mode) {
    return Object.keys(RESPONSE_MODES).indexOf(normaliseResponseMode(mode));
}

function responseModeReducedMotion() {
    return window.matchMedia?.("(prefers-reduced-motion: reduce)").matches === true;
}

function responseModeNearestIndex(x) {
    return Math.max(0, Math.min(2, Math.round((x - RESPONSE_MODE_X[0]) / 120)));
}

function responseModeClampX(x) {
    return Math.max(RESPONSE_MODE_X[0], Math.min(RESPONSE_MODE_X[2], Number(x) || RESPONSE_MODE_X[1]));
}

function createResponseModeDisplacementTexture() {
    if (responseModeDisplacementTexture) return responseModeDisplacementTexture;
    const canvas = document.createElement("canvas");
    canvas.width = 192;
    canvas.height = 120;
    const context = canvas.getContext("2d");
    if (!context) return null;
    const map = context.createImageData(192, 120);
    for (let y = 0; y < 120; y += 1) {
        for (let x = 0; x < 192; x += 1) {
            const px = (x + 0.5) / 2 - 48;
            const py = (y + 0.5) / 2 - 30;
            const qx = px - Math.max(-18, Math.min(18, px));
            const qy = py;
            const radius = Math.hypot(qx, qy);
            const distance = radius / 25;
            const edge = Math.pow(Math.min(1, distance), 3.2)
                * Math.min(1, Math.max(0, (1.12 - distance) * 9));
            const offset = (y * 192 + x) * 4;
            map.data[offset] = Math.round(128 - 117 * (qx / (radius || 1)) * edge);
            map.data[offset + 1] = Math.round(128 - 117 * (qy / (radius || 1)) * edge);
            map.data[offset + 2] = 128;
            map.data[offset + 3] = 255;
        }
    }
    context.putImageData(map, 0, 0);
    responseModeDisplacementTexture = canvas.toDataURL("image/png");
    return responseModeDisplacementTexture;
}

function initialiseResponseModeOptics() {
    if (!responseModeOpticalSvg || !responseModeScene || !responseModeIndicator || !responseModeOpticalLayer) return;
    const suffix = `-${Math.random().toString(36).slice(2, 10)}`;
    const ids = {
        scene: `responseModeScene${suffix}`,
        filter: `responseModeOpticalFilter${suffix}`,
        clip: `responseModeLensClip${suffix}`,
        rail: `responseModeRailGradient${suffix}`,
        sheen: `responseModeSheenGradient${suffix}`,
        rim: `responseModeRimGradient${suffix}`,
    };
    const rename = (oldId, newId) => {
        const node = document.getElementById(oldId);
        if (node) node.id = newId;
        return node;
    };
    rename("responseModeScene", ids.scene);
    const filter = rename("responseModeOpticalFilter", ids.filter);
    const clip = rename("responseModeLensClip", ids.clip);
    const rail = rename("responseModeRailGradient", ids.rail);
    const sheen = rename("responseModeSheenGradient", ids.sheen);
    const rim = rename("responseModeRimGradient", ids.rim);
    const sample = document.getElementById("responseModeSceneSample");
    const opticalSample = document.getElementById("responseModeOpticalSample");
    const railShape = responseModeOpticalSvg.querySelector(".response-mode-rail");
    const sheenShape = responseModeOpticalSvg.querySelector(".response-mode-lens-sheen");
    const rimShape = responseModeOpticalSvg.querySelector(".response-mode-lens-rim");
    if (sample) sample.setAttribute("href", `#${ids.scene}`);
    if (opticalSample) {
        opticalSample.setAttribute("clip-path", `url(#${ids.clip})`);
        opticalSample.setAttribute("filter", `url(#${ids.filter})`);
    }
    if (railShape) railShape.style.fill = `url(#${ids.rail})`;
    if (sheenShape) sheenShape.style.fill = `url(#${ids.sheen})`;
    if (rimShape) rimShape.style.stroke = `url(#${ids.rim})`;
    const texture = createResponseModeDisplacementTexture();
    if (responseModeDisplacementMap && texture) {
        responseModeDisplacementMap.setAttribute("href", texture);
        responseModeDisplacementMap.setAttributeNS("http://www.w3.org/1999/xlink", "href", texture);
    }
}

function renderResponseModeOptics() {
    if (!responseModeIndicator || !responseModeOpticalLayer || !responseModeSceneSample) return;
    const scaleX = responseModeStretch;
    const scaleY = 1 - (responseModeStretch - 1) * 0.45;
    responseModeIndicator.setAttribute("transform", `translate(${responseModeX} 41.5) scale(${scaleX} ${scaleY})`);
    responseModeOpticalLayer.setAttribute("transform", `translate(${responseModeX} 41.5)`);
    responseModeOpticalLayer.setAttribute("opacity", String(responseModeGlass));
    responseModeSceneSample.setAttribute("transform", `scale(1.16) translate(${-responseModeX} -41.5)`);
}

function startResponseModeAnimation() {
    if (responseModeAnimationFrame !== null) return;
    if (responseModeReducedMotion()) {
        responseModeX = responseModeTargetX;
        responseModeGlass = responseModeGlassTarget;
        responseModeStretch = 1;
        renderResponseModeOptics();
        return;
    }
    responseModeLastFrame = 0;
    const frame = (timestamp) => {
        const dt = responseModeLastFrame ? Math.min(40, timestamp - responseModeLastFrame) : 16;
        responseModeLastFrame = timestamp;
        const oldX = responseModeX;
        responseModeX = responseModeDragging
            ? responseModeTargetX
            : responseModeX + (responseModeTargetX - responseModeX) * (1 - Math.exp(-dt / 39));
        responseModeGlass += (responseModeGlassTarget - responseModeGlass) * (1 - Math.exp(-dt / 30));
        const desiredStretch = 1 + Math.min(0.24, Math.abs(responseModeX - oldX) * 0.022);
        responseModeStretch += (desiredStretch - responseModeStretch) * (1 - Math.exp(-dt / 30));
        if (Math.abs(responseModeTargetX - responseModeX) < 0.08) responseModeX = responseModeTargetX;
        if (Math.abs(responseModeGlassTarget - responseModeGlass) < 0.008) responseModeGlass = responseModeGlassTarget;
        if (Math.abs(responseModeStretch - 1) < 0.005) responseModeStretch = 1;
        renderResponseModeOptics();
        const settled = Math.abs(responseModeTargetX - responseModeX) < 0.08
            && Math.abs(responseModeGlassTarget - responseModeGlass) < 0.008
            && Math.abs(responseModeStretch - 1) < 0.005;
        if (settled) {
            responseModeAnimationFrame = null;
            responseModeLastFrame = 0;
            return;
        }
        responseModeAnimationFrame = window.requestAnimationFrame(frame);
    };
    responseModeAnimationFrame = window.requestAnimationFrame(frame);
}

function destroyResponseModeOptics() {
    if (responseModeAnimationFrame !== null) {
        window.cancelAnimationFrame(responseModeAnimationFrame);
        responseModeAnimationFrame = null;
    }
    window.clearTimeout(responseModePulseTimer);
    responseModePulseTimer = null;
    if (responseModeDragging && responseModeOpticalSlider && responseModeActivePointer !== null) {
        responseModeOpticalSlider.releasePointerCapture?.(responseModeActivePointer);
    }
    responseModeDragging = false;
    responseModeActivePointer = null;
}

function syncResponseModeUi(displayMode = responseMode) {
    const baseLabel = RESPONSE_MODES[responseMode];
    const display = normaliseResponseMode(displayMode);
    const effectiveLabel = EFFECTIVE_TEXT_MODE_LABELS[currentEffectiveTextMode()] || baseLabel;
    if (responseModeLabel) responseModeLabel.textContent = effectiveLabel;
    if (responseModeValue) responseModeValue.textContent = RESPONSE_MODES[display] || baseLabel;
    if (responseModeSlider) {
        responseModeSlider.value = String(responseModeIndex(responseMode));
        responseModeSlider.setAttribute("aria-valuetext", RESPONSE_MODES[display] || baseLabel);
    }
    if (responseModeOpticalSlider) {
        const index = responseModeIndex(display);
        responseModeOpticalSlider.setAttribute("aria-valuenow", String(index));
        responseModeOpticalSlider.setAttribute("aria-valuetext", RESPONSE_MODES[display] || baseLabel);
    }
    document.querySelectorAll("[data-response-mode-label]").forEach(function (item) {
        item.classList.toggle("active", item.dataset.responseModeLabel === display);
        item.setAttribute("aria-pressed", item.dataset.responseModeLabel === display ? "true" : "false");
    });
}

function commitResponseMode(value) {
    setResponseMode(value, true);
    responseModeTargetX = RESPONSE_MODE_X[responseModeIndex(responseMode)];
    responseModeGlassTarget = 1;
    startResponseModeAnimation();
    window.clearTimeout(responseModePulseTimer);
    responseModePulseTimer = window.setTimeout(() => {
        responseModeGlassTarget = 0;
        startResponseModeAnimation();
    }, 260);
}

function responseModePointerX(event) {
    const rect = responseModeOpticalSvg?.getBoundingClientRect();
    if (!rect || !rect.width) return responseModeTargetX;
    return responseModeClampX((event.clientX - rect.left) * 360 / rect.width);
}

function responseModeSelectIndex(index) {
    const modes = Object.keys(RESPONSE_MODES);
    const safeIndex = Math.max(0, Math.min(2, Number(index) || 0));
    commitResponseMode(modes[safeIndex]);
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

function setResponseMode(value, persist = true) {
    responseMode = normaliseResponseMode(value);
    if (persist) {
        // Moving the Fast/Normal/Smart selector is an explicit current-turn
        // choice. It wins immediately even while stale capability settings
        // are being cleared on the server.
        effectiveTextModeOverride = responseMode;
        try {
            localStorage.setItem(RESPONSE_MODE_STORAGE_KEY, responseMode);
        } catch (error) {
            // Local persistence is optional; the current request still has a mode.
        }
        if (userPreferences.think_enabled) {
            void saveUserPreference("think_enabled", false, thinkToggle);
        }
        if (userPreferences.deep_research_enabled) {
            void saveUserPreference("deep_research_enabled", false, deepResearchToggle);
        }
    }
    syncResponseModeUi();
}

try {
    responseMode = normaliseResponseMode(localStorage.getItem(RESPONSE_MODE_STORAGE_KEY));
} catch (error) {
    responseMode = "normal";
}
initialiseResponseModeOptics();
responseModeX = RESPONSE_MODE_X[responseModeIndex(responseMode)];
responseModeTargetX = responseModeX;
syncResponseModeUi();
renderResponseModeOptics();
window.addEventListener("pagehide", destroyResponseModeOptics, { once: true });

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
        responseModeOpticalSlider?.focus();
    });
}

if (responseModeSlider) {
    responseModeSlider.addEventListener("input", function () {
        const modes = Object.keys(RESPONSE_MODES);
        const index = Math.max(0, Math.min(modes.length - 1, Number(responseModeSlider.value) || 0));
        responseModeSelectIndex(index);
    });
}

if (responseModeOpticalSlider) {
    responseModeOpticalSlider.addEventListener("pointerdown", function (event) {
        if (!event.isPrimary || responseModeActivePointer !== null) return;
        responseModeActivePointer = event.pointerId;
        responseModeDragging = true;
        responseModeGlassTarget = 1;
        responseModeTargetX = responseModePointerX(event);
        responseModeOpticalSlider.setPointerCapture?.(event.pointerId);
        syncResponseModeUi(Object.keys(RESPONSE_MODES)[responseModeNearestIndex(responseModeTargetX)]);
        startResponseModeAnimation();
        event.preventDefault();
    });
    responseModeOpticalSlider.addEventListener("pointermove", function (event) {
        if (!responseModeDragging || event.pointerId !== responseModeActivePointer) return;
        responseModeTargetX = responseModePointerX(event);
        syncResponseModeUi(Object.keys(RESPONSE_MODES)[responseModeNearestIndex(responseModeTargetX)]);
        startResponseModeAnimation();
        event.preventDefault();
    });
    const finishPointer = function (event, cancelled = false) {
        if (!responseModeDragging || event.pointerId !== responseModeActivePointer) return;
        responseModeDragging = false;
        responseModeActivePointer = null;
        responseModeOpticalSlider.releasePointerCapture?.(event.pointerId);
        const committedIndex = responseModeIndex(responseMode);
        const index = cancelled ? committedIndex : responseModeNearestIndex(responseModeTargetX);
        responseModeTargetX = RESPONSE_MODE_X[index];
        if (cancelled) {
            responseModeGlassTarget = 0;
            syncResponseModeUi();
        } else {
            setResponseMode(Object.keys(RESPONSE_MODES)[index], true);
            responseModeGlassTarget = 0;
        }
        startResponseModeAnimation();
        event.preventDefault();
    };
    responseModeOpticalSlider.addEventListener("pointerup", (event) => finishPointer(event, false));
    responseModeOpticalSlider.addEventListener("pointercancel", (event) => finishPointer(event, true));
    responseModeOpticalSlider.addEventListener("keydown", function (event) {
        const current = responseModeIndex(responseMode);
        let index = null;
        if (event.key === "ArrowLeft" || event.key === "ArrowDown") index = current - 1;
        if (event.key === "ArrowRight" || event.key === "ArrowUp") index = current + 1;
        if (event.key === "Home") index = 0;
        if (event.key === "End") index = 2;
        if (event.key === "Enter" || event.key === " ") index = current;
        if (index === null) return;
        event.preventDefault();
        responseModeSelectIndex(Math.max(0, Math.min(2, index)));
    });
}

document.querySelectorAll("[data-response-mode-label]").forEach(function (label) {
    label.addEventListener("click", function () {
        responseModeSelectIndex(responseModeIndex(label.dataset.responseModeLabel));
    });
});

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
            settleLiveAssistant(requestState.liveAssistant);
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

function isPersistedDatabaseId(value) {
    const id = Number(value);
    return Number.isSafeInteger(id) && id > 0;
}

function setPersistedMessageIdentity(message, { messageId, conversationId }) {
    if (!message) return false;
    if (!isPersistedDatabaseId(messageId) || !isPersistedDatabaseId(conversationId)) {
        delete message.dataset.messageId;
        delete message.dataset.conversationId;
        return false;
    }
    message.dataset.messageId = String(Number(messageId));
    message.dataset.conversationId = String(Number(conversationId));
    return true;
}

function resolvePersistedAssistantRegenerationTarget(message) {
    const assistantMessageId = Number(message?.dataset?.messageId);
    const messageConversationId = Number(message?.dataset?.conversationId);
    const currentConversationId = Number(activeConversationId);
    if (
        !isPersistedDatabaseId(assistantMessageId)
        || !isPersistedDatabaseId(messageConversationId)
        || !isPersistedDatabaseId(currentConversationId)
        || messageConversationId !== currentConversationId
    ) {
        return null;
    }
    return { assistantMessageId, conversationId: currentConversationId };
}

async function regenerateAssistantMessage(message) {
    closeMessageActionMenu();
    const target = resolvePersistedAssistantRegenerationTarget(message);
    if (!target) return;
    const { assistantMessageId, conversationId } = target;
    if (
        !isPersistedDatabaseId(assistantMessageId)
        || !isPersistedDatabaseId(conversationId)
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
        liveAssistant: beginExistingAssistantReveal(message),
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
            && Number(data.assistant_message_id) === assistantMessageId
            && isCurrentAssistantRegenerationTarget(requestState)
        ) {
            closeMessageActionMenu();
            // The row is replaced in place; retain canonical persisted IDs for
            // follow-up actions after reloads and regenerations.
            setPersistedMessageIdentity(message, {
                messageId: data.assistant_message_id,
                conversationId,
            });
            const revealed = await revealCompletedAssistantText(
                requestState.liveAssistant,
                data.reply,
                function () { return isCurrentAssistantRegenerationTarget(requestState); }
            );
            if (!revealed || !isCurrentAssistantRegenerationTarget(requestState)) return;
            requestState.liveAssistant.finalized = true;
            addMessage("AI", data.reply, "ai", {
                existingElement: message,
                messageId: data.assistant_message_id,
                conversationId,
                deliveryIntents: ["normal"],
            });
            scrollChatToLatest();
        }
    } catch (error) {
        if (requestState.cancelled || error?.name === "AbortError") {
            return;
        }
        console.error("REGENERATE RESPONSE ERROR:", error);
        showUpstreamRateLimitError("Something went wrong. Please try again.", null);
    } finally {
        settleLiveAssistant(requestState.liveAssistant);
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

    const persistedUrl = typeof attachment.url === "string"
        && attachment.url.startsWith("/message-attachments/")
        ? attachment.url
        : "";

    if (persistedUrl || attachment.file) {
        const image = document.createElement("img");
        image.className = "chat-image";
        image.alt = attachmentDisplayName(attachment);
        image.addEventListener("error", function () {
            tile.classList.add("sent-image-tile-unavailable");
            tile.replaceChildren(createUnavailableImageContent(attachment));
        }, { once: true });
        if (persistedUrl) {
            image.src = persistedUrl;
        } else {
            const reader = new FileReader();
            reader.onload = function () {
                if (image.isConnected) {
                    image.src = typeof reader.result === "string" ? reader.result : "";
                }
            };
            reader.onerror = function () {
                tile.classList.add("sent-image-tile-unavailable");
                tile.replaceChildren(createUnavailableImageContent(attachment));
            };
            reader.readAsDataURL(attachment.file);
        }
        tile.appendChild(image);
        return tile;
    }

    // Older metadata-only records predate private image storage. Keep their
    // gallery position without inventing a URL; newly saved records use the
    // authenticated persisted source above.
    tile.classList.add("sent-image-tile-unavailable");
    tile.appendChild(createUnavailableImageContent(attachment));
    return tile;
}

function hydrateOptimisticUserAttachments(messageElement, attachments) {
    if (!messageElement || !Array.isArray(attachments) || !attachments.length) {
        return;
    }
    const bubble = messageElement.querySelector(".user-message-shell");
    if (!bubble) return;
    attachments.forEach(function (attachment, fallbackPosition) {
        if (
            attachment.kind !== "image"
            || typeof attachment.url !== "string"
            || !attachment.url.startsWith("/message-attachments/")
        ) {
            return;
        }
        const position = Number.isInteger(Number(attachment.position))
            ? Number(attachment.position)
            : fallbackPosition;
        const tile = bubble.querySelector(
            `.sent-image-tile[data-attachment-position="${position}"]`
        );
        if (tile) {
            tile.replaceWith(createSentImageTile(attachment, position));
        }
    });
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
const RICH_RESPONSE_SCHEMA_VERSION = 1;
const RICH_RESPONSE_FENCE_LABELS = new Set(["veyro", "veyro-ui", "rich-response"]);
const MATH_FENCE_LABELS = new Set(["math", "latex", "tex"]);
const DIAGRAM_FENCE_LABELS = new Set(["diagram", "flow", "flowchart", "mermaid"]);
const CHART_FENCE_LABELS = new Set(["chart", "veyro-chart"]);
const DETAILS_FENCE_LABELS = new Set(["details", "expandable"]);
const RESPONSE_ICON_REGISTRY = Object.freeze({
    info: { className: "fa-solid fa-circle-info", label: "Information" },
    note: { className: "fa-regular fa-note-sticky", label: "Note" },
    tip: { className: "fa-regular fa-lightbulb", label: "Tip" },
    warning: { className: "fa-solid fa-triangle-exclamation", label: "Warning" },
    error: { className: "fa-solid fa-circle-exclamation", label: "Error" },
    success: { className: "fa-solid fa-circle-check", label: "Success" },
    important: { className: "fa-solid fa-star", label: "Important" },
    code: { className: "fa-solid fa-code", label: "Code" },
    file: { className: "fa-regular fa-file-lines", label: "File" },
    calendar: { className: "fa-regular fa-calendar", label: "Calendar" },
    clock: { className: "fa-regular fa-clock", label: "Time" },
    settings: { className: "fa-solid fa-gear", label: "Settings" },
    security: { className: "fa-solid fa-shield-halved", label: "Security" },
    search: { className: "fa-solid fa-magnifying-glass", label: "Search" },
    download: { className: "fa-solid fa-download", label: "Download" },
    check: { className: "fa-solid fa-check", label: "Complete" },
    database: { className: "fa-solid fa-database", label: "Database" },
    cloud: { className: "fa-solid fa-cloud", label: "Cloud" },
    chart: { className: "fa-solid fa-chart-column", label: "Chart" },
    education: { className: "fa-solid fa-graduation-cap", label: "Education" },
    navigation: { className: "fa-solid fa-compass", label: "Navigation" },
});
const CALLOUT_TYPES = new Set(["info", "note", "tip", "warning", "error", "success", "important"]);
const CHART_TYPES = new Set(["bar", "progress", "line", "pie", "doughnut", "scatter"]);
const RESPONSE_OPTION_ID = /^[a-z][a-z0-9_-]{0,31}$/;
const responseChartData = new WeakMap();
const CODE_PREFERENCES_STORAGE_KEY = "veyro.codePreferences";
const DEFAULT_CODE_PREFERENCES = Object.freeze({
    fontSize: "default",
    fontFamily: "default",
    lineNumbers: false,
    wordWrap: false,
    theme: "follow",
    tabSize: 8,
});
const CODE_LANGUAGE_DETAILS = Object.freeze({
    python: { label: "Python", extension: "py" },
    javascript: { label: "JavaScript", extension: "js" },
    typescript: { label: "TypeScript", extension: "ts" },
    html: { label: "HTML", extension: "html" },
    css: { label: "CSS", extension: "css" },
    json: { label: "JSON", extension: "json" },
    bash: { label: "Bash", extension: "sh" },
    java: { label: "Java", extension: "java" },
    cpp: { label: "C++", extension: "cpp" },
    c: { label: "C", extension: "c" },
    csharp: { label: "C#", extension: "cs" },
    php: { label: "PHP", extension: "php" },
    sql: { label: "SQL", extension: "sql" },
    markdown: { label: "Markdown", extension: "md" },
    yaml: { label: "YAML", extension: "yaml" },
    xml: { label: "XML", extension: "xml" },
    text: { label: "Text", extension: "txt" },
});
const CODE_LANGUAGE_ALIASES = Object.freeze({
    py: "python",
    js: "javascript",
    jsx: "javascript",
    ts: "typescript",
    tsx: "typescript",
    shell: "bash",
    sh: "bash",
    zsh: "bash",
    "c++": "cpp",
    cs: "csharp",
    md: "markdown",
    yml: "yaml",
    plaintext: "text",
    plain: "text",
    txt: "text",
    unknown: "text",
});
let codePreferenceStorageRecord = {};
let codePreferences = loadCodePreferences();
let activeCodePreferencesPopover = null;
let activeCodePreferenceListbox = null;
let activeCodeMoreMenu = null;
let activeCodeFullscreen = null;
let codeBlockSequence = 0;
let codePreferenceListboxSequence = 0;

function normaliseCodePreferences(value) {
    const candidate = value && typeof value === "object" ? value : {};
    const includes = function (options, current, fallback) {
        return options.includes(current) ? current : fallback;
    };
    const migratedFontSize = candidate.fontSize === "extra-large" ? "large" : candidate.fontSize;
    const migratedFontFamily = ["menlo", "monaco", "courier-new"].includes(candidate.fontFamily)
        ? "default"
        : candidate.fontFamily;
    const migratedTheme = candidate.theme === "monochrome" ? "follow" : candidate.theme;
    return {
        fontSize: includes(["small", "default", "large"], migratedFontSize, DEFAULT_CODE_PREFERENCES.fontSize),
        fontFamily: includes(["default", "consolas", "system"], migratedFontFamily, DEFAULT_CODE_PREFERENCES.fontFamily),
        lineNumbers: candidate.lineNumbers === true,
        wordWrap: candidate.wordWrap === true,
        theme: includes(["follow", "dark", "light", "high-contrast"], migratedTheme, DEFAULT_CODE_PREFERENCES.theme),
        tabSize: [2, 4, 8].includes(Number(candidate.tabSize)) ? Number(candidate.tabSize) : DEFAULT_CODE_PREFERENCES.tabSize,
    };
}

function loadCodePreferences() {
    try {
        const stored = JSON.parse(localStorage.getItem(CODE_PREFERENCES_STORAGE_KEY) || "null");
        codePreferenceStorageRecord = stored && typeof stored === "object" ? { ...stored } : {};
        return normaliseCodePreferences(codePreferenceStorageRecord);
    } catch (_error) {
        codePreferenceStorageRecord = {};
        return { ...DEFAULT_CODE_PREFERENCES };
    }
}

function saveCodePreferences() {
    try {
        codePreferenceStorageRecord = { ...codePreferenceStorageRecord, ...codePreferences };
        localStorage.setItem(CODE_PREFERENCES_STORAGE_KEY, JSON.stringify(codePreferenceStorageRecord));
    } catch (_error) {
        // Code appearance remains available for this page when storage is blocked.
    }
}

function formatCodeLanguage(language) {
    const raw = String(language || "").trim().toLowerCase();
    const candidate = CODE_LANGUAGE_ALIASES[raw] || raw || "text";
    const id = /^[a-z0-9+#.-]+$/.test(candidate) ? candidate : "text";
    const known = CODE_LANGUAGE_DETAILS[id];
    if (known) return { id, label: known.label, extension: known.extension };
    const label = id
        .replace(/[^a-z0-9+#.-]+/g, " ")
        .split(/[ ._-]+/)
        .filter(Boolean)
        .map(function (part) { return part.charAt(0).toUpperCase() + part.slice(1); })
        .join(" ") || "Code";
    return { id, label, extension: "txt" };
}

const CODE_SYNTAX_KEYWORDS = new Set((
    "and as async await break case catch class const continue def delete do else elif except export extends false finally "
    + "for from function if import in instanceof interface let new none null of or pass raise return select switch throw true "
    + "try type typeof union update var void when where while with yield"
).split(" "));

function appendCodeSyntaxToken(parent, value, type) {
    if (!value) return;
    if (!type) {
        parent.appendChild(document.createTextNode(value));
        return;
    }
    const token = document.createElement("span");
    token.className = `veyro-code-token veyro-code-token-${type}`;
    token.textContent = value;
    parent.appendChild(token);
}

function appendHighlightedCodeLine(parent, sourceLine, language) {
    const line = String(sourceLine || "");
    const languageId = String(language || "text").toLowerCase();
    let index = 0;
    let plain = "";
    const flushPlain = function () {
        appendCodeSyntaxToken(parent, plain, "");
        plain = "";
    };
    const lineComment = ["python", "bash"].includes(languageId)
        ? "#"
        : languageId === "sql" ? "--" : ["javascript", "typescript", "css", "json", "java", "cpp", "c", "csharp", "php"].includes(languageId) ? "//" : "";

    while (index < line.length) {
        const rest = line.slice(index);
        if (languageId === "html" && rest.startsWith("<!--")) {
            flushPlain();
            appendCodeSyntaxToken(parent, rest, "comment");
            break;
        }
        if (rest.startsWith("/*")) {
            flushPlain();
            const end = line.indexOf("*/", index + 2);
            const finish = end < 0 ? line.length : end + 2;
            appendCodeSyntaxToken(parent, line.slice(index, finish), "comment");
            index = finish;
            continue;
        }
        if (lineComment && rest.startsWith(lineComment)) {
            flushPlain();
            appendCodeSyntaxToken(parent, rest, "comment");
            break;
        }
        const character = line[index];
        if (character === '"' || character === "'" || character === "`") {
            flushPlain();
            const quote = character;
            let finish = index + 1;
            while (finish < line.length) {
                if (line[finish] === "\\") {
                    finish += 2;
                    continue;
                }
                finish += 1;
                if (line[finish - 1] === quote) break;
            }
            appendCodeSyntaxToken(parent, line.slice(index, finish), "string");
            index = finish;
            continue;
        }
        const number = rest.match(/^(?:0x[\da-f]+|\d+(?:\.\d+)?)/i);
        if (number) {
            flushPlain();
            appendCodeSyntaxToken(parent, number[0], "number");
            index += number[0].length;
            continue;
        }
        const identifier = rest.match(/^[A-Za-z_$][\w$]*/);
        if (identifier) {
            flushPlain();
            const value = identifier[0];
            const lower = value.toLowerCase();
            const next = line.slice(index + value.length).trimStart()[0];
            const before = line.slice(0, index);
            let type = "";
            if (CODE_SYNTAX_KEYWORDS.has(lower)) type = "keyword";
            else if (next === "(") type = "function";
            else if ((languageId === "html" && /<\/?\s*$/.test(before)) || /^[A-Z]/.test(value)) type = "type";
            else if (["json", "css"].includes(languageId) && next === ":") type = "property";
            appendCodeSyntaxToken(parent, value, type);
            index += value.length;
            continue;
        }
        plain += character;
        index += 1;
    }
    flushPlain();
}

function renderCodeLineNumbers(block) {
    const code = block.querySelector("pre > code");
    if (!code) return;
    const state = block._veyroCodeState;
    const rawCode = String(state ? state.workingCode : block._veyroRawCode || "");
    const language = state?.language?.id || block.dataset.language || "text";
    const fragment = document.createDocumentFragment();
    rawCode.split("\n").forEach(function (line, index, lines) {
        if (codePreferences.lineNumbers) {
            const row = document.createElement("span");
            row.className = "veyro-code-line";
            const number = document.createElement("span");
            number.className = "veyro-code-line-number";
            number.setAttribute("aria-hidden", "true");
            number.textContent = String(index + 1);
            const content = document.createElement("span");
            content.className = "veyro-code-line-content";
            appendHighlightedCodeLine(content, line, language);
            row.append(number, content);
            fragment.appendChild(row);
        } else {
            appendHighlightedCodeLine(fragment, line, language);
            if (index < lines.length - 1) fragment.appendChild(document.createTextNode("\n"));
        }
    });
    code.replaceChildren(fragment);
    code.dataset.veyroLineNumbers = String(codePreferences.lineNumbers);
    code.dataset.veyroSyntaxHighlighted = "true";
}

function applyCodePreferencesToBlock(block) {
    block.dataset.codeFontSize = codePreferences.fontSize;
    block.dataset.codeFontFamily = codePreferences.fontFamily;
    block.dataset.codeLineNumbers = String(codePreferences.lineNumbers);
    block.dataset.codeWrap = String(codePreferences.wordWrap);
    block.dataset.codeTheme = codePreferences.theme;
    block.dataset.codeTabSize = String(codePreferences.tabSize);
    block.style.setProperty("--veyro-code-tab-size", String(codePreferences.tabSize));
    if (!block._veyroCodeState?.editing) renderCodeLineNumbers(block);
}

function applyCodePreferences() {
    document.querySelectorAll("[data-veyro-code-block]").forEach(applyCodePreferencesToBlock);
    if (activeCodePreferencesPopover?.popover?._veyroSync) {
        activeCodePreferencesPopover.popover._veyroSync();
    }
}

function updateCodePreferences(patch) {
    codePreferences = normaliseCodePreferences({ ...codePreferences, ...patch });
    saveCodePreferences();
    applyCodePreferences();
}

function resetCodePreferences() {
    codePreferences = { ...DEFAULT_CODE_PREFERENCES };
    saveCodePreferences();
    applyCodePreferences();
}

function createCodeToolButton(label, iconClass, actionName, onClick, options = {}) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `veyro-code-tool-button veyro-code-${actionName}-button`;
    button.dataset.codeAction = actionName;
    button.title = label;
    button.setAttribute("aria-label", label);
    const icon = document.createElement("i");
    icon.className = `fa-solid ${iconClass}`;
    icon.setAttribute("aria-hidden", "true");
    button.appendChild(icon);
    if (options.showLabel) {
        const text = document.createElement("span");
        text.className = "veyro-code-tool-label";
        text.textContent = options.label || label;
        button.appendChild(text);
        button.classList.add("has-label");
    }
    button.addEventListener("click", onClick);
    return button;
}

function getCodeState(block) {
    return block?._veyroCodeState || null;
}

function currentCodeForBlock(block) {
    const state = getCodeState(block);
    return String(state ? state.workingCode : block?._veyroRawCode || "");
}

function triggerCodeDownload(block) {
    const rawCode = currentCodeForBlock(block);
    const blob = new Blob([rawCode], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = block.dataset.codeDownloadName || "veyro-code.txt";
    link.hidden = true;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(function () { URL.revokeObjectURL(url); }, 0);
}

function resizeCodeEditor(editor) {
    if (!editor || editor.closest(".veyro-code-fullscreen-block")) return;
    editor.style.height = "auto";
    const cap = Math.min(480, Math.max(220, window.innerHeight * 0.58));
    editor.style.height = `${Math.min(editor.scrollHeight, cap)}px`;
}

function handleCodeEditorTab(editor, event) {
    if (event.key !== "Tab") return;
    event.preventDefault();
    const tab = " ".repeat(codePreferences.tabSize || DEFAULT_CODE_PREFERENCES.tabSize);
    const value = editor.value;
    const start = editor.selectionStart;
    const end = editor.selectionEnd;
    const lineStart = value.lastIndexOf("\n", start - 1) + 1;
    if (event.shiftKey) {
        const selectedEnd = end > start && value[end - 1] === "\n" ? end - 1 : end;
        const lineEnd = value.indexOf("\n", selectedEnd);
        const rangeEnd = lineEnd < 0 ? value.length : lineEnd;
        const segment = value.slice(lineStart, rangeEnd);
        const indentation = new RegExp(`^(?: {1,${tab.length}}|\\t)`, "gm");
        let removedBeforeStart = 0;
        let removedTotal = 0;
        const unindented = segment.replace(indentation, function (match, offset) {
            if (offset === 0) removedBeforeStart = match.length;
            removedTotal += match.length;
            return "";
        });
        editor.setRangeText(unindented, lineStart, rangeEnd, "select");
        editor.setSelectionRange(
            Math.max(lineStart, start - removedBeforeStart),
            Math.max(lineStart, end - removedTotal),
        );
    } else if (start === end) {
        editor.setRangeText(tab, start, end, "end");
    } else {
        const selectedEnd = value[end - 1] === "\n" ? end - 1 : end;
        const lineEnd = value.indexOf("\n", selectedEnd);
        const rangeEnd = lineEnd < 0 ? value.length : lineEnd;
        const segment = value.slice(lineStart, rangeEnd);
        const indented = tab + segment.replace(/\n/g, `\n${tab}`);
        const lineCount = segment.split("\n").length;
        editor.setRangeText(indented, lineStart, rangeEnd, "select");
        editor.setSelectionRange(start + tab.length, end + tab.length * lineCount);
    }
    editor.dispatchEvent(new Event("input", { bubbles: true }));
}

function createCodeViewport(block) {
    const state = getCodeState(block);
    const viewport = document.createElement("div");
    viewport.className = "veyro-code-viewport";
    if (state?.editing) {
        const editor = document.createElement("textarea");
        editor.className = "veyro-code-editor";
        editor.value = state.draftCode;
        editor.setAttribute("aria-label", `Edit ${state.language.label} code`);
        editor.spellcheck = false;
        editor.autocomplete = "off";
        editor.autocapitalize = "off";
        editor.setAttribute("autocorrect", "off");
        editor.setAttribute("wrap", codePreferences.wordWrap ? "soft" : "off");
        editor.addEventListener("keydown", function (event) {
            handleCodeEditorTab(editor, event);
        });
        editor.addEventListener("input", function () {
            state.draftCode = editor.value;
            state.instances.forEach(function (instance) {
                instance.dataset.codeDirty = String(state.draftCode !== state.workingCode);
            });
            resizeCodeEditor(editor);
        });
        viewport.appendChild(editor);
        window.requestAnimationFrame(function () { resizeCodeEditor(editor); });
        return viewport;
    }
    const pre = document.createElement("pre");
    const code = document.createElement("code");
    code.className = `language-${state?.language?.id || block.dataset.language || "text"}`;
    pre.appendChild(code);
    viewport.appendChild(pre);
    return viewport;
}

function renderCodeViewerSurface(block) {
    const oldScroller = block.querySelector(
        ":scope > .veyro-code-viewport > :is(pre, textarea)"
    );

    const scrollPosition = {
        left: oldScroller?.scrollLeft || 0,
        top: oldScroller?.scrollTop || 0,
    };

    const oldViewport = block.querySelector(
        ":scope > .veyro-code-viewport"
    );

    const viewport = createCodeViewport(block);

    if (oldViewport) {
        oldViewport.replaceWith(viewport);
    } else {
        block.appendChild(viewport);
    }

    applyCodePreferencesToBlock(block);

    const scroller = viewport.querySelector(
        ":scope > :is(pre, textarea)"
    );

    // Focus the editor immediately after mounting.
    // Keyboard input must not depend on animation-frame timing.
    if (scroller?.isConnected && scroller.matches("textarea")) {
        scroller.focus({ preventScroll: true });
    }

    // Restore scroll position after layout calculation.
    window.requestAnimationFrame(function () {
        if (!scroller?.isConnected) return;

        scroller.scrollLeft = scrollPosition.left;
        scroller.scrollTop = scrollPosition.top;
    });
}

function createCodeLanguageHeading(state) {
    const heading = document.createElement("div");
    heading.className = "veyro-code-heading";
    const icon = document.createElement("i");
    icon.className = "fa-solid fa-code";
    icon.setAttribute("aria-hidden", "true");
    const language = document.createElement("span");
    language.className = "veyro-code-language";
    language.textContent = state.language.label;
    heading.append(icon, language);
    if (state.editing || state.edited) {
        const status = document.createElement("span");
        status.className = "veyro-code-state-badge";
        status.textContent = state.editing ? "Editing" : "Edited";
        heading.appendChild(status);
    }
    return heading;
}

function syncCodeState(state, options = {}) {
    state.edited = state.workingCode !== state.originalCode;
    Array.from(state.instances).forEach(function (block) {
        if (!block.isConnected) {
            state.instances.delete(block);
            return;
        }
        block._veyroRawCode = state.workingCode;
        block.dataset.codeEdited = String(state.edited);
        block.dataset.codeEditing = String(state.editing);
        block.dataset.codeDirty = String(state.editing && state.draftCode !== state.workingCode);
        if (options.surface !== false) renderCodeViewerSurface(block);
        if (block._veyroRefreshHeader) block._veyroRefreshHeader();
    });
}

function beginCodeEditing(block) {
    const state = getCodeState(block);
    if (!state || state.editing) return;
    closeCodeMoreMenu();
    state.editing = true;
    state.draftCode = state.workingCode;
    syncCodeState(state);
}

function openCodeDiscardConfirmation(block, onDiscard) {
    const state = getCodeState(block);
    const titleId = `veyroCodeDiscardTitle${++responseDialogSequence}`;
    const shell = createResponseDialogShell(null, "veyro-code-confirm-dialog", titleId);
    const title = document.createElement("h2");
    title.id = titleId;
    title.textContent = "Discard your changes?";
    const description = document.createElement("p");
    description.textContent = "Your original code and last saved copy will remain available.";
    const actions = document.createElement("div");
    actions.className = "veyro-code-confirm-actions";
    const keep = document.createElement("button");
    keep.type = "button";
    keep.className = "veyro-code-dialog-secondary";
    keep.textContent = "Keep editing";
    const discard = document.createElement("button");
    discard.type = "button";
    discard.className = "veyro-code-dialog-primary";
    discard.textContent = "Discard";
    actions.append(keep, discard);
    shell.dialog.append(title, description, actions);
    const baseClose = shell.close;
    function onKeydown(event) {
        if (event.key === "Escape") {
            event.preventDefault();
            shell.close();
        } else {
            trapDialogFocus(shell.dialog, event);
        }
    }
    shell.close = function () {
        document.removeEventListener("keydown", onKeydown);
        baseClose();
    };
    keep.addEventListener("click", shell.close);
    shell.backdrop.addEventListener("click", shell.close);
    discard.addEventListener("click", function () {
        shell.close();
        onDiscard(state);
    });
    document.addEventListener("keydown", onKeydown);
    keep.focus({ preventScroll: true });
}

function cancelCodeEditing(block, onComplete) {
    const state = getCodeState(block);
    if (!state?.editing) {
        if (onComplete) onComplete();
        return;
    }
    const discard = function () {
        state.draftCode = state.workingCode;
        state.editing = false;
        syncCodeState(state);
        if (onComplete) onComplete();
    };
    if (state.draftCode !== state.workingCode) openCodeDiscardConfirmation(block, discard);
    else discard();
}

function saveCodeEditing(block) {
    const state = getCodeState(block);
    if (!state?.editing) return;
    state.workingCode = state.draftCode;
    state.editing = false;
    syncCodeState(state);
}

function revertCodeToOriginal(block) {
    const state = getCodeState(block);
    if (!state) return;
    state.workingCode = state.originalCode;
    state.draftCode = state.originalCode;
    state.editing = false;
    syncCodeState(state);
}

function resetCodeView(block) {
    const scroller = block.querySelector(":scope > .veyro-code-viewport > :is(pre, textarea)");
    if (scroller) scroller.scrollTo({ left: 0, top: 0 });
}

function renderCodeViewerHeader(block) {
    const state = getCodeState(block);
    const header = block.querySelector(":scope > .veyro-code-block-header");
    if (!state || !header) return;
    const actions = document.createElement("div");
    actions.className = "veyro-code-block-actions";
    if (state.editing) {
        actions.append(
            createCodeToolButton("Cancel editing", "fa-xmark", "cancel-edit", function () {
                cancelCodeEditing(block);
            }, { showLabel: true, label: "Cancel" }),
            createCodeToolButton("Save edited copy", "fa-check", "save-copy", function () {
                saveCodeEditing(block);
            }, { showLabel: true, label: "Save copy" }),
        );
    } else {
        const edit = createCodeToolButton("Edit code", "fa-pen", "edit", function () {
            beginCodeEditing(block);
        }, { showLabel: true, label: "Edit" });
        const copy = createResponseCopyButton("Copy", function () { return currentCodeForBlock(block); });
        copy.classList.add("veyro-code-copy-button");
        copy.dataset.codeAction = "copy";
        const expand = createCodeToolButton("Expand code", "fa-expand", "expand", function () {
            openCodeFullscreen(block, expand);
        }, { showLabel: true, label: "Expand" });
        const more = createCodeToolButton("More code actions", "fa-ellipsis", "more", function () {
            openCodeMoreMenu(block, more);
        });
        more.setAttribute("aria-haspopup", "menu");
        more.setAttribute("aria-expanded", "false");
        actions.append(edit, copy, expand, more);
    }
    header.replaceChildren(createCodeLanguageHeading(state), actions);
}

function closeCodeMoreMenu(options = {}) {
    if (!activeCodeMoreMenu) return;
    const current = activeCodeMoreMenu;
    activeCodeMoreMenu = null;
    current.close(options.restoreFocus === true);
}

function positionCodeMoreMenu(menu, anchor) {
    const rect = anchor.getBoundingClientRect();
    const bounds = menu.getBoundingClientRect();
    const viewport = getActionMenuViewport();
    const inset = 10;
    const below = rect.bottom + 6;
    const top = below + bounds.height <= viewport.bottom - inset
        ? below
        : Math.max(viewport.top + inset, rect.top - bounds.height - 6);
    const left = Math.min(
        Math.max(viewport.left + inset, rect.right - bounds.width),
        Math.max(viewport.left + inset, viewport.right - bounds.width - inset),
    );
    menu.style.left = `${Math.round(left)}px`;
    menu.style.top = `${Math.round(top)}px`;
}

function createCodeMoreMenuItem(label, iconClass, action) {
    const item = document.createElement("button");
    item.type = "button";
    item.className = "veyro-code-more-menu-item";
    item.setAttribute("role", "menuitem");
    const icon = document.createElement("i");
    icon.className = `fa-solid ${iconClass}`;
    icon.setAttribute("aria-hidden", "true");
    const text = document.createElement("span");
    text.textContent = label;
    item.append(icon, text);
    item.addEventListener("click", function () {
        closeCodeMoreMenu();
        action();
    });
    return item;
}

function openCodeRewriteDialog(block) {
    const state = getCodeState(block);
    if (!state) return;
    const titleId = `veyroCodeRewriteTitle${++responseDialogSequence}`;
    const shell = createResponseDialogShell(null, "veyro-code-rewrite-dialog", titleId);
    const baseClose = shell.close;
    function onKeydown(event) {
        if (event.key === "Escape") {
            event.preventDefault();
            shell.close();
        } else {
            trapDialogFocus(shell.dialog, event);
        }
    }
    shell.close = function () {
        document.removeEventListener("keydown", onKeydown);
        baseClose();
    };
    document.addEventListener("keydown", onKeydown);
    const heading = document.createElement("div");
    heading.className = "veyro-code-rewrite-heading";
    const title = document.createElement("h2");
    title.id = titleId;
    title.textContent = "Rewrite code";
    const close = createCodeToolButton("Close rewrite", "fa-xmark", "rewrite-close", shell.close);
    heading.append(title, close);
    const description = document.createElement("p");
    description.textContent = "Choose an instruction. Veyro will only replace your editable copy after you approve a preview.";
    const choices = document.createElement("div");
    choices.className = "veyro-code-rewrite-choices";
    const status = document.createElement("p");
    status.className = "veyro-code-rewrite-status";
    status.setAttribute("role", "status");

    function showPreview(result) {
        const rewritten = String(result || "");
        if (!rewritten) {
            status.textContent = "No rewrite was returned.";
            return;
        }
        const preview = document.createElement("div");
        preview.className = "veyro-code-rewrite-preview";
        const label = document.createElement("strong");
        label.textContent = "Preview";
        const pre = document.createElement("pre");
        const code = document.createElement("code");
        rewritten.split("\n").forEach(function (line, index, lines) {
            appendHighlightedCodeLine(code, line, state.language.id);
            if (index < lines.length - 1) code.appendChild(document.createTextNode("\n"));
        });
        pre.appendChild(code);
        const actions = document.createElement("div");
        actions.className = "veyro-code-rewrite-preview-actions";
        const cancel = document.createElement("button");
        cancel.type = "button";
        cancel.className = "veyro-code-dialog-secondary";
        cancel.textContent = "Cancel";
        const replace = document.createElement("button");
        replace.type = "button";
        replace.className = "veyro-code-dialog-primary";
        replace.textContent = "Replace edited copy";
        cancel.addEventListener("click", shell.close);
        replace.addEventListener("click", function () {
            state.draftCode = rewritten;
            state.editing = true;
            syncCodeState(state);
            shell.close();
        });
        actions.append(cancel, replace);
        preview.append(label, pre, actions);
        choices.replaceWith(preview);
        description.textContent = "Review the proposed rewrite before replacing your editable copy.";
        status.remove();
        replace.focus({ preventScroll: true });
    }

    function requestPreview(instruction) {
        status.textContent = "Preparing rewrite preview…";
        let settled = false;
        const detail = {
            code: state.workingCode,
            originalCode: state.originalCode,
            language: state.language.id,
            instruction,
            resolve: function (result) {
                if (settled || !shell.layer.isConnected) return;
                settled = true;
                showPreview(result);
            },
            reject: function (message) {
                if (settled || !shell.layer.isConnected) return;
                settled = true;
                status.textContent = String(message || "The rewrite preview could not be prepared.");
            },
        };
        const event = new CustomEvent("veyro:code-rewrite-request", { detail, cancelable: true });
        const unhandled = document.dispatchEvent(event);
        if (unhandled && !settled) {
            settled = true;
            status.textContent = "AI rewrite is not connected in this local build. Your code was not changed.";
        }
    }

    [
        "Clean up", "Simplify", "Improve readability", "Add comments",
        "Remove comments", "Optimize structure", "Fix obvious issues",
    ].forEach(function (instruction) {
        const choice = document.createElement("button");
        choice.type = "button";
        choice.textContent = instruction;
        choice.addEventListener("click", function () { requestPreview(instruction); });
        choices.appendChild(choice);
    });
    const custom = document.createElement("button");
    custom.type = "button";
    custom.textContent = "Custom instruction…";
    custom.addEventListener("click", function () {
        const form = document.createElement("div");
        form.className = "veyro-code-rewrite-custom";
        const input = document.createElement("textarea");
        input.rows = 3;
        input.placeholder = "For example: Convert this to async code";
        input.setAttribute("aria-label", "Custom rewrite instruction");
        const submit = document.createElement("button");
        submit.type = "button";
        submit.className = "veyro-code-dialog-primary";
        submit.textContent = "Preview rewrite";
        submit.addEventListener("click", function () {
            const instruction = input.value.trim();
            if (!instruction) {
                input.focus();
                return;
            }
            requestPreview(instruction);
        });
        form.append(input, submit);
        choices.replaceChildren(form);
        input.focus({ preventScroll: true });
    });
    choices.appendChild(custom);
    shell.dialog.append(heading, description, choices, status);
    shell.backdrop.addEventListener("click", shell.close);
    choices.querySelector("button")?.focus({ preventScroll: true });
}

function openCodeMoreMenu(block, anchor) {
    if (activeCodeMoreMenu?.anchor === anchor) {
        closeCodeMoreMenu({ restoreFocus: true });
        return;
    }
    closeCodeMoreMenu();
    closeCodePreferencesPopover();
    const state = getCodeState(block);
    const menu = document.createElement("div");
    menu.className = "veyro-code-more-menu";
    menu.setAttribute("role", "menu");
    menu.setAttribute("aria-label", "More code actions");
    const mobile = window.matchMedia("(max-width: 560px)").matches;
    if (mobile) {
        menu.append(
            createCodeMoreMenuItem("Edit", "fa-pen", function () { beginCodeEditing(block); }),
            createCodeMoreMenuItem("Expand", "fa-expand", function () { openCodeFullscreen(block, anchor); }),
        );
    }
    menu.append(
        createCodeMoreMenuItem(state?.edited ? "Download edited code" : "Download", "fa-download", function () {
            triggerCodeDownload(block);
        }),
        createCodeMoreMenuItem("Appearance", "fa-sliders", function () {
            openCodePreferencesPopover(block, anchor);
        }),
    );
    if (!mobile) {
        menu.append(
            createCodeMoreMenuItem("Rewrite…", "fa-wand-magic-sparkles", function () {
                openCodeRewriteDialog(block);
            }),
            createCodeMoreMenuItem("Reset view", "fa-rotate-left", function () { resetCodeView(block); }),
        );
    }
    if (state?.edited) {
        const divider = document.createElement("div");
        divider.className = "veyro-code-more-menu-divider";
        divider.setAttribute("role", "separator");
        menu.append(divider, createCodeMoreMenuItem("Revert to original", "fa-clock-rotate-left", function () {
            revertCodeToOriginal(block);
        }));
    }
    document.body.appendChild(menu);
    positionCodeMoreMenu(menu, anchor);
    anchor.setAttribute("aria-expanded", "true");
    function onPointerDown(event) {
        if (!menu.contains(event.target) && !anchor.contains(event.target)) closeCodeMoreMenu();
    }
    function onKeydown(event) {
        if (event.key === "Escape") {
            event.preventDefault();
            closeCodeMoreMenu({ restoreFocus: true });
        }
    }
    let positionFrame = 0;
    function onViewportChange() {
        if (positionFrame) return;
        positionFrame = window.requestAnimationFrame(function () {
            positionFrame = 0;
            if (activeCodeMoreMenu !== stateRecord) return;
            if (!menu.isConnected || !anchor.isConnected) {
                closeCodeMoreMenu();
                return;
            }
            positionCodeMoreMenu(menu, anchor);
        });
    }
    const stateRecord = {
        menu,
        anchor,
        close: function (restoreFocus) {
            document.removeEventListener("pointerdown", onPointerDown, true);
            document.removeEventListener("keydown", onKeydown);
            window.removeEventListener("resize", onViewportChange);
            window.removeEventListener("orientationchange", onViewportChange);
            window.visualViewport?.removeEventListener("resize", onViewportChange);
            window.visualViewport?.removeEventListener("scroll", onViewportChange);
            if (chat) chat.removeEventListener("scroll", onViewportChange);
            if (positionFrame) window.cancelAnimationFrame(positionFrame);
            menu.remove();
            anchor.setAttribute("aria-expanded", "false");
            if (restoreFocus && anchor.isConnected) anchor.focus({ preventScroll: true });
        },
    };
    activeCodeMoreMenu = stateRecord;
    document.addEventListener("pointerdown", onPointerDown, true);
    document.addEventListener("keydown", onKeydown);
    window.addEventListener("resize", onViewportChange);
    window.addEventListener("orientationchange", onViewportChange);
    window.visualViewport?.addEventListener("resize", onViewportChange, { passive: true });
    window.visualViewport?.addEventListener("scroll", onViewportChange, { passive: true });
    if (chat) chat.addEventListener("scroll", onViewportChange, { passive: true });
    menu.querySelector("button")?.focus({ preventScroll: true });
}

function closeCodePreferencesPopover(options = {}) {
    closeCodePreferenceListbox();
    if (!activeCodePreferencesPopover) return;
    const current = activeCodePreferencesPopover;
    activeCodePreferencesPopover = null;
    current.close(options.restoreFocus === true);
}

function closeCodePreferenceListbox(options = {}) {
    if (!activeCodePreferenceListbox) return;
    const current = activeCodePreferenceListbox;
    activeCodePreferenceListbox = null;
    current.close(options.restoreFocus === true);
}

function positionCodePreferenceListbox(listbox, button) {
    const rect = button.getBoundingClientRect();
    const viewport = getActionMenuViewport();
    const inset = 10;
    const gap = 5;
    const availableWidth = Math.max(1, viewport.right - viewport.left - inset * 2);
    const width = Math.min(
        Math.max(rect.width, 190),
        availableWidth,
    );
    listbox.style.width = `${Math.round(width)}px`;
    const desiredHeight = Math.min(listbox.scrollHeight, 240);
    const belowSpace = viewport.bottom - rect.bottom - inset - gap;
    const aboveSpace = rect.top - viewport.top - inset - gap;
    const opensBelow = belowSpace >= Math.min(desiredHeight, 160) || belowSpace >= aboveSpace;
    const availableHeight = Math.max(96, opensBelow ? belowSpace : aboveSpace);
    const maxHeight = Math.min(240, availableHeight);
    const left = Math.min(
        Math.max(viewport.left + inset, rect.left),
        Math.max(viewport.left + inset, viewport.right - width - inset),
    );
    const top = opensBelow
        ? rect.bottom + gap
        : Math.max(viewport.top + inset, rect.top - Math.min(desiredHeight, maxHeight) - gap);
    listbox.style.left = `${Math.round(left)}px`;
    listbox.style.top = `${Math.round(top)}px`;
    listbox.style.maxHeight = `${Math.round(maxHeight)}px`;
    listbox.dataset.placement = opensBelow ? "bottom" : "top";
}

function openCodePreferenceListbox(button) {
    if (activeCodePreferenceListbox?.button === button) {
        closeCodePreferenceListbox({ restoreFocus: true });
        return;
    }
    closeCodePreferenceListbox();
    const key = button.dataset.codePreference;
    const options = button._veyroCodePreferenceOptions || [];
    const listbox = document.createElement("div");
    listbox.id = button.getAttribute("aria-controls");
    listbox.className = "veyro-code-preference-listbox";
    listbox.setAttribute("role", "listbox");
    listbox.setAttribute("aria-label", button.getAttribute("aria-label"));
    let activeIndex = Math.max(0, options.findIndex(function (option) {
        return String(option[0]) === String(codePreferences[key]);
    }));
    const optionNodes = options.map(function (option, index) {
        const row = document.createElement("div");
        row.id = `${listbox.id}-option-${index}`;
        row.className = "veyro-code-preference-option";
        row.setAttribute("role", "option");
        row.setAttribute("aria-selected", String(index === activeIndex));
        row.dataset.value = String(option[0]);
        row.tabIndex = -1;
        const label = document.createElement("span");
        label.textContent = option[1];
        const check = document.createElement("i");
        check.className = "fa-solid fa-check";
        check.setAttribute("aria-hidden", "true");
        row.append(label, check);
        row.addEventListener("pointermove", function () { setActiveIndex(index); });
        row.addEventListener("click", function () { selectIndex(index); });
        listbox.appendChild(row);
        return row;
    });

    function setActiveIndex(index) {
        activeIndex = Math.max(0, Math.min(optionNodes.length - 1, index));
        optionNodes.forEach(function (option, optionIndex) {
            option.classList.toggle("is-active", optionIndex === activeIndex);
        });
        const activeOption = optionNodes[activeIndex];
        button.setAttribute("aria-activedescendant", activeOption.id);
        activeOption.scrollIntoView({ block: "nearest" });
    }
    function selectIndex(index) {
        const option = options[index];
        if (!option) return;
        const value = key === "tabSize" ? Number(option[0]) : option[0];
        updateCodePreferences({ [key]: value });
        closeCodePreferenceListbox({ restoreFocus: true });
    }
    function onPointerDown(event) {
        if (!listbox.contains(event.target) && !button.contains(event.target)) {
            closeCodePreferenceListbox();
        }
    }
    function onKeydown(event) {
        if (event.key === "ArrowDown" || event.key === "ArrowUp") {
            event.preventDefault();
            setActiveIndex(activeIndex + (event.key === "ArrowDown" ? 1 : -1));
        } else if (event.key === "Home" || event.key === "End") {
            event.preventDefault();
            setActiveIndex(event.key === "Home" ? 0 : optionNodes.length - 1);
        } else if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            selectIndex(activeIndex);
        } else if (event.key === "Escape") {
            event.preventDefault();
            event.stopPropagation();
            closeCodePreferenceListbox({ restoreFocus: true });
        } else if (event.key === "Tab") {
            closeCodePreferenceListbox();
        }
    }
    function onViewportChange() {
        closeCodePreferenceListbox();
    }
    const state = {
        listbox,
        button,
        close: function (restoreFocus) {
            document.removeEventListener("pointerdown", onPointerDown, true);
            document.removeEventListener("keydown", onKeydown);
            window.removeEventListener("resize", onViewportChange);
            window.removeEventListener("orientationchange", onViewportChange);
            listbox.remove();
            button.setAttribute("aria-expanded", "false");
            button.removeAttribute("aria-activedescendant");
            if (restoreFocus && button.isConnected) button.focus({ preventScroll: true });
        },
    };
    activeCodePreferenceListbox = state;
    document.body.appendChild(listbox);
    positionCodePreferenceListbox(listbox, button);
    button.setAttribute("aria-expanded", "true");
    optionNodes.forEach(function (option, index) {
        option.classList.toggle("is-selected", index === activeIndex);
        option.classList.toggle("is-active", index === activeIndex);
    });
    setActiveIndex(activeIndex);
    document.addEventListener("pointerdown", onPointerDown, true);
    document.addEventListener("keydown", onKeydown);
    window.addEventListener("resize", onViewportChange);
    window.addEventListener("orientationchange", onViewportChange);
}

function createCodePreferenceSelect(labelText, key, options) {
    codePreferenceListboxSequence += 1;
    const field = document.createElement("div");
    field.className = "veyro-code-preference-field";
    const label = document.createElement("span");
    label.id = `veyroCodePreferenceLabel${codePreferenceListboxSequence}`;
    label.textContent = labelText;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "veyro-code-preference-combobox";
    button.dataset.codePreference = key;
    button.setAttribute("role", "combobox");
    button.setAttribute("aria-haspopup", "listbox");
    button.setAttribute("aria-expanded", "false");
    button.setAttribute("aria-controls", `veyroCodePreferenceListbox${codePreferenceListboxSequence}`);
    const value = document.createElement("span");
    value.className = "veyro-code-preference-value";
    value.id = `veyroCodePreferenceValue${codePreferenceListboxSequence}`;
    button.setAttribute("aria-labelledby", `${label.id} ${value.id}`);
    button.setAttribute("aria-label", labelText);
    const icon = document.createElement("i");
    icon.className = "fa-solid fa-chevron-down";
    icon.setAttribute("aria-hidden", "true");
    button.append(value, icon);
    button._veyroCodePreferenceOptions = options;
    button._veyroSyncValue = function () {
        const selected = options.find(function (option) {
            return String(option[0]) === String(codePreferences[key]);
        }) || options[0];
        value.textContent = selected[1];
        button.dataset.value = String(selected[0]);
        if (activeCodePreferenceListbox?.button === button) {
            activeCodePreferenceListbox.listbox.querySelectorAll('[role="option"]').forEach(function (option) {
                const isSelected = option.dataset.value === String(selected[0]);
                option.classList.toggle("is-selected", isSelected);
                option.setAttribute("aria-selected", String(isSelected));
            });
        }
    };
    button.addEventListener("click", function () {
        openCodePreferenceListbox(button);
    });
    button.addEventListener("keydown", function (event) {
        if (
            ["ArrowDown", "ArrowUp", "Home", "End"].includes(event.key)
            && activeCodePreferenceListbox?.button !== button
        ) {
            event.preventDefault();
            event.stopPropagation();
            openCodePreferenceListbox(button);
        }
    });
    field.append(label, button);
    return field;
}

function createCodePreferenceGroup(titleText, controls) {
    const group = document.createElement("section");
    group.className = "veyro-code-preference-group";
    const title = document.createElement("h3");
    title.textContent = titleText;
    const fields = document.createElement("div");
    fields.className = "veyro-code-preferences-fields";
    fields.append(...controls);
    group.append(title, fields);
    return group;
}

function createCodePreferenceToggle(labelText, key) {
    const field = document.createElement("label");
    field.className = "veyro-code-preference-toggle";
    const template = document.getElementById("liquidToggleFieldTemplate");
    const toggle = template.content.firstElementChild.cloneNode(true);
    const input = toggle.querySelector("input");
    input.dataset.codePreference = key;
    input.addEventListener("change", function () {
        updateCodePreferences({ [key]: input.checked });
    });
    const label = document.createElement("span");
    label.textContent = labelText;
    field.append(toggle, label);
    return field;
}

function positionCodePreferencesPopover(popover, anchor) {
    const rect = anchor.getBoundingClientRect();
    const viewport = getActionMenuViewport();
    const bounds = popover.getBoundingClientRect();
    const inset = 12;
    const left = Math.min(
        Math.max(viewport.left + inset, rect.right - bounds.width),
        Math.max(viewport.left + inset, viewport.right - bounds.width - inset),
    );
    const below = rect.bottom + 8;
    const above = rect.top - bounds.height - 8;
    const top = below + bounds.height <= viewport.bottom - inset
        ? below
        : Math.max(viewport.top + inset, above);
    popover.style.left = `${Math.round(left)}px`;
    popover.style.top = `${Math.round(top)}px`;
}

function openCodePreferencesPopover(block, anchor) {
    if (activeCodePreferencesPopover?.anchor === anchor) {
        closeCodePreferencesPopover({ restoreFocus: true });
        return;
    }
    closeCodePreferencesPopover();
    closeCodeMoreMenu();
    const popover = document.createElement("div");
    popover.className = "veyro-code-preferences-popover";
    popover.setAttribute("role", "dialog");
    popover.setAttribute("aria-label", "Customize code appearance");
    const heading = document.createElement("div");
    heading.className = "veyro-code-preferences-heading";
    const title = document.createElement("strong");
    title.textContent = "Code appearance";
    const closeButton = createCodeToolButton("Close code appearance", "fa-xmark", "preferences-close", function () {
        closeCodePreferencesPopover({ restoreFocus: true });
    });
    heading.append(title, closeButton);

    const panelBody = document.createElement("div");
    panelBody.className = "veyro-code-preferences-body";
    const essentials = document.createElement("div");
    essentials.className = "veyro-code-preferences-fields";
    essentials.append(
        createCodePreferenceSelect("Font size", "fontSize", [
            ["small", "Small"], ["default", "Default"], ["large", "Large"],
        ]),
        createCodePreferenceSelect("Font", "fontFamily", [
            ["default", "Veyro Mono"], ["consolas", "Consolas"], ["system", "System Mono"],
        ]),
        createCodePreferenceSelect("Theme", "theme", [
            ["follow", "Follow Veyro theme"], ["dark", "Dark"], ["light", "Light"],
            ["high-contrast", "High Contrast"],
        ]),
    );
    const toggles = document.createElement("div");
    toggles.className = "veyro-code-preferences-toggles";
    toggles.append(
        createCodePreferenceToggle("Line numbers", "lineNumbers"),
        createCodePreferenceToggle("Wrap long lines", "wordWrap"),
    );
    const reset = document.createElement("button");
    reset.type = "button";
    reset.className = "veyro-code-preferences-reset";
    const resetIcon = document.createElement("i");
    resetIcon.className = "fa-solid fa-rotate-left";
    resetIcon.setAttribute("aria-hidden", "true");
    const resetLabel = document.createElement("span");
    resetLabel.textContent = "Reset appearance";
    reset.append(resetIcon, resetLabel);
    reset.addEventListener("click", function () {
        closeCodePreferenceListbox();
        resetCodePreferences();
    });
    panelBody.append(essentials, toggles, reset);
    panelBody.addEventListener("scroll", function () { closeCodePreferenceListbox(); }, { passive: true });
    popover.append(heading, panelBody);
    popover._veyroSync = function () {
        popover.querySelectorAll("[data-code-preference]").forEach(function (control) {
            const key = control.dataset.codePreference;
            if (control.type === "checkbox") control.checked = codePreferences[key] === true;
            else if (control._veyroSyncValue) control._veyroSyncValue();
        });
    };
    popover._veyroSync();
    document.body.appendChild(popover);
    positionCodePreferencesPopover(popover, anchor);
    const managesExpandedState = anchor.getAttribute("aria-haspopup") === "dialog";
    if (managesExpandedState) anchor.setAttribute("aria-expanded", "true");

    function onPointerDown(event) {
        const inListbox = activeCodePreferenceListbox?.listbox?.contains(event.target);
        if (!popover.contains(event.target) && !anchor.contains(event.target) && !inListbox) {
            closeCodePreferencesPopover();
        }
    }
    function onKeydown(event) {
        if (activeCodePreferenceListbox) return;
        if (event.key === "Escape") {
            event.preventDefault();
            closeCodePreferencesPopover({ restoreFocus: true });
        }
    }
    function onViewportChange() {
        closeCodePreferencesPopover();
    }
    const state = {
        popover,
        anchor,
        close: function (restoreFocus) {
            document.removeEventListener("pointerdown", onPointerDown, true);
            document.removeEventListener("keydown", onKeydown);
            window.removeEventListener("resize", onViewportChange);
            window.removeEventListener("orientationchange", onViewportChange);
            if (chat) chat.removeEventListener("scroll", onViewportChange);
            window.visualViewport?.removeEventListener("resize", onViewportChange);
            window.visualViewport?.removeEventListener("scroll", onViewportChange);
            popover.remove();
            if (managesExpandedState) anchor.setAttribute("aria-expanded", "false");
            if (restoreFocus && anchor.isConnected) anchor.focus();
        },
    };
    activeCodePreferencesPopover = state;
    document.addEventListener("pointerdown", onPointerDown, true);
    document.addEventListener("keydown", onKeydown);
    window.addEventListener("resize", onViewportChange);
    window.addEventListener("orientationchange", onViewportChange);
    if (chat) chat.addEventListener("scroll", onViewportChange, { passive: true });
    window.visualViewport?.addEventListener("resize", onViewportChange);
    window.visualViewport?.addEventListener("scroll", onViewportChange);
    window.requestAnimationFrame(function () {
        popover.querySelector("input, button")?.focus({ preventScroll: true });
    });
}

function closeCodeFullscreen() {
    if (!activeCodeFullscreen) return;
    activeCodeFullscreen.requestClose();
}

function openCodeFullscreen(block, trigger) {
    if (activeCodeFullscreen) return;
    closeCodePreferencesPopover();
    closeCodeMoreMenu();
    const codeState = getCodeState(block);
    if (!codeState) return;
    const sourceScroller = block.querySelector(":scope > .veyro-code-viewport > :is(pre, textarea)");
    const codeScrollPosition = {
        left: sourceScroller?.scrollLeft || 0,
        top: sourceScroller?.scrollTop || 0,
    };
    const layer = document.createElement("div");
    layer.className = "veyro-code-fullscreen";
    const backdrop = document.createElement("div");
    backdrop.className = "veyro-code-fullscreen-backdrop";
    backdrop.setAttribute("aria-hidden", "true");
    const viewer = document.createElement("section");
    viewer.className = "veyro-code-fullscreen-viewer";
    viewer.setAttribute("role", "dialog");
    viewer.setAttribute("aria-modal", "true");
    viewer.setAttribute("aria-label", `${codeState.language.label} code viewer`);
    const header = document.createElement("header");
    header.className = "veyro-code-fullscreen-header";
    const fullscreenBlock = document.createElement("div");
    fullscreenBlock.className = "veyro-code-block veyro-code-fullscreen-block";
    fullscreenBlock.dataset.veyroCodeBlock = "true";
    fullscreenBlock.dataset.language = codeState.language.id;
    fullscreenBlock.dataset.codeDownloadName = block.dataset.codeDownloadName;
    fullscreenBlock._veyroCodeState = codeState;
    fullscreenBlock._veyroRawCode = codeState.workingCode;
    codeState.instances.add(fullscreenBlock);
    fullscreenBlock._veyroRefreshHeader = function () {
        const actions = document.createElement("div");
        actions.className = "veyro-code-fullscreen-actions";
        if (codeState.editing) {
            actions.append(
                createCodeToolButton("Cancel editing", "fa-xmark", "fullscreen-cancel-edit", function () {
                    cancelCodeEditing(fullscreenBlock);
                }, { showLabel: true, label: "Cancel" }),
                createCodeToolButton("Save edited copy", "fa-check", "fullscreen-save-copy", function () {
                    saveCodeEditing(fullscreenBlock);
                }, { showLabel: true, label: "Save copy" }),
            );
        } else {
            const edit = createCodeToolButton("Edit code", "fa-pen", "fullscreen-edit", function () {
                beginCodeEditing(fullscreenBlock);
            }, { showLabel: true, label: "Edit" });
            const copy = createResponseCopyButton("Copy", function () { return currentCodeForBlock(fullscreenBlock); });
            copy.classList.add("veyro-code-copy-button");
            const download = createCodeToolButton("Download code", "fa-download", "fullscreen-download", function () {
                triggerCodeDownload(fullscreenBlock);
            }, { showLabel: true, label: "Download" });
            actions.append(edit, copy, download);
        }
        const close = createCodeToolButton("Close expanded code", "fa-xmark", "fullscreen-close", closeCodeFullscreen);
        actions.appendChild(close);
        header.replaceChildren(createCodeLanguageHeading(codeState), actions);
    };
    viewer.append(header, fullscreenBlock);
    layer.append(backdrop, viewer);

    const scrollX = window.scrollX;
    const scrollY = window.scrollY;
    const bodyStyle = {
        position: document.body.style.position,
        top: document.body.style.top,
        left: document.body.style.left,
        right: document.body.style.right,
        width: document.body.style.width,
        overflow: document.body.style.overflow,
    };
    document.body.appendChild(layer);
    document.documentElement.classList.add("veyro-code-fullscreen-open");
    document.body.classList.add("veyro-code-fullscreen-open");
    document.body.style.position = "fixed";
    document.body.style.top = `${-scrollY}px`;
    document.body.style.left = `${-scrollX}px`;
    document.body.style.right = "0";
    document.body.style.width = "100%";
    document.body.style.overflow = "hidden";
    renderCodeViewerSurface(fullscreenBlock);
    fullscreenBlock._veyroRefreshHeader();
    const fullscreenScroller = function () {
        return fullscreenBlock.querySelector(":scope > .veyro-code-viewport > :is(pre, textarea)");
    };
    window.requestAnimationFrame(function () {
        const scroller = fullscreenScroller();
        if (!scroller) return;
        scroller.scrollLeft = codeScrollPosition.left;
        scroller.scrollTop = codeScrollPosition.top;
    });

    function onKeydown(event) {
        if (activeResponseDialog?.dialog?.classList.contains("veyro-code-confirm-dialog")) return;
        if (event.key === "Escape") {
            event.preventDefault();
            event.stopImmediatePropagation();
            closeCodeFullscreen();
        } else {
            trapDialogFocus(viewer, event);
        }
    }
    function performClose() {
        const currentScroller = fullscreenScroller();
        const sourceCurrentScroller = block.querySelector(":scope > .veyro-code-viewport > :is(pre, textarea)");
        if (sourceCurrentScroller && currentScroller) {
            sourceCurrentScroller.scrollLeft = currentScroller.scrollLeft;
            sourceCurrentScroller.scrollTop = currentScroller.scrollTop;
        }
        codeState.instances.delete(fullscreenBlock);
        document.removeEventListener("keydown", onKeydown);
        layer.remove();
        document.documentElement.classList.remove("veyro-code-fullscreen-open");
        document.body.classList.remove("veyro-code-fullscreen-open");
        Object.assign(document.body.style, bodyStyle);
        window.scrollTo(scrollX, scrollY);
        if (activeCodeFullscreen === fullscreenState) activeCodeFullscreen = null;
        if (trigger?.isConnected) trigger.focus({ preventScroll: true });
    }
    const fullscreenState = {
        close: performClose,
        requestClose: function () {
            if (codeState.editing) {
                cancelCodeEditing(fullscreenBlock, performClose);
            } else {
                performClose();
            }
        },
    };
    activeCodeFullscreen = fullscreenState;
    document.addEventListener("keydown", onKeydown);
    backdrop.addEventListener("click", closeCodeFullscreen);
    header.querySelector(".veyro-code-fullscreen-close-button")?.focus({ preventScroll: true });
}

function createCodeViewerBlock(codeLines, language) {
    const rawCode = codeLines.join("\n");
    const languageInfo = formatCodeLanguage(language);
    codeBlockSequence += 1;
    const state = {
        originalCode: rawCode,
        workingCode: rawCode,
        draftCode: rawCode,
        language: languageInfo,
        edited: false,
        editing: false,
        instances: new Set(),
    };
    const wrapper = document.createElement("div");
    wrapper.className = "veyro-code-block";
    wrapper.dataset.veyroCodeBlock = "true";
    wrapper.dataset.codeViewerId = String(codeBlockSequence);
    wrapper.dataset.language = languageInfo.id;
    wrapper._veyroCodeState = state;
    wrapper._veyroRawCode = rawCode;
    wrapper.dataset.codeDownloadName = `veyro-code${codeBlockSequence > 1 ? `-${codeBlockSequence}` : ""}.${languageInfo.extension}`;
    state.instances.add(wrapper);

    const header = document.createElement("div");
    header.className = "veyro-code-block-header";
    wrapper.appendChild(header);
    wrapper._veyroRefreshHeader = function () { renderCodeViewerHeader(wrapper); };
    renderCodeViewerSurface(wrapper);
    wrapper._veyroRefreshHeader();
    return wrapper;
}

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

function createResponseIcon(name, options = {}) {
    const key = String(name || "").trim().toLowerCase();
    const definition = RESPONSE_ICON_REGISTRY[key] || RESPONSE_ICON_REGISTRY.info;
    const wrapper = document.createElement("span");
    wrapper.className = "veyro-response-icon";
    wrapper.dataset.icon = RESPONSE_ICON_REGISTRY[key] ? key : "info";
    const icon = document.createElement("i");
    icon.className = definition.className;
    icon.setAttribute("aria-hidden", "true");
    wrapper.appendChild(icon);
    if (options.decorative !== true) {
        const label = document.createElement("span");
        label.className = "veyro-sr-only";
        label.textContent = `${definition.label}: `;
        wrapper.appendChild(label);
    } else {
        wrapper.setAttribute("aria-hidden", "true");
    }
    return wrapper;
}

function createResponseCallout(type, title, markdown) {
    const variant = CALLOUT_TYPES.has(String(type || "").toLowerCase())
        ? String(type).toLowerCase()
        : "note";
    const callout = document.createElement("aside");
    callout.className = `veyro-callout veyro-callout-${variant}`;
    callout.dataset.callout = variant;
    const icon = createResponseIcon(variant, { decorative: true });
    const content = document.createElement("div");
    content.className = "veyro-callout-content";
    const heading = document.createElement("strong");
    heading.className = "veyro-callout-title";
    heading.textContent = String(title || RESPONSE_ICON_REGISTRY[variant]?.label || "Note").trim();
    content.appendChild(heading);
    const body = document.createElement("div");
    body.className = "veyro-callout-body";
    renderAssistantMarkdown(body, String(markdown || ""));
    content.appendChild(body);
    callout.append(icon, content);
    return callout;
}

function readMarkdownCallout(lines, startIndex) {
    const first = String(lines[startIndex] || "").match(/^>\s*\[!([A-Za-z]+)\]\s*(.*)$/);
    if (!first) return null;
    const type = first[1].toLowerCase();
    if (!CALLOUT_TYPES.has(type)) return null;
    const bodyLines = [];
    let nextIndex = startIndex + 1;
    while (nextIndex < lines.length) {
        const quoted = String(lines[nextIndex]).match(/^>\s?(.*)$/);
        if (!quoted) break;
        bodyLines.push(quoted[1]);
        nextIndex += 1;
    }
    return {
        element: createResponseCallout(type, first[2], bodyLines.join("\n")),
        nextIndex,
        sourceLines: lines.slice(startIndex, nextIndex),
    };
}

const MATHML_NAMESPACE = "http://www.w3.org/1998/Math/MathML";
const MATH_SYMBOLS = Object.freeze({
    alpha: "α", beta: "β", gamma: "γ", delta: "δ", epsilon: "ε", theta: "θ",
    lambda: "λ", mu: "μ", pi: "π", rho: "ρ", sigma: "σ", phi: "φ", omega: "ω",
    Gamma: "Γ", Delta: "Δ", Theta: "Θ", Lambda: "Λ", Pi: "Π", Sigma: "Σ", Phi: "Φ", Omega: "Ω",
    sum: "∑", prod: "∏", int: "∫", oint: "∮", infty: "∞", partial: "∂", nabla: "∇",
    times: "×", cdot: "·", div: "÷", pm: "±", mp: "∓", le: "≤", ge: "≥", ne: "≠",
    approx: "≈", equiv: "≡", to: "→", leftarrow: "←", Rightarrow: "⇒", Leftrightarrow: "⇔",
    forall: "∀", exists: "∃", in: "∈", notin: "∉", subset: "⊂", supset: "⊃", cup: "∪", cap: "∩",
});

function createMathMlElement(tagName, text = null) {
    const element = document.createElementNS(MATHML_NAMESPACE, tagName);
    if (text !== null) element.textContent = text;
    return element;
}

function readMathGroup(source, state) {
    while (/\s/.test(source[state.index] || "")) state.index += 1;
    if (source[state.index] !== "{") return parseMathAtom(source, state);
    state.index += 1;
    const group = parseMathSequence(source, state, "}");
    if (source[state.index] === "}") state.index += 1;
    return group;
}

function parseMathAtom(source, state) {
    if (state.index >= source.length) return createMathMlElement("mrow");
    if (source[state.index] === "{") return readMathGroup(source, state);
    if (source[state.index] === "\\") {
        state.index += 1;
        const commandMatch = source.slice(state.index).match(/^[A-Za-z]+/);
        const command = commandMatch ? commandMatch[0] : source[state.index] || "";
        state.index += command.length || 1;
        if (command === "frac") {
            const fraction = createMathMlElement("mfrac");
            fraction.append(readMathGroup(source, state), readMathGroup(source, state));
            return fraction;
        }
        if (command === "sqrt") {
            const root = createMathMlElement("msqrt");
            root.appendChild(readMathGroup(source, state));
            return root;
        }
        if (["text", "mathrm", "mathbf", "mathit"].includes(command)) {
            const content = readMathGroup(source, state);
            const style = createMathMlElement("mstyle");
            if (command === "mathbf") style.setAttribute("mathvariant", "bold");
            if (command === "mathit") style.setAttribute("mathvariant", "italic");
            if (["text", "mathrm"].includes(command)) style.setAttribute("mathvariant", "normal");
            style.appendChild(content);
            return style;
        }
        if (["left", "right"].includes(command)) return parseMathAtom(source, state);
        if (MATH_SYMBOLS[command]) {
            return createMathMlElement(/[A-Za-z]/.test(MATH_SYMBOLS[command]) ? "mi" : "mo", MATH_SYMBOLS[command]);
        }
        return createMathMlElement("mtext", `\\${command}`);
    }
    const character = source[state.index];
    if (/\d/.test(character)) {
        const match = source.slice(state.index).match(/^\d+(?:\.\d+)?/)[0];
        state.index += match.length;
        return createMathMlElement("mn", match);
    }
    if (/[A-Za-z]/.test(character)) {
        state.index += 1;
        return createMathMlElement("mi", character);
    }
    state.index += 1;
    if (/[,;:]/.test(character)) return createMathMlElement("mo", character);
    return createMathMlElement("mo", character);
}

function parseMathSequence(source, state = { index: 0 }, stopCharacter = null) {
    const row = createMathMlElement("mrow");
    while (state.index < source.length && source[state.index] !== stopCharacter) {
        if (/\s/.test(source[state.index])) {
            state.index += 1;
            if (row.lastChild?.tagName !== "mspace") {
                const space = createMathMlElement("mspace");
                space.setAttribute("width", "0.25em");
                row.appendChild(space);
            }
            continue;
        }
        if (["^", "_"].includes(source[state.index]) && row.lastChild) {
            const operator = source[state.index++];
            const script = readMathGroup(source, state);
            const base = row.lastChild;
            row.removeChild(base);
            if ((operator === "_" && base.tagName === "msup") || (operator === "^" && base.tagName === "msub")) {
                const combined = createMathMlElement("msubsup");
                const baseNode = base.children[0];
                const existingScript = base.children[1];
                combined.appendChild(baseNode);
                combined.appendChild(operator === "_" ? script : existingScript);
                combined.appendChild(operator === "^" ? script : existingScript);
                row.appendChild(combined);
            } else {
                const scripted = createMathMlElement(operator === "^" ? "msup" : "msub");
                scripted.append(base, script);
                row.appendChild(scripted);
            }
            continue;
        }
        row.appendChild(parseMathAtom(source, state));
    }
    return row;
}

function createMathMatrix(source) {
    const matrix = String(source).match(/^\\begin\{(p|b|B|v|V)?matrix\}([\s\S]*)\\end\{\1?matrix\}$/);
    if (!matrix) return null;
    const table = createMathMlElement("mtable");
    matrix[2].split(/\\\\/).forEach(function (rowSource) {
        const row = createMathMlElement("mtr");
        rowSource.split("&").forEach(function (cellSource) {
            const cell = createMathMlElement("mtd");
            cell.appendChild(parseMathSequence(cellSource.trim()));
            row.appendChild(cell);
        });
        table.appendChild(row);
    });
    const delimiters = { p: ["(", ")"], b: ["[", "]"], B: ["{", "}"], v: ["|", "|"], V: ["‖", "‖"] };
    if (!matrix[1]) return table;
    const fenced = createMathMlElement("mrow");
    fenced.append(createMathMlElement("mo", delimiters[matrix[1]][0]), table, createMathMlElement("mo", delimiters[matrix[1]][1]));
    return fenced;
}

function createMathExpression(source, display) {
    const math = createMathMlElement("math");
    math.classList.add("veyro-math-expression");
    math.setAttribute("display", display ? "block" : "inline");
    const matrix = createMathMatrix(source);
    if (matrix) {
        math.appendChild(matrix);
    } else if (display && source.includes("\\\\")) {
        const table = createMathMlElement("mtable");
        source.split(/\\\\/).forEach(function (line) {
            const row = createMathMlElement("mtr");
            const cell = createMathMlElement("mtd");
            cell.appendChild(parseMathSequence(line.trim()));
            row.appendChild(cell);
            table.appendChild(row);
        });
        math.appendChild(table);
    } else {
        math.appendChild(parseMathSequence(source));
    }
    return math;
}

function createResponseMath(source, display = true) {
    const raw = String(source || "").trim();
    const figure = document.createElement(display ? "figure" : "span");
    figure.className = display ? "veyro-math-block" : "veyro-math-inline";
    figure.dataset.mathSource = raw;
    figure.setAttribute("role", "math");
    figure.setAttribute("aria-label", `Mathematical expression: ${raw}`);
    figure.appendChild(createMathExpression(raw, display));
    if (display) {
        const caption = document.createElement("figcaption");
        caption.className = "veyro-sr-only";
        caption.textContent = `LaTeX source: ${raw}`;
        figure.appendChild(caption);
    }
    return figure;
}

function diagramNodeLabel(value) {
    return String(value || "")
        .replace(/^[A-Za-z0-9_-]+\s*(?:\[|\(|\{)\s*/, "")
        .replace(/\s*(?:\]|\)|\})\s*$/, "")
        .replace(/^['\"]|['\"]$/g, "")
        .trim();
}

function parseSafeDiagram(source) {
    const lines = String(source || "").replace(/\r\n?/g, "\n").split("\n")
        .map(function (line) { return line.trim(); })
        .filter(Boolean)
        .filter(function (line) { return !/^(?:flowchart|graph)\s+(?:TD|TB|LR|RL|BT)\s*$/i.test(line); });
    if (!lines.length || lines.length > 24) return null;
    const steps = [];
    lines.forEach(function (line) {
        const pieces = line.split(/\s*(?:-->|==>|->|→)\s*/).map(diagramNodeLabel).filter(Boolean);
        pieces.forEach(function (piece) {
            if (!steps.length || steps[steps.length - 1] !== piece) steps.push(piece);
        });
    });
    if (steps.length < 2 || steps.length > 25) return null;
    if (steps.some(function (label) { return label.length > 120 || /<|>|javascript:|%%\{/i.test(label); })) return null;
    return steps;
}

function createResponseDiagram(source) {
    const raw = String(source || "").trim();
    const steps = parseSafeDiagram(raw);
    if (!steps) return null;
    const figure = document.createElement("figure");
    figure.className = "veyro-diagram";
    figure.setAttribute("role", "group");
    figure.setAttribute("aria-label", `Flow diagram: ${steps.join(" then ")}`);
    const flow = document.createElement("div");
    flow.className = "veyro-diagram-flow";
    steps.forEach(function (label, index) {
        const node = document.createElement("div");
        node.className = "veyro-diagram-node";
        node.textContent = label;
        flow.appendChild(node);
        if (index < steps.length - 1) {
            const arrow = document.createElement("span");
            arrow.className = "veyro-diagram-arrow";
            arrow.setAttribute("aria-hidden", "true");
            arrow.textContent = "→";
            flow.appendChild(arrow);
        }
    });
    const caption = document.createElement("figcaption");
    caption.appendChild(createResponseCopyButton("Copy diagram", function () { return raw; }));
    figure.append(flow, caption);
    return figure;
}

function normaliseChartData(candidate) {
    if (!candidate || typeof candidate !== "object" || Array.isArray(candidate)) return null;
    const type = candidate.type === "chart" ? candidate.chart_type || "bar" : candidate.type || "bar";
    if (!CHART_TYPES.has(type)) return null;
    const labels = candidate.labels;
    const series = candidate.series ?? [{ name: "", values: candidate.values }];
    if (!Array.isArray(labels) || !labels.length || labels.length > 24
        || labels.some(label => typeof label !== "string" || !label.trim() || label.length > 80)
        || !Array.isArray(series) || !series.length || series.length > 4
        || series.some(entry => !entry || typeof entry.name !== "string" || entry.name.length > 80
            || (series.length > 1 && !entry.name.trim()) || !Array.isArray(entry.values)
            || labels.length !== entry.values.length
            || entry.values.some(value => !Number.isFinite(value) || Math.abs(value) > 1e15))) return null;
    const values = series[0].values;
    if (["pie", "doughnut"].includes(type)
        && (series.length !== 1 || Math.min(...values) < 0 || !values.some(value => value > 0))) return null;
    if (candidate.data_kind !== undefined && !["illustrative", "factual"].includes(candidate.data_kind)) return null;
    if (type === 'scatter' && (!Array.isArray(candidate.x_values) || candidate.x_values.length !== labels.length
        || candidate.x_values.some(n => !Number.isFinite(n) || Math.abs(n) > 1e15))) return null;
    return {
        type,
        title: typeof candidate.title === "string" ? candidate.title.slice(0, 120) : "Data chart",
        unit: typeof candidate.unit === "string" ? candidate.unit.slice(0, 32) : "",
        labels, values, series,
        xValues: candidate.x_values,
        xUnit: typeof candidate.x_unit === 'string' ? candidate.x_unit.slice(0, 32) : '',
        illustrative: candidate.data_kind === "illustrative",
    };
}

function chartColor(index) {
    const palette = ["var(--accent-color)", "#168779", "#c36727", "#5779b5", "#b35b67", "#758448"];
    return palette[index % palette.length];
}

function drawResponsePlot(canvas) {
    const chart = responseChartData.get(canvas);
    const context = canvas.getContext("2d");
    if (!chart || !context) return;
    const computed = getComputedStyle(document.documentElement);
    const resolveColor = color => color.startsWith("var(")
        ? (computed.getPropertyValue(color.slice(4, -1)).trim() || "#4f8cff") : color;
    const width = canvas.width;
    const height = canvas.height;
    context.clearRect(0, 0, width, height);
    if (chart.type === "pie" || chart.type === "doughnut") {
        const radius = height / 2 - 6;
        const total = chart.values.reduce((sum, value) => sum + value, 0);
        let start = -Math.PI / 2;
        chart.values.forEach(function (value, index) {
            const end = start + Math.PI * 2 * value / total;
            context.fillStyle = resolveColor(chartColor(index));
            context.beginPath();
            context.moveTo(width / 2, height / 2);
            context.arc(width / 2, height / 2, radius, start, end);
            context.fill();
            start = end;
        });
        if (chart.type === "doughnut") {
            context.globalCompositeOperation = "destination-out";
            context.beginPath();
            context.arc(width / 2, height / 2, radius * .56, 0, Math.PI * 2);
            context.fill();
            context.globalCompositeOperation = "source-over";
        }
        return;
    }
    const allValues = chart.series.flatMap(entry => entry.values);
    const min = Math.min(0, ...allValues);
    const max = Math.max(0, ...allValues);
    const left = 106;
    const right = width - 24;
    const top = 26;
    const bottom = height - 28;
    const scale = value => bottom - (value - min) * (bottom - top) / (max - min || 1);
    const step = (right - left) / chart.labels.length;
    const format = new Intl.NumberFormat(undefined, { notation: "compact", maximumFractionDigits: 3 });
    context.font = "22px sans-serif";
    context.textAlign = "right";
    context.textBaseline = "middle";
    for (const value of new Set([min, 0, max])) {
        const y = scale(value);
        context.fillStyle = resolveColor("var(--surface-muted)");
        context.fillText(format.format(value), left - 8, y, left - 12);
        context.strokeStyle = resolveColor("var(--surface-divider)");
        context.lineWidth = 1;
        context.beginPath();
        context.moveTo(left, y);
        context.lineTo(right, y);
        context.stroke();
    }
    chart.series.forEach(function (entry, seriesIndex) {
        context.fillStyle = context.strokeStyle = resolveColor(chartColor(seriesIndex));
        context.lineWidth = 4;
        if (chart.type === "line" || chart.type === 'scatter') {
            const xScale = index => chart.type === 'scatter'
                ? left + (chart.xValues[index] - Math.min(...chart.xValues)) * (right - left) / (Math.max(...chart.xValues) - Math.min(...chart.xValues) || 1)
                : left + (index + .5) * step;
            context.beginPath();
            entry.values.forEach((value, index) => {
                const x = xScale(index);
                if (index === 0) context.moveTo(x, scale(value));
                else context.lineTo(x, scale(value));
            });
            if (chart.type === 'line') context.stroke();
            entry.values.forEach((value, index) => {
                context.beginPath();
                context.arc(xScale(index), scale(value), 5, 0, Math.PI * 2);
                context.fill();
            });
        } else {
            const barWidth = step * .76 / chart.series.length;
            entry.values.forEach((value, index) => {
                const x = left + (index + .12) * step + seriesIndex * barWidth;
                const y = scale(value);
                context.fillRect(x, Math.min(y, scale(0)), Math.max(1, barWidth - 2), Math.abs(y - scale(0)));
            });
        }
    });
}

window.addEventListener("veyro:appearance-changed", function () {
    document.querySelectorAll(".veyro-data-plot").forEach(drawResponsePlot);
});

function createResponseChart(candidate) {
    const chart = normaliseChartData(candidate);
    if (!chart) return null;
    const figure = document.createElement("figure");
    figure.className = `veyro-chart veyro-chart-${chart.type}`;
    figure.dataset.chartType = chart.type;
    const title = document.createElement("figcaption");
    title.className = "veyro-chart-title";
    title.textContent = chart.title + (chart.illustrative ? " · Illustrative data" : "");
    const visual = document.createElement("div");
    visual.className = "veyro-chart-visual";
    const maximum = Math.max(...chart.values.map(Math.abs), 1);
    const simpleBars = chart.series.length === 1 && ["bar", "progress"].includes(chart.type)
        && chart.values.every(value => value >= 0);
    if (simpleBars) chart.labels.forEach(function (label, index) {
        const row = document.createElement("div");
        row.className = "veyro-chart-row";
        const labelNode = document.createElement("span");
        labelNode.className = "veyro-chart-label";
        labelNode.textContent = label;
        const track = document.createElement("span");
        track.className = "veyro-chart-track";
        const fill = document.createElement("span");
        fill.className = "veyro-chart-fill";
        fill.style.setProperty("--veyro-chart-value", `${Math.max(0, Math.min(100, Math.abs(chart.values[index]) / maximum * 100))}%`);
        track.appendChild(fill);
        const value = document.createElement("span");
        value.className = "veyro-chart-value";
        value.textContent = `${chart.values[index]}${chart.unit ? ` ${chart.unit}` : ""}`;
        row.append(labelNode, track, value);
        visual.appendChild(row);
    });
    if (!simpleBars) {
        const canvas = document.createElement("canvas");
        canvas.className = "veyro-data-plot";
        canvas.width = 760;
        canvas.height = 320;
        canvas.setAttribute("aria-hidden", "true");
        responseChartData.set(canvas, chart);
        drawResponsePlot(canvas);
        visual.appendChild(canvas);
        const distribution = ["pie", "doughnut"].includes(chart.type);
        const key = distribution ? chart.labels : chart.series.map(entry => entry.name);
        if (distribution || key.length > 1) {
            const legend = document.createElement("ul");
            legend.className = "veyro-chart-legend";
            legend.setAttribute("aria-label", "Chart legend");
            key.forEach((label, index) => {
                const item = document.createElement("li");
                const swatch = document.createElement("span");
                swatch.setAttribute("aria-hidden", "true");
                swatch.style.backgroundColor = chartColor(index);
                item.append(swatch, document.createTextNode(distribution
                    ? `${label} · ${chart.values[index]}${chart.unit ? " " + chart.unit : ""}` : label));
                legend.appendChild(item);
            });
            figure.append(title, visual, legend);
        }
    }
    const table = document.createElement("table");
    table.className = simpleBars ? "veyro-chart-data veyro-sr-only" : "veyro-chart-data";
    const caption = document.createElement("caption");
    caption.textContent = `${chart.title} data`;
    const head = table.createTHead().insertRow();
    for (const label of ["Label", ...chart.series.map(entry => entry.name || "Value")]) {
        const cell = document.createElement("th");
        cell.scope = "col";
        cell.textContent = label;
        head.appendChild(cell);
    }
    const body = document.createElement("tbody");
    chart.labels.forEach(function (label, index) {
        const row = document.createElement("tr");
        const heading = document.createElement("th");
        heading.scope = "row";
        heading.textContent = chart.type === 'scatter' ? `${label} (x = ${chart.xValues[index]} ${chart.xUnit})` : label;
        row.appendChild(heading);
        chart.series.forEach(entry => {
            const value = document.createElement("td");
            value.textContent = `${entry.values[index]}${chart.unit ? ` ${chart.unit}` : ""}`;
            row.appendChild(value);
        });
        body.appendChild(row);
    });
    table.append(caption, body);
    if (!title.isConnected && title.parentElement !== figure) figure.append(title, visual);
    if (simpleBars) figure.appendChild(table);
    else {
        const details = document.createElement("details");
        const summary = document.createElement("summary");
        summary.textContent = "View chart data";
        details.append(summary, table);
        figure.appendChild(details);
    }
    return figure;
}

function createResponseDetails(summary, markdown) {
    const details = document.createElement("details");
    details.className = "veyro-response-details";
    const heading = document.createElement("summary");
    appendInlineMarkdown(heading, String(summary || "More details"));
    const content = document.createElement("div");
    content.className = "veyro-response-details-content";
    renderAssistantMarkdown(content, String(markdown || ""));
    details.append(heading, content);
    return details;
}

function responseChoiceKey(conversationId, messageId) {
    return `veyro.response-choice.${conversationId}.${messageId}`;
}

function markResponseChoice(conversationId, selection) {
    if (Number(activeConversationId) !== Number(conversationId)
        || !isPersistedDatabaseId(selection?.message_id) || !Array.isArray(selection.choice_ids)) return;
    const form = chat?.querySelector(`[data-message-id="${Number(selection.message_id)}"] .veyro-response-options`);
    if (!form) return;
    form.querySelectorAll("input").forEach(control => {
        if (control.type === 'checkbox' || control.type === 'radio') control.checked = selection.choice_ids.includes(control.value);
    });
    if (selection.values && typeof selection.values === 'object') {
        form.querySelectorAll('input,select').forEach(control => {
            const value = selection.values[control.name];
            if (value === undefined) return;
            if (control.type === 'checkbox') control.checked = value === true;
            else if (control.multiple && Array.isArray(value)) Array.from(control.options).forEach(option => { option.selected = value.includes(option.value); });
            else control.value = String(value);
        });
    }
    const custom = form.querySelector('[name=custom_text]');
    if (custom && typeof selection.custom_text === 'string') custom.value = selection.custom_text;
    form.dataset.submitted = "true";
    form.querySelector("fieldset").disabled = true;
    form.querySelector("button").hidden = true;
    form.querySelector("[role='status']").textContent = "Selection submitted";
    try { localStorage.removeItem(responseChoiceKey(conversationId, selection.message_id)); } catch (_error) {}
}

function createResponseOptions(value, message) {
    if (!message || !isPersistedDatabaseId(message.dataset.messageId)
        || !isPersistedDatabaseId(message.dataset.conversationId) || !["single", "multiple"].includes(value.mode)
        || typeof value.title !== "string" || !value.title.trim() || value.title.length > 140
        || !Array.isArray(value.options) || value.options.length < 2 || value.options.length > 12) return null;
    const options = value.options;
    if (options.some(option => !option || typeof option.id !== "string" || !RESPONSE_OPTION_ID.test(option.id)
        || typeof option.label !== "string" || !option.label.trim() || option.label.length > 90
        || (option.description && (typeof option.description !== "string" || option.description.length > 240))
        || (option.icon && !Object.hasOwn(RESPONSE_ICON_REGISTRY, option.icon)))
        || new Set(options.map(option => option.id)).size !== options.length) return null;

    const messageId = Number(message.dataset.messageId);
    const conversationId = Number(message.dataset.conversationId);
    const key = responseChoiceKey(conversationId, messageId);
    let saved = [];
    try {
        const parsed = JSON.parse(localStorage.getItem(key) || "[]");
        if (Array.isArray(parsed)) saved = value.mode === "single" ? parsed.slice(0, 1) : parsed;
    } catch (_error) {}
    const form = document.createElement("form");
    form.className = "veyro-response-options";
    const group = document.createElement("fieldset");
    const title = document.createElement("legend");
    title.textContent = value.title;
    const cards = document.createElement("div");
    cards.className = "veyro-response-option-grid";
    const action = document.createElement("button");
    action.type = "submit";
    action.textContent = ['Next', 'Continue', 'Submit'].includes(value.submit_label) ? value.submit_label : "Continue";
    const status = document.createElement("span");
    status.className = "veyro-response-option-status";
    status.setAttribute("role", "status");
    options.forEach(option => {
        const card = document.createElement("label");
        const control = document.createElement("input");
        control.type = value.mode === "single" ? "radio" : "checkbox";
        control.name = `assistant-choice-${messageId}`;
        control.value = option.id;
        control.checked = saved.includes(option.id);
        card.appendChild(control);
        if (option.icon) card.appendChild(createResponseIcon(option.icon, { decorative: true }));
        if (typeof option.attachment_id === 'string' && /^[A-Za-z0-9_-]{12,96}$/.test(option.attachment_id)) {
            const picture = document.createElement('img');
            picture.src = `/message-attachments/${option.attachment_id}`; picture.alt = option.label; picture.loading = 'lazy';
            picture.addEventListener('error', () => picture.replaceWith(document.createTextNode('Image unavailable.')), {once:true});
            card.append(picture);
        }
        const label = document.createElement("strong");
        label.textContent = option.label;
        card.appendChild(label);
        if (option.description) {
            const description = document.createElement("small");
            description.textContent = option.description;
            card.appendChild(description);
        }
        cards.appendChild(card);
    });
    group.append(title, cards);
    let customInput = null;
    if (value.custom_input === true) {
        const label = document.createElement('label'); label.className = 'veyro-response-custom'; label.textContent = 'Your own answer (optional)';
        customInput = document.createElement('input'); customInput.name = 'custom_text'; customInput.type = 'text'; customInput.maxLength = 500;
        label.append(customInput); group.append(label);
        customInput.addEventListener('input', () => { action.disabled = !selected().length && !customInput.value.trim(); });
    }
    form.append(group, action, status);
    const selected = () => Array.from(cards.querySelectorAll("input:checked"), control => control.value);
    action.disabled = !selected().length;
    form.addEventListener("change", function () {
        const ids = selected();
        action.disabled = !ids.length && !customInput?.value.trim();
        status.textContent = "";
        try { localStorage.setItem(key, JSON.stringify(ids)); } catch (_error) {}
    });
    form.addEventListener("submit", async function (event) {
        event.preventDefault();
        if (group.disabled || form.dataset.submitted || Number(activeConversationId) !== conversationId) return;
        const ids = selected();
        const custom = customInput?.value.trim() || '';
        if ((!ids.length && !custom) || (value.mode === "single" && ids.length > 1)) return;
        if (askInFlight || isMediaComposerMode() || input.value.trim() || composerAttachments.length || composerSelectedContext || editResendMode) {
            status.textContent = "Finish or clear the current draft before continuing.";
            return;
        }
        group.disabled = action.disabled = true;
        status.textContent = "Submitting selection…";
        const labels = options.filter(option => ids.includes(option.id)).map(option => option.label);
        try {
            await sendMessage({
                message: `My selection: ${labels.join(", ")}${custom ? '; ' + custom : ''}`,
                suppressAttachments: true,
                optionSelection: { message_id: messageId, option_ids: ids, ...(custom ? {custom_text: custom} : {}) },
            });
        } finally {
            if (!form.dataset.submitted) {
                group.disabled = action.disabled = false;
                status.textContent = "Selection could not be confirmed. Reopen the conversation before retrying.";
            }
        }
    });
    return form;
}

function createResponseVisual(value) {
    if (typeof value.caption !== "string" || value.caption.length > 220) return null;
    const figure = document.createElement("figure");
    figure.className = "veyro-response-visual";
    if (value.kind === "icon" && value.caption && Object.hasOwn(RESPONSE_ICON_REGISTRY, value.icon)) {
        figure.appendChild(createResponseIcon(value.icon, { decorative: true }));
    } else if (value.kind === "image" && typeof value.attachment_id === "string"
        && /^[A-Za-z0-9_-]{12,96}$/.test(value.attachment_id)
        && typeof value.alt === "string" && value.alt.trim() && value.alt.length <= 220) {
        const image = document.createElement("img");
        image.alt = value.alt;
        image.loading = "lazy";
        image.addEventListener("error", function () {
            image.replaceWith(document.createTextNode(`Image unavailable. ${image.alt}`));
        }, { once: true });
        image.src = `/message-attachments/${value.attachment_id}`;
        figure.appendChild(image);
        if (typeof value.source_url === 'string' && value.source_url.length <= 2048) {
            try {
                const source = new URL(value.source_url);
                if (source.protocol === 'https:' && !source.username && !source.password) {
                    const credit = document.createElement('a'); credit.href = source.href;
                    credit.textContent = `Reference source · ${source.hostname}`;
                    credit.target = '_blank'; credit.rel = 'noopener noreferrer'; figure.append(credit);
                }
            } catch (_error) {}
        }
    } else return null;
    if (value.caption) {
        const caption = document.createElement("figcaption");
        caption.textContent = value.caption;
        figure.appendChild(caption);
    }
    return figure;
}

function createStructuredResponseComponent(value, message) {
    if (!value || typeof value !== "object" || Array.isArray(value)) return null;
    if (value.version !== RICH_RESPONSE_SCHEMA_VERSION) return null;
    const type = String(value.type || "").toLowerCase();
    if (["calculator", "form", "preview", "table", "diagram"].includes(type)) return window.VeyroResponseTools?.render(value, message) || null;
    if (type === "options") return createResponseOptions(value, message);
    if (type === "visual") return createResponseVisual(value);
    if (type === "callout") {
        return createResponseCallout(value.variant, value.title, value.body);
    }
    if (type === "chart") return createResponseChart(value);
    if (type === "details") return createResponseDetails(value.summary, value.body);
    if (["checklist", "steps", "timeline"].includes(type) && Array.isArray(value.items) && value.items.length <= 30) {
        const section = document.createElement("section");
        section.className = `veyro-structured-list veyro-structured-${type}`;
        if (value.title) {
            const title = document.createElement("h3");
            title.textContent = String(value.title).slice(0, 120);
            section.appendChild(title);
        }
        const list = document.createElement(type === "checklist" ? "ul" : "ol");
        value.items.forEach(function (item) {
            const candidate = typeof item === "string" ? { text: item } : item;
            if (!candidate || typeof candidate !== "object") return;
            const entry = document.createElement("li");
            if (type === "checklist") {
                const checkbox = document.createElement("input");
                checkbox.type = "checkbox";
                checkbox.disabled = true;
                checkbox.checked = candidate.done === true;
                checkbox.setAttribute("aria-label", candidate.done ? "Completed" : "Not completed");
                entry.appendChild(checkbox);
            }
            const text = document.createElement("span");
            appendInlineMarkdown(text, String(candidate.text || "").slice(0, 500));
            entry.appendChild(text);
            list.appendChild(entry);
        });
        if (!list.children.length) return null;
        section.appendChild(list);
        return section;
    }
    if (type === "status") {
        const status = document.createElement("div");
        const state = ["success", "warning", "error", "info"].includes(String(value.status).toLowerCase())
            ? String(value.status).toLowerCase()
            : "info";
        status.className = `veyro-status-indicator veyro-status-${state}`;
        status.append(createResponseIcon(state === "info" ? "info" : state, { decorative: true }));
        const text = document.createElement("span");
        text.textContent = String(value.label || value.text || "Status").slice(0, 200);
        status.appendChild(text);
        return status;
    }
    return null;
}

function readMarkdownList(lines, startIndex) {
    const listPattern = /^(\s*)([-*+]|\d+[.)])\s+(?:\[([ xX])\]\s+)?(.+)$/;
    const first = String(lines[startIndex] || "").match(listPattern);
    if (!first) return null;
    const sourceLines = [];
    const firstIndent = first[1].replace(/\t/g, "    ").length;
    const root = document.createElement(/^\d/.test(first[2]) ? "ol" : "ul");
    const stack = [{ indent: firstIndent, list: root, lastItem: null }];
    let nextIndex = startIndex;
    while (nextIndex < lines.length) {
        const match = String(lines[nextIndex]).match(listPattern);
        if (!match) break;
        const indent = match[1].replace(/\t/g, "    ").length;
        if (indent < firstIndent) break;
        const listTag = /^\d/.test(match[2]) ? "ol" : "ul";
        while (stack.length > 1 && indent < stack[stack.length - 1].indent) stack.pop();
        let current = stack[stack.length - 1];
        if (indent > current.indent && current.lastItem) {
            const nested = document.createElement(listTag);
            current.lastItem.appendChild(nested);
            current = { indent, list: nested, lastItem: null };
            stack.push(current);
        }
        const item = document.createElement("li");
        if (match[3] !== undefined) {
            item.className = "veyro-task-list-item";
            const checkbox = document.createElement("input");
            checkbox.type = "checkbox";
            checkbox.disabled = true;
            checkbox.checked = match[3].toLowerCase() === "x";
            checkbox.setAttribute("aria-label", checkbox.checked ? "Completed" : "Not completed");
            item.appendChild(checkbox);
        }
        const content = document.createElement("span");
        appendInlineMarkdown(content, match[4]);
        item.appendChild(content);
        current.list.appendChild(item);
        current.lastItem = item;
        sourceLines.push(lines[nextIndex]);
        nextIndex += 1;
    }
    return { element: root, sourceLines, nextIndex };
}

function safeExternalUrl(value) {
    try {
        const url = new URL(String(value || ""));
        return ["http:", "https:"].includes(url.protocol) && !url.username && !url.password ? url.href : null;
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
    const token = /(\[([^\]]+)\]\(([^\s)]+)\)|`([^`]+)`|\*\*([^*]+)\*\*|__([^_]+)__|~~([^~]+)~~|\+\+([^+]+)\+\+|==([^=]+)==|:icon\[([a-z-]+)\]:|\\\(([^)]+)\\\)|\$([^$\n]+)\$|\^([^\^]+)\^|~([^~]+)~|\*([^*]+)\*|_([^_]+)_|https?:\/\/[^\s<]+)/gi;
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
        } else if (match[7] !== undefined) {
            const deleted = document.createElement("del");
            deleted.textContent = match[7];
            parent.appendChild(deleted);
        } else if (match[8] !== undefined) {
            const underline = document.createElement("u");
            underline.textContent = match[8];
            parent.appendChild(underline);
        } else if (match[9] !== undefined) {
            const highlight = document.createElement("mark");
            highlight.textContent = match[9];
            parent.appendChild(highlight);
        } else if (match[10] !== undefined) {
            const iconName = match[10].toLowerCase();
            if (RESPONSE_ICON_REGISTRY[iconName]) parent.appendChild(createResponseIcon(iconName));
            else parent.appendChild(document.createTextNode(match[0]));
        } else if (match[11] !== undefined || match[12] !== undefined) {
            parent.appendChild(createResponseMath(match[11] || match[12], false));
        } else if (match[13] !== undefined) {
            const superscript = document.createElement("sup");
            superscript.textContent = match[13];
            parent.appendChild(superscript);
        } else if (match[14] !== undefined) {
            const subscript = document.createElement("sub");
            subscript.textContent = match[14];
            parent.appendChild(subscript);
        } else if (match[15] !== undefined || match[16] !== undefined) {
            const emphasis = document.createElement("em");
            emphasis.textContent = match[15] || match[16];
            parent.appendChild(emphasis);
        } else {
            const rawUrl = match[17];
            const trimmedUrl = rawUrl.replace(/[.,;:!?]+$/, "");
            appendSafeLink(parent, trimmedUrl, trimmedUrl);
            parent.appendChild(document.createTextNode(rawUrl.slice(trimmedUrl.length)));
        }
        cursor = token.lastIndex;
    }
    parent.appendChild(document.createTextNode(source.slice(cursor)));
}

function appendAssistantImageMarkdown(parent, line) {
    const match = String(line || "").trim().match(/^!\[([^\]]*)\]\(([^\s)]+)\)$/);
    if (!match) return false;
    const description = document.createElement("p");
    appendSafeLink(description, match[1] || "Open image", match[2], match[1] || "Image unavailable");
    parent.appendChild(description);
    return true;
}

function splitMarkdownTableRow(line) {
    let source = String(line || "").trim();
    if (source.startsWith("|")) source = source.slice(1);
    if (source.endsWith("|")) source = source.slice(0, -1);
    const cells = [];
    let cell = "";
    let inlineCode = false;
    for (let index = 0; index < source.length; index += 1) {
        const character = source[index];
        if (character === "\\" && source[index + 1] === "|") {
            cell += "|";
            index += 1;
        } else if (character === "`") {
            inlineCode = !inlineCode;
            cell += character;
        } else if (character === "|" && !inlineCode) {
            cells.push(cell.trim());
            cell = "";
        } else {
            cell += character;
        }
    }
    cells.push(cell.trim());
    return cells;
}

function markdownTableAlignment(cell) {
    const marker = String(cell || "").replace(/\s/g, "");
    if (!/^:?-{3,}:?$/.test(marker)) return null;
    if (marker.startsWith(":") && marker.endsWith(":")) return "center";
    if (marker.endsWith(":")) return "right";
    return "left";
}

function readMarkdownTable(lines, startIndex) {
    if (startIndex + 1 >= lines.length || !lines[startIndex].includes("|")) return null;
    const headings = splitMarkdownTableRow(lines[startIndex]);
    const divider = splitMarkdownTableRow(lines[startIndex + 1]);
    if (headings.length < 2 || headings.length !== divider.length) return null;
    const alignments = divider.map(markdownTableAlignment);
    if (alignments.some(function (alignment) { return alignment === null; })) return null;

    const rows = [];
    let nextIndex = startIndex + 2;
    while (nextIndex < lines.length && lines[nextIndex].includes("|")) {
        const cells = splitMarkdownTableRow(lines[nextIndex]);
        if (cells.length !== headings.length) break;
        rows.push(cells);
        nextIndex += 1;
    }
    return {
        headings,
        alignments,
        rows,
        nextIndex,
        sourceLines: lines.slice(startIndex, nextIndex),
    };
}

function createMarkdownTable(tableData) {
    const region = document.createElement("div");
    region.className = "veyro-response-table-scroll";
    region.tabIndex = 0;
    region.setAttribute("role", "region");
    region.setAttribute("aria-label", "Scrollable response table");
    const table = document.createElement("table");
    table.className = "veyro-response-table";
    const head = document.createElement("thead");
    const headingRow = document.createElement("tr");
    tableData.headings.forEach(function (value, columnIndex) {
        const cell = document.createElement("th");
        cell.scope = "col";
        cell.style.textAlign = tableData.alignments[columnIndex];
        appendInlineMarkdown(cell, value);
        headingRow.appendChild(cell);
    });
    head.appendChild(headingRow);
    const body = document.createElement("tbody");
    tableData.rows.forEach(function (values) {
        const row = document.createElement("tr");
        values.forEach(function (value, columnIndex) {
            const cell = document.createElement("td");
            cell.style.textAlign = tableData.alignments[columnIndex];
            appendInlineMarkdown(cell, value);
            row.appendChild(cell);
        });
        body.appendChild(row);
    });
    table.append(head, body);
    region.appendChild(table);
    return region;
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

function renderAssistantMarkdown(body, rawText, deliveryIntents = [], message = null) {
    const root = document.createElement("div");
    root.className = "veyro-markdown";
    const forceCopyablePresentation = Array.isArray(deliveryIntents)
        && deliveryIntents.includes("copy");
    const lines = String(rawText || "").replace(/\r\n?/g, "\n").split("\n");
    let index = 0;
    let paragraph = [];
    let activeCopyableSection = null;
    let hasOptions = false;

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
            if (lineIndex) {
                const previousLine = paragraph[lineIndex - 1];
                element.appendChild(previousLine.endsWith("  ")
                    ? document.createElement("br")
                    : document.createTextNode(" "));
            }
            appendInlineMarkdown(element, line.trim());
        });
        appendBlock(element, paragraph);
        paragraph = [];
    }

    while (index < lines.length) {
        const line = lines[index];
        const fence = line.match(/^```\s*([^\s`]*)\s*$/);
        const heading = line.match(/^(#{1,6})\s+(.+)\s*$/);
        const quote = line.match(/^>\s?(.*)$/);
        const listData = readMarkdownList(lines, index);
        const calloutData = readMarkdownCallout(lines, index);
        const horizontalRule = /^\s{0,3}(?:(?:-\s*){3,}|(?:\*\s*){3,}|(?:_\s*){3,})$/.test(line);
        const tableData = readMarkdownTable(lines, index);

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
            const closed = index < lines.length;
            if (closed) sourceLines.push(lines[index++]);
            const fenceLabel = String(fence[1] || "").toLowerCase();
            const sourceCode = isLikelySourceCode(codeLines, fenceLabel);
            let wrapper;
            if (RICH_RESPONSE_FENCE_LABELS.has(fenceLabel)) {
                try {
                    if (closed && codeLines.join("\n").length <= 12000) {
                        const value = JSON.parse(codeLines.join("\n"));
                        if (value?.type !== "options" || !hasOptions) wrapper = createStructuredResponseComponent(value, message);
                        if (wrapper && value?.type === "options") hasOptions = true;
                    }
                } catch (_error) {
                    wrapper = null;
                }
                if (!wrapper) wrapper = createCodeViewerBlock(codeLines, "json");
            } else if (MATH_FENCE_LABELS.has(fenceLabel)) {
                wrapper = createResponseMath(codeLines.join("\n"));
            } else if (DIAGRAM_FENCE_LABELS.has(fenceLabel)) {
                wrapper = createResponseDiagram(codeLines.join("\n"));
                if (!wrapper) wrapper = createCodeViewerBlock(codeLines, "text");
            } else if (CHART_FENCE_LABELS.has(fenceLabel)) {
                try {
                    if (closed && codeLines.join("\n").length <= 12000) {
                        wrapper = createResponseChart(JSON.parse(codeLines.join("\n")));
                    }
                } catch (_error) {
                    wrapper = null;
                }
                if (!wrapper) wrapper = createCodeViewerBlock(codeLines, "json");
            } else if (DETAILS_FENCE_LABELS.has(fenceLabel)) {
                const firstContentLine = codeLines.findIndex(function (value) { return value.trim(); });
                const summary = firstContentLine >= 0 ? codeLines[firstContentLine].trim() : "More details";
                const detailsBody = firstContentLine >= 0
                    ? codeLines.slice(firstContentLine + 1).join("\n")
                    : "";
                wrapper = createResponseDetails(summary, detailsBody);
            } else if (sourceCode) {
                wrapper = createCodeViewerBlock(codeLines, fence[1]);
            } else {
                wrapper = document.createElement("section");
                wrapper.className = "veyro-copyable-section veyro-prose-copyable";
                const header = document.createElement("div");
                header.className = "veyro-copyable-section-header";
                const language = document.createElement("span");
                language.textContent = fence[1] || "Copyable content";
                header.appendChild(language);
                header.appendChild(createResponseCopyButton("Copy", function () {
                    return codeLines.join("\n");
                }));
                const content = document.createElement("div");
                content.className = "veyro-copyable-section-content";
                appendStructuredCopyableContent(content, codeLines);
                wrapper.append(header, content);
            }
            appendBlock(wrapper, sourceLines);
            continue;
        }

        if (calloutData) {
            flushParagraph();
            appendBlock(calloutData.element, calloutData.sourceLines);
            index = calloutData.nextIndex;
            continue;
        }

        if (tableData) {
            flushParagraph();
            appendBlock(createMarkdownTable(tableData), tableData.sourceLines);
            index = tableData.nextIndex;
            continue;
        }

        if (horizontalRule) {
            flushParagraph();
            appendBlock(document.createElement("hr"), [line]);
            index += 1;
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
            const sourceLines = [];
            let firstLine = true;
            while (index < lines.length) {
                const quotedLine = lines[index].match(/^>\s?(.*)$/);
                if (!quotedLine) break;
                if (!firstLine) blockquote.appendChild(document.createTextNode(" "));
                appendInlineMarkdown(blockquote, quotedLine[1].trim());
                sourceLines.push(lines[index]);
                firstLine = false;
                index += 1;
            }
            appendBlock(blockquote, sourceLines);
            continue;
        }

        if (listData) {
            flushParagraph();
            appendBlock(listData.element, listData.sourceLines);
            index = listData.nextIndex;
            continue;
        }

        if (!line.trim()) {
            flushParagraph();
            if (activeCopyableSection) activeCopyableSection.lines.push("");
            index += 1;
            continue;
        }

        const imageParent = activeCopyableSection ? activeCopyableSection.content : root;
        if (/^!\[[^\]]*\]\([^\s)]+\)$/.test(line.trim())) {
            flushParagraph();
        }
        if (appendAssistantImageMarkdown(imageParent, line)) {
            if (activeCopyableSection) activeCopyableSection.lines.push(line);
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

const speechPreviewDebugEnabled = new URLSearchParams(window.location.search)
    .get("speech_live_debug") === "1";
const speechPreviewState = {
    element: null,
    textNode: null,
    sessionId: null,
    conversationId: null,
    text: "",
    sendReady: false,
};

function traceSpeechPreview(status) {
    if (!speechPreviewDebugEnabled) return;
    console.debug(`[STT Live] ${status}`);
}

function currentSpeechPreviewConversationId() {
    return Number.isSafeInteger(Number(activeConversationId)) && Number(activeConversationId) > 0
        ? Number(activeConversationId)
        : null;
}

function resetSpeechPreviewState() {
    speechPreviewState.element = null;
    speechPreviewState.textNode = null;
    speechPreviewState.sessionId = null;
    speechPreviewState.conversationId = null;
    speechPreviewState.text = "";
    speechPreviewState.sendReady = false;
    chat?.classList.remove("has-speech-preview");
}

function removeSpeechPreviewMessage(sessionId = null, reason = "cleanup") {
    if (
        sessionId !== null
        && speechPreviewState.sessionId !== null
        && Number(sessionId) !== speechPreviewState.sessionId
    ) {
        return false;
    }
    const element = speechPreviewState.element;
    resetSpeechPreviewState();
    if (element?.isConnected) {
        element.remove();
        traceSpeechPreview(`preview=remove reason=${reason}`);
    }
    scheduleJumpToLatestStateUpdate();
    return Boolean(element);
}

function updateSpeechPreviewMessage({ sessionId, text } = {}) {
    if (!chat) return null;
    const nextSessionId = Number(sessionId);
    if (!Number.isSafeInteger(nextSessionId) || nextSessionId < 1) return null;
    const nextText = String(text || "").trim();
    if (!nextText) {
        if (speechPreviewState.sessionId === nextSessionId) {
            removeSpeechPreviewMessage(nextSessionId, "empty");
        }
        return null;
    }

    const conversationId = currentSpeechPreviewConversationId();
    if (speechPreviewState.element) {
        if (nextSessionId < speechPreviewState.sessionId) return null;
        if (
            nextSessionId !== speechPreviewState.sessionId
            || conversationId !== speechPreviewState.conversationId
        ) {
            removeSpeechPreviewMessage(null, "session-change");
        }
    }

    if (!speechPreviewState.element) {
        const message = document.createElement("div");
        message.className = "message user speech-preview-message";
        message.dataset.speechPreview = "true";
        message.dataset.speechPreviewSession = String(nextSessionId);
        message.setAttribute("aria-live", "off");
        message.setAttribute("aria-label", "Speech message preview");

        const bubble = document.createElement("div");
        bubble.className = "bubble user-message-shell";
        const textBubble = document.createElement("div");
        textBubble.className = "user-message-text-bubble";
        const body = document.createElement("div");
        body.className = "text";
        textBubble.appendChild(body);
        bubble.appendChild(textBubble);
        message.appendChild(bubble);

        speechPreviewState.element = message;
        speechPreviewState.textNode = body;
        speechPreviewState.sessionId = nextSessionId;
        speechPreviewState.conversationId = conversationId;
        speechPreviewState.sendReady = false;
        chat.classList.add("has-speech-preview");
        chat.appendChild(message);
        traceSpeechPreview("preview=create");
    }

    speechPreviewState.text = nextText;
    speechPreviewState.textNode.textContent = nextText;
    speechPreviewState.sendReady = false;
    traceSpeechPreview(`preview=update chars=${nextText.length}`);
    scrollChatToLatest();
    scheduleJumpToLatestStateUpdate();
    return speechPreviewState.element;
}

function prepareSpeechPreviewForSend({ sessionId, text } = {}) {
    const sendText = String(text || "").trim();
    speechPreviewState.sendReady = Boolean(
        speechPreviewState.element
        && Number(sessionId) === speechPreviewState.sessionId
        && currentSpeechPreviewConversationId() === speechPreviewState.conversationId
        && sendText
        && sendText === speechPreviewState.text
    );
    return speechPreviewState.sendReady;
}

function consumeSpeechPreviewForSend(text) {
    const sendText = String(text || "").trim();
    if (
        !speechPreviewState.sendReady
        || !speechPreviewState.element?.isConnected
        || currentSpeechPreviewConversationId() !== speechPreviewState.conversationId
        || sendText !== speechPreviewState.text
    ) {
        return null;
    }
    const element = speechPreviewState.element;
    resetSpeechPreviewState();
    traceSpeechPreview("preview=remove reason=adopted");
    delete element.dataset.speechPreview;
    delete element.dataset.speechPreviewSession;
    element.removeAttribute("aria-live");
    element.removeAttribute("aria-label");
    return element;
}

window.VeyroSpeechPreview = Object.freeze({
    update: updateSpeechPreviewMessage,
    remove: function (reason = "cleanup") {
        return removeSpeechPreviewMessage(null, reason);
    },
    prepareForSend: prepareSpeechPreviewForSend,
});

function traceChatStream(event, detail = {}) {
    if (!CHAT_STREAM_DEBUG) return;
    const safeDetail = {
        requestId: Number(detail.requestId) || null,
        mode: typeof detail.mode === "string" ? detail.mode : null,
        streamed: detail.streamed === true,
        contentStarted: detail.contentStarted === true,
        reason: typeof detail.reason === "string" ? detail.reason : null,
    };
    console.debug(`[CHAT STREAM] ${event}`, safeDetail);
}

function semanticRevealChunks(value, maximumChunks = 28) {
    const text = typeof value === "string" ? value : String(value || "");
    if (!text) return [];
    const tokens = text.match(/\S+(?:\s+|$)/gu) || [text];
    const groupSize = Math.max(1, Math.ceil(tokens.length / maximumChunks));
    const chunks = [];
    for (let index = 0; index < tokens.length; index += groupSize) {
        chunks.push(tokens.slice(index, index + groupSize).join(""));
    }
    return chunks;
}

function createLiveAssistantMessage() {
    const message = document.createElement("div");
    message.className = "message ai chat-stream-message";
    message.setAttribute("aria-busy", "true");
    const bubble = document.createElement("div");
    bubble.className = "bubble";
    const name = document.createElement("div");
    name.className = "name";
    name.textContent = "AI";
    const body = document.createElement("div");
    body.className = "text chat-stream-live-body";
    const liveText = document.createElement("span");
    liveText.className = "chat-stream-live-text";
    const cursor = document.createElement("span");
    cursor.className = "chat-stream-cursor";
    cursor.setAttribute("aria-hidden", "true");
    body.append(liveText, cursor);
    bubble.append(name, body);
    message.appendChild(bubble);
    chat.appendChild(message);
    scrollChatToLatest();
    return {
        message,
        body,
        liveText,
        cursor,
        fullText: "",
        contentStarted: false,
        finalized: false,
        revealTimers: new Set(),
    };
}

function beginExistingAssistantReveal(message) {
    return {
        message,
        body: message?.querySelector?.(".text") || null,
        liveText: null,
        cursor: null,
        fullText: "",
        contentStarted: false,
        finalized: false,
        replaceOnFirstContent: true,
        revealTimers: new Set(),
    };
}

function prepareLiveAssistantContent(live) {
    if (!live?.body || live.contentStarted) return Boolean(live?.body);
    if (live.replaceOnFirstContent) {
        live.body.replaceChildren();
        live.message.classList.add("chat-stream-message");
        live.message.setAttribute("aria-busy", "true");
        live.liveText = document.createElement("span");
        live.liveText.className = "chat-stream-live-text";
        live.cursor = document.createElement("span");
        live.cursor.className = "chat-stream-cursor";
        live.cursor.setAttribute("aria-hidden", "true");
        live.body.classList.add("chat-stream-live-body");
        live.body.append(live.liveText, live.cursor);
    }
    live.contentStarted = true;
    return true;
}

function appendLiveAssistantChunk(live, chunk) {
    if (!live || live.finalized || typeof chunk !== "string" || !chunk) return false;
    if (!prepareLiveAssistantContent(live) || !live.liveText) return false;
    const span = document.createElement("span");
    span.className = "chat-stream-reveal-chunk";
    span.textContent = chunk;
    live.liveText.appendChild(span);
    live.fullText += chunk;
    const timer = window.setTimeout(function () {
        live.revealTimers.delete(timer);
        if (span.isConnected) span.replaceWith(document.createTextNode(span.textContent || ""));
    }, 190);
    live.revealTimers.add(timer);
    scrollChatToLatest();
    return true;
}

function settleLiveAssistant(live, { removeIfEmpty = false } = {}) {
    if (!live || live.finalized) return;
    live.revealTimers.forEach(function (timer) { window.clearTimeout(timer); });
    live.revealTimers.clear();
    live.liveText?.querySelectorAll?.(".chat-stream-reveal-chunk").forEach(function (span) {
        span.replaceWith(document.createTextNode(span.textContent || ""));
    });
    live.cursor?.remove();
    live.body?.classList?.remove("chat-stream-live-body");
    live.message?.classList?.remove("chat-stream-message");
    live.message?.removeAttribute?.("aria-busy");
    if (removeIfEmpty && !live.contentStarted) live.message?.remove();
}

function isCurrentTypedAsk(requestState) {
    return Boolean(
        activeAskRequest === requestState
        && !requestState.cancelled
        && !requestState.finished
        && requestState.liveAssistant?.message?.isConnected
    );
}

async function revealCompletedAssistantText(live, text, isCurrent) {
    const chunks = semanticRevealChunks(text);
    const reduceMotion = window.matchMedia
        && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    for (const chunk of chunks) {
        if (!isCurrent()) return false;
        appendLiveAssistantChunk(live, chunk);
        await new Promise(function (resolve) {
            window.setTimeout(resolve, reduceMotion ? 0 : 24);
        });
    }
    return isCurrent();
}

async function finalizeLiveAssistantMessage(live, data, requestState) {
    const finalText = typeof data.reply === "string" ? data.reply : "";
    if (!live.contentStarted) {
        const revealed = await revealCompletedAssistantText(
            live,
            finalText,
            function () { return isCurrentTypedAsk(requestState); }
        );
        if (!revealed) return null;
    } else if (finalText.startsWith(live.fullText)) {
        const remainder = finalText.slice(live.fullText.length);
        if (remainder) {
            const revealed = await revealCompletedAssistantText(
                live,
                remainder,
                function () { return isCurrentTypedAsk(requestState); }
            );
            if (!revealed) return null;
        }
    }
    if (!isCurrentTypedAsk(requestState)) return null;
    live.finalized = true;
    live.revealTimers.forEach(function (timer) { window.clearTimeout(timer); });
    live.revealTimers.clear();
    return addMessage("AI", finalText, "ai", {
        existingElement: live.message,
        messageId: data.assistant_message_id,
        conversationId: isPersistedDatabaseId(data.conversation_id)
            ? data.conversation_id
            : activeConversationId,
        generatedFiles: data.generated_files || [],
        deliveryIntents: data.delivery_intents || ["normal"],
        widget: data.widget || null,
    });
}

function addMessage(sender, text, type, options = {}) {
    closeMessageActionMenu();
    const rawText = typeof text === "string" ? text : String(text || "");
    const message = options.existingElement?.nodeType === 1
        ? options.existingElement
        : document.createElement("div");
    message.replaceChildren();
    message.className = "message " + type;
    message.removeAttribute("aria-live");
    message.removeAttribute("aria-label");
    setPersistedMessageIdentity(message, options);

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
        renderAssistantMarkdown(body, rawText, options.deliveryIntents || [], message);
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
        if (options.widget && window.VeyroUtilityWidgets?.render) {
            const widgetElement = window.VeyroUtilityWidgets.render(options.widget, {
                messageId: Number(options.messageId),
                conversationId: Number(options.conversationId),
            });
            if (widgetElement) {
                body.classList.add("utility-widget-caption");
                bubble.appendChild(widgetElement);
            }
        }
        appendAssistantGeneratedFiles(bubble, options.generatedFiles);
        message.appendChild(bubble);
        message._veyroAssistantText = rawText;
    }

    if (type === "ai") {
        const assistantActions = document.createElement("div");
        assistantActions.className = "assistant-response-actions";
        assistantActions.setAttribute("aria-label", "Assistant response actions");
        const copyButton = createMessageActionButton("Copy response", "regular fa-copy");
        copyButton.addEventListener("click", function () { copyMessageText(rawText, copyButton); });
        assistantActions.appendChild(copyButton);
        const messageId = Number(options.messageId);
        const isPersistedAssistant = sender === "AI" && isPersistedDatabaseId(messageId);
        if (isPersistedAssistant && !options.widget) {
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
                        icon: "solid fa-rotate-right",
                        run: function () { regenerateAssistantMessage(message); },
                    },
                    {
                        label: "View sources",
                        icon: "solid fa-file-lines",
                        run: function () { openSourcesDialog(message); },
                    },
                    {
                        label: "Report response",
                        icon: "solid fa-flag",
                        run: function () { openReportResponseDialog(message); },
                    },
                ]);
            });
            assistantActions.append(goodButton, badButton, moreButton);
            updateFeedbackButtons(message, options.feedback || null);
        }
        message.appendChild(assistantActions);
    }

    if (!message.isConnected) chat.appendChild(message);
    if (type === "user" && options.selectedContext?.choice_ids) {
        markResponseChoice(options.conversationId, options.selectedContext);
    }
    scrollChatToLatest();
    return message;
}

document.addEventListener("veyro:realtime-voice-event", function (event) {
    if (event.detail?.type !== "turn-persisted") return;
    const data = event.detail;
    if (!isPersistedDatabaseId(data.conversation_id)
        || !isPersistedDatabaseId(data.user_message_id)
        || !isPersistedDatabaseId(data.assistant_message_id)) return;
    const persistedConversationId = Number(data.conversation_id);
    const conversationIsVisible = activeConversationId === null
        || Number(activeConversationId) === persistedConversationId;
    if (activeConversationId === null) activeConversationId = persistedConversationId;
    if (!conversationIsVisible) {
        window.VeyroSmartTitles?.track(
            persistedConversationId,
            data.title_generation_pending === true,
        );
        void loadConversations();
        return;
    }
    const alreadyRendered = (messageId) => chat?.querySelector?.(`[data-message-id="${Number(messageId)}"]`);
    if (!alreadyRendered(data.user_message_id)) {
        addMessage("You", data.user_transcript, "user", {
            messageId: data.user_message_id,
            conversationId: data.conversation_id,
        });
    }
    if (!alreadyRendered(data.assistant_message_id)) {
        addMessage("AI", data.assistant_transcript, "ai", {
            messageId: data.assistant_message_id,
            conversationId: data.conversation_id,
            deliveryIntents: ["normal"],
        });
    }
    window.VeyroSmartTitles?.track(
        data.conversation_id,
        data.title_generation_pending === true,
    );
    void loadConversations();
});

const siteAnnouncement = document.getElementById("siteAnnouncement");
const dismissAnnouncement = document.getElementById("dismissAnnouncement");
if (siteAnnouncement && dismissAnnouncement) {
    dismissAnnouncement.addEventListener("click", function () {
        siteAnnouncement.remove();
        if (typeof syncMobileViewportHeight === "function") {
            scheduleMobileViewportSync("ANNOUNCEMENT_DISMISS");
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

    if (isMobileKeyboardLayout() && mobileViewportTransitionActive) {
        pendingNonessentialChatScroll = true;
        return;
    }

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

    if (!force && isMobileKeyboardLayout() && mobileViewportTransitionActive) {
        pendingNonessentialChatScroll = true;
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

function createImmutableRequestSnapshot(message, attachments, selectedResponseMode) {
    return Object.freeze({
        requestId: crypto.randomUUID(),
        message,
        attachments: Object.freeze(attachments.slice()),
        responseMode: normaliseResponseMode(selectedResponseMode),
        effectiveMode: currentEffectiveTextMode(),
        thinkEnabled: Boolean(userPreferences.think_enabled),
        deepResearchEnabled: Boolean(userPreferences.deep_research_enabled),
        selectedContext: composerSelectedContext
            ? Object.freeze({ ...composerSelectedContext })
            : null,
    });
}

function resetComposerAfterAcceptedSend() {
    if (!input) return;
    input.value = "";
    input.dispatchEvent(new Event("input", { bubbles: true }));
    // The input event owns autosizing and send-button state. Preserve the
    // compact fallback for browsers that do not recalculate synchronously.
    input.style.height = "28px";
}

function consumeDeepResearchForAcceptedSend(snapshot) {
    if (!snapshot?.deepResearchEnabled) return;
    // Snapshotting happens first, so this request remains a research request.
    // Persisting is deliberately independent of Think, which stays sticky.
    void saveUserPreference(
        "deep_research_enabled",
        false,
        deepResearchToggle,
    );
    closeResponseModePopover();
}

function showSettingsError(message = "") {
    showVeyroNotice({
        surface: settingsError,
        message,
        type: message ? "error" : "",
        dismissLabel: "Dismiss settings notice",
    });
}

function showSubscriptionError(message = "") {
    showVeyroNotice({
        surface: subscriptionError,
        message,
        type: message ? "error" : "",
        dismissLabel: "Dismiss subscription notice",
    });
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
    showVeyroNotice({
        surface: subscriptionLimitNotice,
        message: `${model.featureName} remains unavailable until its current usage period resets.`,
        type: "warning",
        dismissLabel: "Dismiss limit notice",
    });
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
    clearVeyroNoticeLifetime(subscriptionLimitNotice);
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
    renderTopbarPreferences();
    renderDesktopSidebarPreferences();
    renderInterfacePreferences();
    renderVoicePreferences();
    document.querySelectorAll("[data-setting]").forEach(function (control) {
        const key = control.dataset.setting;
        if (Object.hasOwn(userPreferences, key)) {
            if (control.type === "checkbox") {
                control.checked = Boolean(userPreferences[key]);
            } else {
                control.value = userPreferences[key];
            }
        }
    });
    renderResponseStyleSelect();
    applyInterfaceSizing();
    renderThinkUi();
    renderDeepResearchUi();
    syncResponseModeUi();
}

function renderVoicePreferences() {
    const profile = userPreferences.voice_profile === "male" ? "male" : "female";
    const fallbackMode = userPreferences.voice_fallback_mode === "text_only" ? "text_only" : "browser";
    userPreferences.voice_profile = profile;
    userPreferences.voice_fallback_mode = fallbackMode;
    document.documentElement.dataset.voiceProfile = profile;
    document.documentElement.dataset.voiceFallbackMode = fallbackMode;
    document.querySelectorAll("[data-voice-setting]").forEach(function (control) {
        const selected = control.dataset.voiceSetting === profile;
        control.classList.toggle("is-active", selected);
        control.setAttribute("aria-pressed", String(selected));
        control.disabled = savingSettings.has("voice_profile");
    });
    document.querySelectorAll("[data-voice-fallback-setting]").forEach(function (control) {
        const selected = control.dataset.voiceFallbackSetting === fallbackMode;
        control.classList.toggle("is-active", selected);
        control.setAttribute("aria-pressed", String(selected));
        control.disabled = savingSettings.has("voice_fallback_mode");
    });
}

function normaliseComposerMode(value) {
    return value === "compact" ? "compact" : "normal";
}

function selectedInterfaceValue(key) {
    if (key === "desktop_topbar_mode" || key === "desktop_sidebar_mode") {
        return userPreferences[key] === "hidden" ? "hidden" : "visible";
    }
    if (key === "mobile_topbar_visible") {
        return String(Boolean(userPreferences.mobile_topbar_visible));
    }
    if (key === "composer_mode") {
        return normaliseComposerMode(userPreferences.composer_mode);
    }
    return String(userPreferences[key]);
}

function renderInterfacePreferences() {
    const root = document.documentElement;
    const composerMode = normaliseComposerMode(userPreferences.composer_mode);
    const previousComposerMode = normaliseComposerMode(root.dataset.composerMode);
    const composerModeChanged = previousComposerMode !== composerMode;
    userPreferences.composer_mode = composerMode;
    root.dataset.composerMode = composerMode;
    if (composerModeChanged) syncAttachMenuLayout();
    syncComposerNoticePlacement();
    syncComposerAttachmentPlacement();
    syncComposerStatePlacement();
    window.requestAnimationFrame(function () {
        updateCompactComposerExpansion();
        updateCompactComposerAuxHeight();
        fitOpenAttachMenu();
    });

    document.querySelectorAll("[data-interface-setting]").forEach(function (control) {
        const key = control.dataset.interfaceSetting;
        const selected = control.dataset.interfaceValue === selectedInterfaceValue(key);
        control.classList.toggle("is-active", selected);
        control.setAttribute("aria-pressed", String(selected));
        control.disabled = savingSettings.has(key);
    });

    if (composerModeChanged && window.matchMedia("(max-width: 768px)").matches) {
        markMobileComposerLayoutDirty("COMPOSER_MODE");
    }
    if (composerModeChanged) {
        document.dispatchEvent(new CustomEvent("veyro:composer-modechange", {
            detail: { previousMode: previousComposerMode, mode: composerMode },
        }));
    }
    schedulePrimaryComposerActionUpdate();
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
}

function toggleThink() {
    if (!thinkToggle || savingSettings.has("think_enabled")) return;
    effectiveTextModeOverride = null;
    saveUserPreference("think_enabled", !userPreferences.think_enabled, thinkToggle);
    closeResponseModePopover();
}

function renderDeepResearchUi() {
    const enabled = Boolean(userPreferences.deep_research_enabled);
    if (deepResearchToggle) {
        deepResearchToggle.classList.toggle("is-active", enabled);
        deepResearchToggle.setAttribute("aria-checked", String(enabled));
    }
}

function toggleDeepResearch() {
    if (!deepResearchToggle || savingSettings.has("deep_research_enabled")) return;
    effectiveTextModeOverride = null;
    saveUserPreference(
        "deep_research_enabled",
        !userPreferences.deep_research_enabled,
        deepResearchToggle,
    );
    closeResponseModePopover();
}

async function loadUserPreferences() {
    const versions = new Map(preferenceSaveVersions);
    try {
        const response = await fetch("/api/settings");
        if (isUnauthorized(response)) return;
        if (!response.ok) throw new Error("settings_load_failed");
        const data = await response.json();
        if (!data?.preferences || typeof data.preferences !== "object") {
            throw new Error("settings_payload_invalid");
        }
        // A settings-panel GET may overlap a save. Never apply its older
        // snapshot to a field edited while that request was in flight.
        for (const [key, value] of Object.entries({ ...DEFAULT_USER_PREFERENCES, ...data.preferences })) {
            if (!savingSettings.has(key) && versions.get(key) === preferenceSaveVersions.get(key)) {
                userPreferences[key] = value;
            }
        }
        renderUserPreferences();
        showSettingsError("");
    } catch (error) {
        console.error("SETTINGS LOAD ERROR:", error);
        renderUserPreferences();
        showSettingsError("Could not load saved settings. Using safe defaults.");
    }
}

function setProfileStatus(message = "", state = "") {
    showVeyroNotice({
        surface: profileDisplayNameStatus,
        message,
        type: state,
        dismissLabel: "Dismiss profile notice",
    });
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
    preferenceSaveVersions.set(key, (preferenceSaveVersions.get(key) || 0) + 1);
    userPreferences[key] = value;
    savingSettings.add(key);
    renderUserPreferences();
    if (control) control.disabled = true;
    showSettingsError("");
    if (key === "desktop_topbar_mode" || key === "desktop_topbar_height" || key === "mobile_topbar_visible") showTopbarSaveError("");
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
        if (!Object.hasOwn(data.preferences, key)) throw new Error("settings_payload_invalid");
        // A PATCH returns a full snapshot. Merge the acknowledged field only,
        // so concurrent saves cannot undo another field's optimistic state.
        userPreferences[key] = data.preferences[key];
        renderUserPreferences();
        document.dispatchEvent(new CustomEvent("veyro:preference-change", {
            detail: { key, value: userPreferences[key] },
        }));
    } catch (error) {
        console.error("SETTINGS SAVE ERROR:", error);
        userPreferences[key] = previous;
        renderUserPreferences();
        showSettingsError("Could not save that setting. Please try again.");
        if (key === "desktop_topbar_mode" || key === "desktop_topbar_height" || key === "mobile_topbar_visible") {
            showTopbarSaveError("Could not save the top bar setting. Please try again.");
        }
    } finally {
        savingSettings.delete(key);
        if (control) control.disabled = false;
        renderTopbarPreferences();
        renderDesktopSidebarPreferences();
        renderInterfacePreferences();
        renderVoicePreferences();
    }
}

function closeSettingsPanel() {
    if (!settingsPanel) return;
    settingsPanel.hidden = true;
    delete settingsPanel.dataset.activeSection;
    settingsBtn?.setAttribute("aria-expanded", "false");
    appearanceBtn?.setAttribute("aria-expanded", "false");
    scheduleBreakReminderPresentation();
}

function selectSettingsSection(section, { focusTab = false } = {}) {
    if (!settingsPanel) return;
    const nextSection = settingsTabs.some(tab => tab.dataset.settingsSection === section) ? section : "general";
    settingsPanel.dataset.activeSection = nextSection;
    settingsTabs.forEach(function (tab) {
        const active = tab.dataset.settingsSection === nextSection;
        tab.classList.toggle("is-active", active);
        tab.setAttribute("aria-selected", String(active));
        if (active && focusTab) tab.focus();
    });
    settingsContent.querySelectorAll("[data-settings-panel]").forEach(function (panel) {
        panel.hidden = panel.dataset.settingsPanel !== nextSection;
    });
    appearanceBtn?.setAttribute("aria-expanded", String(nextSection === "appearance"));
    settingsPanel.scrollTop = 0;
}

async function openSettingsPanel(initialSection = null) {
    if (!settingsPanel) return;
    closeAppearancePanel({ restoreFocus: false });
    settingsPanel.hidden = false;
    settingsBtn?.setAttribute("aria-expanded", "true");
    selectSettingsSection(initialSection);
    const target = { account: settingsAccountSection, limits: settingsLimitsSection }[initialSection];
    if (target) target.scrollIntoView({ block: "nearest" });
    (target || settingsClose)?.focus({ preventScroll: true });
    await Promise.all([loadUserPreferences(), loadUserProfile()]);
}

document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && appearancePanel && !appearancePanel.hidden) {
        event.preventDefault();
        closeAppearancePanel();
    }
});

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

const sendMotionPreference = window.matchMedia("(prefers-reduced-motion: reduce)");

function clearSendFlight(requestId) {
    if (!sendFlight || (requestId !== undefined && sendFlight.requestId !== requestId)) return;
    const flight = sendFlight;
    sendFlight = null;
    flight.animation.cancel();
    flight.plane.remove();
}

function launchAcceptedSend(requestState) {
    if (!sendBtn || activeAskRequest !== requestState || requestState.cancelled
        || requestState.timedOut || requestState.voiceStreamRequested || requestState.sendAccepted) return;
    requestState.sendAccepted = true;
    if (sendMotionPreference.matches || !sendBtn.animate) return;

    clearSendFlight();
    const plane = document.createElement("span");
    plane.className = "send-flight-plane fa-solid fa-paper-plane";
    plane.setAttribute("aria-hidden", "true");
    sendBtn.appendChild(plane);
    const animation = plane.animate([
        { transform: "translate(-50%, -50%) scale(.85)", opacity: 0 },
        { transform: "translate(-20%, -90%) scale(1)", opacity: 1, offset: .22 },
        { transform: "translate(135%, -245%) rotate(-12deg) scale(.72)", opacity: 0 },
    ], { duration: 420, easing: "cubic-bezier(.25,.62,.4,1)" });
    const flight = { requestId: requestState.id, animation, plane };
    sendFlight = flight;
    animation.onfinish = function () {
        if (sendFlight === flight) clearSendFlight(flight.requestId);
    };
}

sendMotionPreference.addEventListener("change", function () {
    if (sendMotionPreference.matches) clearSendFlight();
});
window.addEventListener("pagehide", function () { clearSendFlight(); });

function finishAskRequest(requestState) {
    if (!requestState || requestState.finished) {
        return;
    }
    if (requestState.terminalState !== ASK_TERMINAL_STATE.SUCCESS) clearSendFlight(requestState.id);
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
    } else if (requestState.liveAssistant) {
        settleLiveAssistant(requestState.liveAssistant, {
            removeIfEmpty: !requestState.liveAssistant.contentStarted,
        });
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
    if (!requestState.voiceStreamRequested) {
        traceChatStream("cancelled", {
            requestId: requestState.id,
            mode: requestState.snapshot?.effectiveMode,
            contentStarted: requestState.liveAssistant?.contentStarted === true,
        });
    }
    setAskTerminalState(requestState, ASK_TERMINAL_STATE.ABORTED);
    if (requestState.controller) {
        requestState.controller.abort();
    }
    finishAskRequest(requestState);
}

document.addEventListener("veyro:voice-abort-request", function (event) {
    const requestId = Number(event.detail?.requestId);
    if (!activeAskRequest?.voiceStreamRequested || activeAskRequest.id !== requestId) return;
    abortActiveAskRequest();
});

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

function armAskRequestTimeout(requestState) {
    if (requestState.timeoutId) window.clearTimeout(requestState.timeoutId);
    requestState.timeoutId = window.setTimeout(function () {
        if (activeAskRequest === requestState && !requestState.finished) {
            requestState.timedOut = true;
            requestState.controller.abort();
        }
    }, ASK_REQUEST_TIMEOUT_MS);
}

function dispatchVoiceAskStreamEvent(requestState, event) {
    document.dispatchEvent(new CustomEvent("veyro:ask-stream-event", {
        detail: { requestId: requestState.id, event },
    }));
}

function createVoiceCorrelationId(requestId) {
    if (window.crypto?.randomUUID) return `voice-${window.crypto.randomUUID()}`;
    return `voice-${Date.now().toString(36)}-${Number(requestId).toString(36)}-${Math.random().toString(36).slice(2, 12)}`;
}

async function consumeVoiceAskStream(response, requestState, userMessageElement) {
    const reader = response.body?.getReader?.();
    if (!reader) throw new Error("Voice streaming is not supported by this browser.");
    const decoder = new TextDecoder("utf-8");
    let pending = "";
    let accepted = false;
    let finalPayload = null;

    function consumeFrame(line) {
        if (!line.trim()) return;
        let event;
        try {
            event = JSON.parse(line);
        } catch (_error) {
            throw new Error("The voice response stream was malformed.");
        }
        if (!event || typeof event.type !== "string") {
            throw new Error("The voice response stream was malformed.");
        }
        if (finalPayload) throw new Error("The voice response stream continued after its final event.");
        armAskRequestTimeout(requestState);
        if (event.type === "accepted") {
            if (accepted) throw new Error("The voice response was accepted more than once.");
            accepted = true;
            requestState.voiceStreamAccepted = true;
            if (isPersistedDatabaseId(event.conversation_id)) {
                activeConversationId = Number(event.conversation_id);
            }
            if (userMessageElement && isPersistedDatabaseId(event.user_message_id)) {
                setPersistedMessageIdentity(userMessageElement, {
                    messageId: event.user_message_id,
                    conversationId: activeConversationId,
                });
            }
            dispatchVoiceAskStreamEvent(requestState, event);
            return;
        }
        if (event.type === "content_started" || event.type === "speakable") {
            if (!accepted) throw new Error("The voice response stream was not accepted.");
            dispatchVoiceAskStreamEvent(requestState, event);
            return;
        }
        if (event.type === "error") {
            dispatchVoiceAskStreamEvent(requestState, event);
            const error = new Error(event.error || "The voice response could not be completed.");
            error.name = "VoiceStreamError";
            error.afterSpeakable = event.after_speakable === true;
            throw error;
        }
        if (event.type === "final") {
            if (!accepted || finalPayload) throw new Error("The voice response final event was invalid.");
            finalPayload = event;
            return;
        }
        throw new Error("The voice response stream contained an unknown event.");
    }

    while (true) {
        const result = await reader.read();
        pending += decoder.decode(result.value || new Uint8Array(), { stream: !result.done });
        let newline = pending.indexOf("\n");
        while (newline >= 0) {
            const line = pending.slice(0, newline);
            pending = pending.slice(newline + 1);
            consumeFrame(line);
            newline = pending.indexOf("\n");
        }
        if (result.done) break;
    }
    pending += decoder.decode();
    if (pending.trim()) throw new Error("The voice response stream ended with an incomplete event.");
    if (!finalPayload) throw new Error("The voice response ended before its final event.");
    return finalPayload;
}

async function consumeTypedAskStream(response, requestState, userMessageElement) {
    const reader = response.body?.getReader?.();
    if (!reader) throw new Error("Response streaming is not supported by this browser.");
    const decoder = new TextDecoder("utf-8");
    let pending = "";
    let accepted = false;
    let finalPayload = null;

    function consumeFrame(line) {
        if (!line.trim()) return;
        let event;
        try {
            event = JSON.parse(line);
        } catch (_error) {
            throw new Error("The response stream was malformed.");
        }
        if (!event || typeof event.type !== "string" || finalPayload) {
            throw new Error("The response stream protocol was invalid.");
        }
        armAskRequestTimeout(requestState);
        if (event.type === "accepted") {
            if (accepted) throw new Error("The response stream was accepted more than once.");
            accepted = true;
            if (isPersistedDatabaseId(event.conversation_id)) {
                activeConversationId = Number(event.conversation_id);
            }
            if (userMessageElement && isPersistedDatabaseId(event.user_message_id)) {
                setPersistedMessageIdentity(userMessageElement, {
                    messageId: event.user_message_id,
                    conversationId: activeConversationId,
                });
            }
            traceChatStream("accepted", {
                requestId: requestState.id,
                mode: requestState.snapshot?.effectiveMode,
            });
            if (response.ok && isPersistedDatabaseId(event.conversation_id)
                && isPersistedDatabaseId(event.user_message_id)) launchAcceptedSend(requestState);
            if (isPersistedDatabaseId(event.user_message_id) && event.selected_context?.choice_ids) {
                markResponseChoice(event.conversation_id, event.selected_context);
            }
            return;
        }
        if (!accepted) throw new Error("The response stream was not accepted.");
        if (event.type === "delta") {
            if (typeof event.text !== "string" || !event.text) {
                throw new Error("The response stream contained an invalid delta.");
            }
            if (isCurrentTypedAsk(requestState)) {
                const firstContent = requestState.liveAssistant?.contentStarted !== true;
                appendLiveAssistantChunk(requestState.liveAssistant, event.text);
                if (firstContent) traceChatStream("first-content", {
                    requestId: requestState.id,
                    mode: requestState.snapshot?.effectiveMode,
                    contentStarted: true,
                });
                traceChatStream("chunk", {
                    requestId: requestState.id,
                    mode: requestState.snapshot?.effectiveMode,
                    contentStarted: true,
                });
            }
            return;
        }
        if (event.type === "fallback") {
            traceChatStream("fallback", {
                requestId: requestState.id,
                mode: requestState.snapshot?.effectiveMode,
                reason: event.reason,
            });
            return;
        }
        if (event.type === "error") {
            traceChatStream("error", {
                requestId: requestState.id,
                mode: requestState.snapshot?.effectiveMode,
                contentStarted: event.content_emitted === true,
            });
            const error = new Error(event.error || "The AI response could not be completed.");
            error.name = "ChatStreamError";
            error.retryable = event.retryable === true;
            error.retryAfter = Number.isInteger(Number(event.retry_after))
                ? Number(event.retry_after)
                : null;
            error.contentEmitted = event.content_emitted === true;
            throw error;
        }
        if (event.type === "final") {
            finalPayload = event;
            traceChatStream("final", {
                requestId: requestState.id,
                mode: requestState.snapshot?.effectiveMode,
                streamed: event.streamed === true,
                contentStarted: requestState.liveAssistant?.contentStarted === true,
            });
            return;
        }
        throw new Error("The response stream contained an unknown event.");
    }

    while (true) {
        const result = await reader.read();
        pending += decoder.decode(result.value || new Uint8Array(), { stream: !result.done });
        let newline = pending.indexOf("\n");
        while (newline >= 0) {
            const line = pending.slice(0, newline);
            pending = pending.slice(newline + 1);
            consumeFrame(line);
            newline = pending.indexOf("\n");
        }
        if (result.done) break;
    }
    pending += decoder.decode();
    if (pending.trim()) throw new Error("The response stream ended with an incomplete event.");
    if (!finalPayload) throw new Error("The response ended before its final event.");
    if (requestState.timeoutId) {
        window.clearTimeout(requestState.timeoutId);
        requestState.timeoutId = null;
    }
    return finalPayload;
}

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
    clearSendFlight();

    const isRateLimitRetry = Boolean(
        pendingRateLimitedRequest &&
        pendingRateLimitedRequest.message === message &&
        pendingRateLimitedRequest.attachments.length === attachments.length &&
        pendingRateLimitedRequest.responseMode === responseMode &&
        pendingRateLimitedRequest.effectiveMode === currentEffectiveTextMode() &&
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
    const voiceStreamRequested = Boolean(
        !attachments.length
        && window.VeyroVoiceMode?.ownsPendingMessage?.(message) === true
    );

    clearGeneratedPromptUndo({ hideHint: true });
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
        voiceStreamRequested,
        voiceStreamAccepted: false,
        chatStreamRequested: !voiceStreamRequested,
        liveAssistant: null,
    };
    requestState.voiceCorrelationId = voiceStreamRequested
        ? createVoiceCorrelationId(requestState.id) : null;
    activeAskRequest = requestState;
    askInFlight = true;
    document.dispatchEvent(new CustomEvent("veyro:ask-start", {
        detail: {
            requestId: requestState.id,
            message,
            correlationId: requestState.voiceCorrelationId,
        },
    }));

    hideWelcome();

    const speechPreviewElement = isRateLimitRetry
        ? null
        : consumeSpeechPreviewForSend(message);
    const userMessageElement = isRateLimitRetry
        ? pendingRateLimitedRequest.element
        : addMessage("You", message, "user", {
            attachments,
            selectedContext: snapshot.selectedContext,
            existingElement: speechPreviewElement,
        });
    requestState.element = userMessageElement;
    if (!voiceStreamRequested) {
        requestState.liveAssistant = createLiveAssistantMessage();
        traceChatStream("request-start", {
            requestId: requestState.id,
            mode: snapshot.effectiveMode,
        });
    }

    // The optimistic user row means this send has been accepted into the
    // request path. Clear once here, after every snapshot/validation step.
    resetComposerAfterAcceptedSend();
    consumeDeepResearchForAcceptedSend(snapshot);

    // The DOM and request payload both use the immutable snapshot above. Once
    // the user message is queued with that durable copy, detach live composer
    // state so the next composer is clean while the assistant is generating.
    // Any failed request restores this snapshot in finishAskRequest().
    clearSelectedContextForSentMessage(snapshot.selectedContext);

    if (!isRateLimitRetry) {
        pendingRateLimitedRequest = null;
    }

    if (voiceStreamRequested) showTyping(requestState);
    scrollChatToLatest();

    sendBtn.disabled = voiceStreamRequested;
    sendBtn.classList.remove("is-sent");
    sendBtn.classList.add("is-sending");
    let sendSucceeded = false;
    let completedAssistantReply = "";

    armAskRequestTimeout(requestState);

    const formData = new FormData();
    formData.append("message", message);
    formData.append("response_mode", snapshot.responseMode);
    formData.append('client_request_id', snapshot.requestId);
    formData.append("effective_mode", snapshot.effectiveMode);
    formData.append("think_enabled", String(snapshot.thinkEnabled));
    formData.append("deep_research_enabled", String(snapshot.deepResearchEnabled));
    if (voiceStreamRequested) formData.append("voice_stream", "true");
    if (requestState.voiceCorrelationId) {
        formData.append("voice_correlation_id", requestState.voiceCorrelationId);
    }
    if (!voiceStreamRequested) formData.append("chat_stream", "true");
    if (voiceStreamRequested && new URLSearchParams(window.location.search).get("voice_debug") === "1") {
        formData.append("voice_debug", "true");
    }
    try {
        const browserTimezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
        if (browserTimezone) formData.append("timezone", browserTimezone);
    } catch (error) {
        // The backend will ask for a timezone only when an intent requires one.
    }
    if (Number.isInteger(activeConversationId)) {
        formData.append("conversation_id", String(activeConversationId));
    }
    if (snapshot.selectedContext) {
        formData.append("selected_context", JSON.stringify({
            message_id: snapshot.selectedContext.message_id,
            text: snapshot.selectedContext.text,
        }));
    }
    if (options.optionSelection) {
        formData.append("option_selection", JSON.stringify(options.optionSelection));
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

        const responseContentType = String(res.headers.get("content-type") || "").toLowerCase();
        const data = voiceStreamRequested && responseContentType.includes(VOICE_STREAM_CONTENT_TYPE)
            ? await consumeVoiceAskStream(res, requestState, userMessageElement)
            : (!voiceStreamRequested && responseContentType.includes(CHAT_STREAM_CONTENT_TYPE)
                ? await consumeTypedAskStream(res, requestState, userMessageElement)
                : await res.json().catch(function () { return {}; }));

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
                effectiveMode: snapshot.effectiveMode,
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
                effectiveMode: snapshot.effectiveMode,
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
                effectiveMode: snapshot.effectiveMode,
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

        if (!res.ok) {
            setAskTerminalState(requestState, ASK_TERMINAL_STATE.ABORTED);
            showAttachmentError(
                data.error || "The message could not be completed. Please start a new send."
            );
            return;
        }

        const successContractIsUsable = (
            typeof data.reply === "string"
            && data.reply.trim() !== ""
            && isPersistedDatabaseId(data.conversation_id)
            && isPersistedDatabaseId(data.user_message_id)
            && isPersistedDatabaseId(data.assistant_message_id)
        );
        if (!successContractIsUsable) {
            // A 2xx /ask response is authoritative: persistence may already
            // have completed even though this page cannot hydrate the result.
            // Retrying could duplicate the send, so reload the conversation.
            setAskTerminalState(requestState, ASK_TERMINAL_STATE.ABORTED);
            showAttachmentError(
                "Veyro saved this request, but this page could not reconcile the response. Refresh to continue.",
                { reloadRequired: true }
            );
            return;
        }

        if (isPersistedDatabaseId(data.conversation_id)) {
            activeConversationId = Number(data.conversation_id);
        }
        if (userMessageElement) {
            setPersistedMessageIdentity(userMessageElement, {
                messageId: data.user_message_id,
                conversationId: activeConversationId,
            });
        }
        launchAcceptedSend(requestState);
        if (data.selected_context?.choice_ids) markResponseChoice(data.conversation_id, data.selected_context);
        hydrateOptimisticUserAttachments(userMessageElement, data.attachments || []);
        if (voiceStreamRequested) {
            addMessage("AI", data.reply, "ai", {
                messageId: data.assistant_message_id,
                conversationId: isPersistedDatabaseId(data.conversation_id)
                    ? data.conversation_id
                    : activeConversationId,
                generatedFiles: data.generated_files || [],
                deliveryIntents: data.delivery_intents || ["normal"],
                widget: data.widget || null,
            });
        } else {
            const finalizedMessage = await finalizeLiveAssistantMessage(
                requestState.liveAssistant,
                data,
                requestState
            );
            if (!finalizedMessage) return;
        }
        setAskTerminalState(requestState, ASK_TERMINAL_STATE.SUCCESS);
        sendSucceeded = true;
        completedAssistantReply = data.reply;
        requestState.voiceStreamedSpeech = data.voice_streamed_speech === true;
        requestState.voiceStreamFallback = data.voice_stream_fallback || null;
        window.VeyroSmartTitles?.track(
            data.conversation_id,
            data.title_generation_pending === true,
        );
        pendingRateLimitedRequest = null;
        clearUpstreamRateLimitError();
    } catch (err) {
        if (requestState.cancelled) {
            return;
        }
        if (err?.name === "VoiceStreamError") {
            setAskTerminalState(requestState, ASK_TERMINAL_STATE.ABORTED);
            showAttachmentError(err.message);
            return;
        }
        if (err?.name === "ChatStreamError") {
            if (err.retryable && !err.contentEmitted) {
                pendingRateLimitedRequest = {
                    message,
                    attachments,
                    responseMode: snapshot.responseMode,
                    effectiveMode: snapshot.effectiveMode,
                    thinkEnabled: snapshot.thinkEnabled,
                    deepResearchEnabled: snapshot.deepResearchEnabled,
                    selectedContext: snapshot.selectedContext,
                    element: userMessageElement,
                };
                setAskTerminalState(requestState, ASK_TERMINAL_STATE.RETRYABLE_ERROR);
                if (wasEditing) setEditResendMode(message);
            } else {
                setAskTerminalState(requestState, ASK_TERMINAL_STATE.ABORTED);
            }
            showUpstreamRateLimitError(err.message, err.retryAfter);
            return;
        }
        if (requestState.timedOut || !requestState.responseReceived) {
            pendingRateLimitedRequest = {
                message,
                attachments,
                responseMode: snapshot.responseMode,
                effectiveMode: snapshot.effectiveMode,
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
        document.dispatchEvent(new CustomEvent("veyro:ask-finished", {
            detail: {
                requestId: requestState.id,
                message,
                success: sendSucceeded,
                reply: completedAssistantReply,
                terminalState: requestState.terminalState,
                voiceStreamRequested: requestState.voiceStreamRequested === true,
                voiceStreamedSpeech: requestState.voiceStreamedSpeech === true,
                voiceStreamFallback: requestState.voiceStreamFallback || null,
            },
        }));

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

function renderRecentChatsState(message, retryable = false) {
    if (!recentChats) return;
    recentChats.replaceChildren();
    const state = document.createElement("div");
    state.className = "recent-chats-state";
    const text = document.createElement("p");
    text.textContent = message;
    state.appendChild(text);
    if (retryable) {
        const retry = document.createElement("button");
        retry.type = "button";
        retry.className = "recent-chats-retry";
        retry.textContent = "Try again";
        retry.addEventListener("click", loadConversations);
        state.appendChild(retry);
    }
    recentChats.appendChild(state);
}

async function loadConversations() {
    closeMessageActionMenu();

    if (!recentChats) return;
    recentChats.setAttribute("aria-busy", "true");

    try {

        const res = await fetch("/conversations", {cache: "no-store"});

        if (isUnauthorized(res)) {
            return;
        }

        if (res.status === 403) {
            showForbiddenError();
            return;
        }

        const chats = await res.json();

        if (!res.ok || !Array.isArray(chats)) {
            throw new Error("conversations_load_failed");
        }

        recentChats.replaceChildren();

        if (!chats.length) {
            renderRecentChatsState("No chats yet.");
            return;
        }

        let renderedChatSection = null;

        chats.forEach(chatItem => {

            const nextChatSection = chatItem.pinned ? "pinned" : "previous";
            if (nextChatSection !== renderedChatSection) {
                const sectionLabel = document.createElement("div");
                sectionLabel.className = "recent-chat-section-label";
                sectionLabel.dataset.chatSection = nextChatSection;
                sectionLabel.textContent = nextChatSection === "pinned" ? "Pinned Chats" : "Previous Chats";
                recentChats.appendChild(sectionLabel);
                renderedChatSection = nextChatSection;
            }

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
            actionButton.innerHTML = '<span data-icon-motion="menu-dots" aria-hidden="true">&hellip;</span>';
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
        renderRecentChatsState("Could not load recent chats.", true);

    } finally {

        recentChats.removeAttribute("aria-busy");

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
    if (window.VeyroSpeechToText?.state?.() !== "idle") {
        window.VeyroSpeechToText?.cancel?.();
    }
    window.VeyroSpeechPreview?.remove?.("conversation-change");

    try {

        const res = await fetch(

            "/conversation/" + id

        );

        if (isUnauthorized(res)) {
            return;
        }

        if (res.status === 403) {
            showForbiddenError();
            return false;
        }

        const messages = await res.json();

        if (res.status === 404) {
            showAttachmentError("This chat is no longer available.");
            await loadConversations();
            return false;
        }

        if (!res.ok || !Array.isArray(messages)) {
            throw new Error("conversation_load_failed");
        }

        activeConversationId = Number(id);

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
                    widget: msg.widget || null,
                }

            );

        });

        scheduleJumpToLatestStateUpdate();
        return true;

    }

    catch (err) {

        console.error(err);
        showAttachmentError("Could not load this chat. Please try again.");
        return false;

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
        if (window.VeyroSpeechToText?.state?.() !== "idle") {
            window.VeyroSpeechToText?.cancel?.();
        }
        window.VeyroSpeechPreview?.remove?.("conversation-change");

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

    if (isMobileSidebarLayout()) {
        closeMobileSidebar();
    }

    if (await loadConversation(id)) {
        highlightChat(button);
    }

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

        closeAttachMenu();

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
    // Media state and its longer placeholder are auxiliary presentation only;
    // recompute from the textarea value so neither can imply multiline text.
    updateCompactComposerExpansion();
    schedulePrimaryComposerActionUpdate();
}

function resetComposerMediaMode() {
    composerMode = "chat";
    renderMediaComposerMode();
}

function resetComposerAfterAcceptedMediaSend() {
    // The payload has already captured the prompt and the job is now durable.
    // Keep this separate from validation failures, which deliberately retain
    // the draft so the user can correct it.
    resetComposerAfterAcceptedSend();
    resetComposerMediaMode();
    setMediaGenerationStatus("");
    showAttachmentError("");
    clearSelectedContext();
}

function enterMediaComposerMode(mode) {
    if (!["image", "video", "video_with_voice"].includes(mode)) return;
    closeMessageActionMenu();
    dismissAskVeyroSelection(true);
    clearSelectedContext();
    if (composerAttachments.length) clearComposerAttachments();
    closeAttachMenu();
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

async function refreshAttachMediaAvailability() {
    const capabilities = await loadMediaCapabilities();
    if (!capabilities) return;
    attachMenu.querySelectorAll("[data-media-availability]").forEach(status => {
        status.textContent = capabilities[status.dataset.mediaAvailability] === false ? "Unavailable" : "";
    });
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
    closeAttachMenu();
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
        const card = addMediaGenerationCard(
            data.generation,
            submittedMode,
            data.generation.error_code === "media_provider_not_configured",
        );
        if (data.generation.job_id && !mediaJobIsTerminal(data.generation.status)) {
            pollMediaGeneration(data.generation.job_id, card);
        }
        resetComposerAfterAcceptedMediaSend();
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
function isMobileKeyboardLayout() {
    return window.innerWidth <= 768;
}

function setMobileKeyboardState(nextState) {
    const stateChanged = mobileKeyboardState !== nextState;
    if (!stateChanged && document.documentElement.dataset.mobileKeyboardState === nextState) {
        return false;
    }
    mobileKeyboardState = nextState;
    if (stateChanged) {
        mobileViewportGeneration += 1;
        mobileViewportStateStability = null;
    }
    mobileViewportTransitionActive = nextState === MOBILE_KEYBOARD_STATE.OPENING
        || nextState === MOBILE_KEYBOARD_STATE.DISMISSING;
    document.documentElement.dataset.mobileKeyboardState = nextState;
    if (stateChanged && viewportTraceActive) {
        recordViewportTrace("STATE_CHANGE", null, { nextState });
    }
    if (stateChanged) recordViewportDebugEvent(nextState.toUpperCase());
    return stateChanged;
}

function viewportTraceNumber(value) {
    return Number.isFinite(Number(value)) ? Math.round(Number(value) * 100) / 100 : null;
}

function viewportTraceRect(selector) {
    const element = document.querySelector(selector);
    if (!element) return null;
    const rect = element.getBoundingClientRect();
    const viewportOffsetTop = Number(window.visualViewport?.offsetTop) || 0;
    return {
        top: viewportTraceNumber(rect.top),
        bottom: viewportTraceNumber(rect.bottom),
        height: viewportTraceNumber(rect.height),
        // `top` is relative to the visual viewport. These layout coordinates
        // make a VisualViewport pan distinguishable from an app-root move.
        layoutTop: viewportTraceNumber(rect.top + viewportOffsetTop),
        layoutBottom: viewportTraceNumber(rect.bottom + viewportOffsetTop),
    };
}

function viewportTraceEntries() {
    const start = (viewportTraceWriteIndex - viewportTraceEventCount + VIEWPORT_TRACE_CAPACITY)
        % VIEWPORT_TRACE_CAPACITY;
    return Array.from({ length: viewportTraceEventCount }, function (_, offset) {
        return viewportTraceEvents[(start + offset) % VIEWPORT_TRACE_CAPACITY];
    });
}

function createViewportTraceSessionId() {
    if (window.crypto?.randomUUID) {
        return `viewport-${window.crypto.randomUUID()}`;
    }
    return `viewport-${Date.now().toString(36)}-${Math.round(performance.now() * 1000).toString(36)}-${Math.random().toString(36).slice(2, 10)}`;
}

function discardViewportTraceSession() {
    viewportTraceActive = false;
    viewportTraceEvents = null;
    viewportTraceWriteIndex = 0;
    viewportTraceEventCount = 0;
    viewportTraceAnchorReconciled = false;
    viewportTraceSessionId = null;
    viewportTraceSessionStartedAt = null;
    viewportTraceBrandTapTimes = [];
}

function startViewportTraceSession() {
    if (!VIEWPORT_DIAGNOSTICS_ENABLED) return false;
    // A session never retains a serialized payload: every export is built
    // from this new ring buffer after TRACE_STOP has been recorded.
    discardViewportTraceSession();
    viewportTraceEvents = new Array(VIEWPORT_TRACE_CAPACITY);
    viewportTraceSessionId = createViewportTraceSessionId();
    viewportTraceSessionStartedAt = new Date().toISOString();
    viewportTraceActive = true;
    recordViewportTrace("TRACE_START");
    return true;
}

function stopViewportTraceSession() {
    if (!viewportTraceActive) return false;
    recordViewportTrace("TRACE_STOP");
    viewportTraceActive = false;
    viewportTraceBrandTapTimes = [];
    return true;
}

function recordViewportTrace(source, sample = null, details = null, includeLayout = false) {
    if (!viewportTraceActive) return;
    const viewport = window.visualViewport;
    const geometry = sample?.geometry || getMobileVisibleViewportGeometry(viewport);
    const baseline = mobileViewportTransitionBaseline;
    const acceptedGeometry = lastAcceptedMobileViewportGeometry;
    const root = document.documentElement;
    const entry = {
        t: viewportTraceNumber(performance.now()),
        source,
        state: mobileKeyboardState,
        generation: mobileViewportGeneration,
        sequence: sample?.sequence ?? null,
        sampleSource: sample?.eventName || null,
        vv: {
            offsetTop: viewportTraceNumber(viewport?.offsetTop),
            height: viewportTraceNumber(viewport?.height),
            width: viewportTraceNumber(viewport?.width),
            pageTop: viewportTraceNumber(viewport?.pageTop),
            scale: viewportTraceNumber(viewport?.scale),
        },
        window: {
            innerHeight: viewportTraceNumber(window.innerHeight),
            clientHeight: viewportTraceNumber(root.clientHeight),
        },
        inset: viewportTraceNumber(sample?.inset ?? (geometry ? getKeyboardInset(geometry) : null)),
        decision: details?.accepted === undefined ? null : Boolean(details.accepted),
        reason: details?.reason || null,
        baseline: baseline ? { top: viewportTraceNumber(baseline.top), height: viewportTraceNumber(baseline.height) } : null,
        lastAccepted: acceptedGeometry ? {
            top: viewportTraceNumber(acceptedGeometry.top),
            height: viewportTraceNumber(acceptedGeometry.height),
        } : null,
        frame: {
            top: root.style.getPropertyValue("--veyro-vv-top") || null,
            left: root.style.getPropertyValue("--veyro-vv-left") || null,
            height: root.style.getPropertyValue("--veyro-vv-height") || null,
            width: root.style.getPropertyValue("--veyro-vv-width") || null,
            bottom: root.style.getPropertyValue("--veyro-vv-bottom") || null,
        },
    };
    if (details?.nextState) entry.nextState = details.nextState;
    if (details?.applied !== undefined) entry.appliedSample = Boolean(details.applied);
    if (details?.rawEventSource) {
        entry.rawEvent = {
            source: details.rawEventSource,
            geometry: details.rawGeometry ? {
                top: viewportTraceNumber(details.rawGeometry.top),
                left: viewportTraceNumber(details.rawGeometry.left),
                height: viewportTraceNumber(details.rawGeometry.height),
                width: viewportTraceNumber(details.rawGeometry.width),
            } : null,
            queuedGeometry: details.queuedGeometry ? {
                top: viewportTraceNumber(details.queuedGeometry.top),
                left: viewportTraceNumber(details.queuedGeometry.left),
                height: viewportTraceNumber(details.queuedGeometry.height),
                width: viewportTraceNumber(details.queuedGeometry.width),
            } : null,
        };
    }
    if (details?.appliedFrameGeometry) {
        entry.frameApplication = {
            top: viewportTraceNumber(details.appliedFrameGeometry.top),
            left: viewportTraceNumber(details.appliedFrameGeometry.left),
            height: viewportTraceNumber(details.appliedFrameGeometry.height),
            width: viewportTraceNumber(details.appliedFrameGeometry.width),
            queuedForMs: viewportTraceNumber(details.queuedForMs),
        };
    }
    if (includeLayout || viewportTraceActive) {
        entry.rects = {
            app: viewportTraceRect(".app"),
            topbar: viewportTraceRect(".topbar"),
            composer: viewportTraceRect(".composer-region"),
            chat: viewportTraceRect("#chat"),
        };
        entry.chat = {
            scrollTop: viewportTraceNumber(chat?.scrollTop),
            scrollHeight: viewportTraceNumber(chat?.scrollHeight),
            clientHeight: viewportTraceNumber(chat?.clientHeight),
            anchorReconciled: viewportTraceAnchorReconciled,
        };
    }
    viewportTraceEvents[viewportTraceWriteIndex] = entry;
    viewportTraceWriteIndex = (viewportTraceWriteIndex + 1) % VIEWPORT_TRACE_CAPACITY;
    viewportTraceEventCount = Math.min(viewportTraceEventCount + 1, VIEWPORT_TRACE_CAPACITY);
}

function viewportTracePayload() {
    const exportedAt = new Date().toISOString();
    const events = viewportTraceEntries();
    return JSON.stringify({
        version: VIEWPORT_TRACE_VERSION,
        traceSessionId: viewportTraceSessionId,
        sessionStartedAt: viewportTraceSessionStartedAt,
        capturedAt: exportedAt,
        exportedAt,
        eventCount: events.length,
        userAgent: navigator.userAgent,
        url: window.location.href,
        events,
    });
}

async function copyViewportTracePayload(payload) {
    if (navigator.clipboard?.writeText && window.isSecureContext) {
        try {
            await navigator.clipboard.writeText(payload);
            return true;
        } catch (error) {
            // The post-capture fallback below remains user initiated.
        }
    }
    const fallback = document.createElement("textarea");
    fallback.value = payload;
    fallback.setAttribute("readonly", "");
    fallback.setAttribute("aria-hidden", "true");
    fallback.style.cssText = "position:fixed;opacity:0;pointer-events:none;";
    document.body.appendChild(fallback);
    fallback.select();
    let copied = false;
    try {
        copied = document.execCommand("copy");
    } catch (error) {
        copied = false;
    }
    fallback.remove();
    return copied;
}

function exportViewportTrace() {
    if (
        !VIEWPORT_DIAGNOSTICS_ENABLED
        ||
        viewportTraceActive
        || viewportTraceExportInFlight
        || !viewportTraceEvents
        || !viewportTraceSessionId
        || !viewportTraceSessionStartedAt
    ) return;
    viewportTraceExportInFlight = true;
    const payload = viewportTracePayload();
    copyViewportTracePayload(payload).then(function (copied) {
        if (copied) {
            showSkillsPanelNotice(document.getElementById("sidebarBrandName"), "Viewport trace copied.");
            discardViewportTraceSession();
        } else {
            window.prompt("Copy viewport trace JSON:", payload);
        }
    }).finally(function () {
        viewportTraceExportInFlight = false;
    });
}

function initialiseViewportTraceExport() {
    if (!VIEWPORT_DIAGNOSTICS_ENABLED) return;
    const brand = document.getElementById("sidebarBrandName");
    if (!brand) return;
    // This non-interactive diagnostic target may receive rapid taps on iOS.
    // Limit only its gesture recognition so the trace trigger cannot invoke
    // Safari's double-tap zoom; pinch zoom and the rest of the page remain untouched.
    brand.style.touchAction = "manipulation";

    const handleViewportTraceTap = function () {
        const now = performance.now();
        viewportTraceBrandTapTimes = viewportTraceBrandTapTimes.filter(function (time) {
            return now - time <= 1600;
        });
        viewportTraceBrandTapTimes.push(now);
        if (viewportTraceBrandTapTimes.length < 5) return;
        viewportTraceBrandTapTimes = [];
        if (viewportTraceExportInFlight) return;
        if (viewportTraceActive) {
            if (stopViewportTraceSession()) exportViewportTrace();
            return;
        }
        startViewportTraceSession();
        showSkillsPanelNotice(brand, "Viewport trace started.");
    };

    brand.addEventListener(window.PointerEvent ? "pointerup" : "touchend", handleViewportTraceTap);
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
        visibleTop: rootStyle.getPropertyValue("--veyro-vv-top").trim() || "0px",
        visibleHeight: rootStyle.getPropertyValue("--veyro-vv-height").trim() || "fallback",
        visibleWidth: rootStyle.getPropertyValue("--veyro-vv-width").trim() || "fallback",
        visibleViewportShell: document.documentElement.classList.contains("veyro-visible-frame"),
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
        generation: mobileViewportGeneration,
        sampleSequence: mobileViewportSampleSequence,
        historyOpen: Boolean(historyPanel && !historyPanel.hidden),
        sidebarOpen: Boolean(sidebar?.classList.contains("mobile-open")),
    });
    if (viewportDebugEvents.length > VIEWPORT_DEBUG_EVENT_LIMIT) {
        viewportDebugEvents = viewportDebugEvents.slice(-VIEWPORT_DEBUG_EVENT_LIMIT);
    }
}

function recordViewportSampleDecision(sample, accepted, rejectReason = null) {
    if (!VIEWPORT_DEBUG_ENABLED || !sample) return;
    viewportDebugEvents.push({
        name: sample.eventName,
        delta: Math.round(performance.now() - viewportDebugStartedAt),
        generation: sample.generation,
        sampleSequence: sample.sequence,
        keyboardState: sample.keyboardState,
        vvHeight: Math.round(sample.geometry?.height || 0),
        vvOffsetTop: Math.round(sample.geometry?.top || 0),
        effectiveBottom: Math.round(sample.effectiveBottom || 0),
        innerHeight: Math.round(sample.innerHeight || 0),
        accepted,
        rejectReason,
        frameHeight: document.documentElement.style.getPropertyValue("--veyro-vv-height") || null,
        activeElementType: document.activeElement?.tagName || "none",
        historyOpen: Boolean(historyPanel && !historyPanel.hidden),
        sidebarOpen: Boolean(sidebar?.classList.contains("mobile-open")),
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
        return `${entry.delta}ms ${entry.name} g=${entry.generation} s=${entry.sampleSequence} y=${entry.windowScrollY} vv=${entry.vvOffsetTop}/${entry.vvPageTop}/${entry.vvHeight} comp=${entry.composerTop} head=${entry.headerTop}`;
    });
    viewportDebugPanel.textContent = [
        `state: ${mobileKeyboardState} active: ${geometry.activeElement}`,
        `window: h=${geometry.innerHeight} y=${geometry.windowScrollY} root=${geometry.rootScrollTop} body=${geometry.bodyScrollTop}`,
        `vv: h=${geometry.vvHeight} w=${geometry.vvWidth} off=${geometry.vvOffsetTop}/${geometry.vvOffsetLeft} page=${geometry.vvPageTop}/${geometry.vvPageLeft} scale=${geometry.vvScale}`,
        `css: frame=${geometry.visibleViewportShell} top=${geometry.visibleTop} h=${geometry.visibleHeight} w=${geometry.visibleWidth} keyboard=${geometry.keyboardOffset} composer=${geometry.composerHeight} app=${geometry.appCssHeight} main=${geometry.mainCssHeight} orientation=${geometry.orientation}`,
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

window.__veyroViewportDebugDump = function () {
    return viewportDebugEvents.map(function (entry) { return { ...entry }; });
};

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

function resetMobileVisibleFrame() {
    cancelMobileVisibleFrameWrite();
    const root = document.documentElement;
    if (root.classList.contains("veyro-visible-frame")) {
        root.classList.remove("veyro-visible-frame");
    }
    [
        "--veyro-vv-top",
        "--veyro-vv-left",
        "--veyro-vv-height",
        "--veyro-vv-width",
        "--veyro-vv-bottom",
    ].forEach(function (property) {
        if (root.style.getPropertyValue(property)) root.style.removeProperty(property);
    });
    lastAppliedMobileVisibleFrame = null;
    lastMeasuredMobileViewportWidth = null;
    pendingMobileVisibleFrameHeightChanged = false;
    lastAppliedComposerHeight = null;
    lastMeasuredMobileComposerVersion = -1;
    lastAcceptedMobileViewportGeometry = null;
    mobileViewportTransitionBaseline = null;
    pendingSuspiciousMobileViewportSample = null;
    mobileViewportStateStability = null;
}

function formatMobileViewportCssPx(value) {
    return `${Math.round(value * 100) / 100}px`;
}

function getMobileVisualViewportScale(viewport) {
    const scale = Number(viewport?.scale);
    return Number.isFinite(scale) && scale > 0 ? scale : 1;
}

function getNormalizedMobileVisualViewportHeight(viewport) {
    const height = Number(viewport?.height);
    if (!Number.isFinite(height) || height <= 0) return 0;
    return height * getMobileVisualViewportScale(viewport);
}

function getMobileKeyboardLayoutHeight() {
    return Math.max(
        window.innerHeight || 0,
        document.documentElement.clientHeight || 0,
        mobileClosedViewportHeight || 0,
    );
}

function getMobileVisibleViewportGeometry(viewport) {
    if (!viewport || !Number.isFinite(viewport.height) || viewport.height <= 0) {
        return null;
    }
    const scale = getMobileVisualViewportScale(viewport);
    const offsetTop = Number(viewport.offsetTop);
    const offsetLeft = Number(viewport.offsetLeft);
    return {
        // This is intentionally the raw, current VisualViewport rectangle.
        // Keyboard state validation never gates frame geometry.
        top: Number.isFinite(offsetTop) ? offsetTop : 0,
        left: Number.isFinite(offsetLeft) ? offsetLeft : 0,
        height: Number(viewport.height),
        width: Number(viewport.width || window.innerWidth),
        scale,
        normalizedHeight: Number(viewport.height) * scale,
    };
}

function syncMobileVisibleFrame(viewport = window.visualViewport, geometry = getMobileVisibleViewportGeometry(viewport)) {
    if (!isMobileKeyboardLayout() || !geometry) {
        resetMobileVisibleFrame();
        return { changed: false, heightChanged: false, widthChanged: false };
    }

    const previous = lastAppliedMobileVisibleFrame;
    const changed = !previous || ["top", "left", "height", "width"].some(function (key) {
        return Math.abs(geometry[key] - previous[key]) >= MOBILE_VIEWPORT_GEOMETRY_TOLERANCE;
    });
    const heightChanged = !previous
        || Math.abs(geometry.height - previous.height) >= MOBILE_VIEWPORT_GEOMETRY_TOLERANCE;
    const widthChanged = !previous
        || Math.abs(geometry.width - previous.width) >= MOBILE_VIEWPORT_GEOMETRY_TOLERANCE;
    if (!changed) {
        if (VIEWPORT_DEBUG_ENABLED) mobileViewportDebugCounters.geometrySkips += 1;
        return { changed: false, heightChanged: false, widthChanged: false };
    }

    // The application root remains in the layout viewport. Only this nested
    // The frame tracks the raw VisualViewport rectangle, once per animation
    // frame and without keyboard-state validation, so a pure Safari pan
    // cannot resize chat.
    const root = document.documentElement;
    root.classList.add("veyro-visible-frame");
    const properties = {
        "--veyro-vv-top": geometry.top,
        "--veyro-vv-left": geometry.left,
        "--veyro-vv-height": geometry.height,
        "--veyro-vv-width": geometry.width,
        "--veyro-vv-bottom": geometry.top + geometry.height,
    };
    Object.entries(properties).forEach(function ([property, value]) {
        const cssValue = formatMobileViewportCssPx(value);
        if (root.style.getPropertyValue(property) !== cssValue) {
            root.style.setProperty(property, cssValue);
        }
    });
    lastAppliedMobileVisibleFrame = geometry;
    if (VIEWPORT_DEBUG_ENABLED) mobileViewportDebugCounters.geometryWrites += 1;
    return { changed: true, heightChanged, widthChanged };
}

function cancelMobileVisibleFrameWrite() {
    if (mobileVisibleFrameWriteRaf !== null) {
        window.cancelAnimationFrame(mobileVisibleFrameWriteRaf);
        mobileVisibleFrameWriteRaf = null;
    }
    pendingMobileVisibleFrameGeometry = null;
}

function scheduleMobileVisibleFrameWrite(sample) {
    if (!sample?.geometry) return;
    // Replace, rather than append: a browser paint may observe only the most
    // recent raw VisualViewport rectangle from this animation-frame batch.
    pendingMobileVisibleFrameGeometry = {
        geometry: sample.geometry,
        eventName: sample.eventName,
        generation: sample.generation,
        sequence: sample.sequence,
        queuedAt: performance.now(),
    };
    if (mobileVisibleFrameWriteRaf !== null) return;
    mobileVisibleFrameWriteRaf = window.requestAnimationFrame(function () {
        mobileVisibleFrameWriteRaf = null;
        const pending = pendingMobileVisibleFrameGeometry;
        pendingMobileVisibleFrameGeometry = null;
        if (!pending || pending.generation !== mobileViewportGeneration || !isMobileKeyboardLayout()) {
            return;
        }
        const frameUpdate = syncMobileVisibleFrame(window.visualViewport, pending.geometry);
        if (frameUpdate.heightChanged) pendingMobileVisibleFrameHeightChanged = true;
        if (viewportTraceActive) {
            recordViewportTrace("FRAME_GEOMETRY_APPLIED", null, {
                rawEventSource: pending.eventName,
                appliedFrameGeometry: pending.geometry,
                queuedForMs: performance.now() - pending.queuedAt,
            }, true);
        }
    });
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
    if (viewportTraceActive) viewportTraceAnchorReconciled = true;
    chatWasNearLatest = true;
    return true;
}

function beginMobileKeyboardDismissal({ blurComposer = true } = {}) {
    if (!isMobileKeyboardLayout()) return;
    mobileKeyboardOpenAnchor = null;
    setMobileKeyboardState(MOBILE_KEYBOARD_STATE.DISMISSING);
    mobileViewportTransitionBaseline = getMobileVisibleViewportGeometry(window.visualViewport);
    pendingSuspiciousMobileViewportSample = null;
    cancelScheduledMobileViewportSync();
    cancelMobileViewportPostRender();
    resetMobileViewportHeight();
    if (blurComposer && document.activeElement === input) {
        input.blur();
    }
}

function cancelScheduledMobileViewportSync() {
    if (mobileViewportSyncFrame !== null) {
        window.cancelAnimationFrame(mobileViewportSyncFrame);
        mobileViewportSyncFrame = null;
    }
    pendingMobileViewportSample = null;
    cancelMobileVisibleFrameWrite();
    pendingMobileVisibleFrameHeightChanged = false;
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
        if (mobileViewportTransitionActive) return;
        if (pendingNonessentialChatScroll) {
            pendingNonessentialChatScroll = false;
            scrollChatToLatest();
        }
        scheduleJumpToLatestStateUpdate();
    });
}

function scheduleMobileViewportSync(eventName = "SYNC") {
    if (!isMobileKeyboardLayout()) {
        cancelScheduledMobileViewportSync();
        resetMobileViewportHeight();
        mobileClosedViewportHeight = 0;
        resetMobileVisibleFrame();
        return;
    }
    if (VIEWPORT_DEBUG_ENABLED) mobileViewportDebugCounters.events += 1;
    pendingMobileViewportSample = captureMobileViewportSample(eventName);
    if (viewportTraceActive) recordViewportTrace(eventName, pendingMobileViewportSample);
    if (viewportTraceActive) {
        recordViewportTrace("RAW_EVENT_GEOMETRY", pendingMobileViewportSample, {
            rawEventSource: eventName,
            rawGeometry: pendingMobileViewportSample.geometry,
            queuedGeometry: pendingMobileViewportSample.geometry,
        });
    }
    recordViewportDebugEvent(eventName);
    scheduleMobileVisibleFrameWrite(pendingMobileViewportSample);
    if (mobileViewportSyncFrame !== null) return;
    mobileViewportSyncFrame = window.requestAnimationFrame(function () {
        mobileViewportSyncFrame = null;
        const sample = pendingMobileViewportSample;
        pendingMobileViewportSample = null;
        sample.visibleFrameHeightChanged = pendingMobileVisibleFrameHeightChanged;
        pendingMobileVisibleFrameHeightChanged = false;
        const decision = mobileViewportSampleDecision(sample);
        if (viewportTraceActive) {
            recordViewportTrace("RAF_DECISION", sample, decision);
        }
        recordViewportSampleDecision(sample, decision.accepted, decision.reason);
        if (!decision.accepted) {
            // The raw frame was already applied. Carry a real height change
            // forward to the confirmed state sample so anchoring still runs;
            // a following pure pan must never manufacture this flag.
            if (sample.visibleFrameHeightChanged) {
                pendingMobileVisibleFrameHeightChanged = true;
            }
            recordViewportDebugEvent("STALE_VIEWPORT_SAMPLE");
            if (decision.reason === "opposite_direction_unconfirmed") {
                scheduleMobileViewportSync("STABILITY_CONFIRMATION");
            }
            return;
        }
        mobileViewportRenderVersion += 1;
        if (VIEWPORT_DEBUG_ENABLED) mobileViewportDebugCounters.renders += 1;
        if (viewportTraceActive) {
            viewportTraceAnchorReconciled = false;
            recordViewportTrace("RAF_APPLY_PRE", sample, decision, true);
        }
        const applied = syncMobileViewportHeight(sample);
        if (viewportTraceActive) {
            recordViewportTrace("RAF_APPLY_POST", sample, { ...decision, applied }, true);
        }
        if (applied && sample.sequence > lastAppliedMobileViewportSampleSequence) {
            lastAppliedMobileViewportSampleSequence = sample.sequence;
            lastAcceptedMobileViewportGeometry = sample.geometry;
            pendingSuspiciousMobileViewportSample = null;
        }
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

function composerHasSendableContent() {
    if (!input) return false;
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

function hasValidComposerSendDraft() {
    return !askInFlight && composerHasSendableContent();
}

function speechPrimaryActionState() {
    const speech = window.VeyroSpeechToText;
    const state = typeof speech?.state === "function" ? speech.state() : "idle";
    if (state === "listening" || state === "paused") return "recording";
    if (state === "finalizing" || state === "processing") return "finalizing";
    return null;
}

function activateSpeechPrimaryAction() {
    if (speechPrimaryActionState() !== "recording") return false;
    closeMessageActionMenu();
    return window.VeyroSpeechToText?.finishAndSend?.() === true;
}

// Phase 6 integration point. Voice conversation/TTS is intentionally separate
// from the existing speech-to-text microphone and is supplied by a later step.
function handleVoiceEntry() {
    const openVoiceMode = window.VeyroVoiceMode?.open;
    if (typeof openVoiceMode !== "function") return false;
    return openVoiceMode.call(window.VeyroVoiceMode) !== false;
}

function handleSendButtonPointerDown(event) {
    const speechAction = speechPrimaryActionState();
    if (speechAction === "recording") {
        pendingTouchSendCompatibilityClick = false;
        pendingMobileCompactPrimaryClick = false;
        if (event.type === "pointerdown" && isMobileCompactPrimaryActionLayout()) {
            beginMobileCompactPrimaryGesture(event);
        }
        // Normal and desktop Compact keep ordinary click activation. Mobile
        // Compact uses the same hold timer: tap sends, hold exposes Pause/X.
        return;
    }
    if (speechAction === "finalizing") {
        pendingTouchSendCompatibilityClick = false;
        pendingMobileCompactPrimaryClick = false;
        event.preventDefault();
        return;
    }
    if (event.type === "pointerdown" && isMobileCompactPrimaryActionLayout()) {
        beginMobileCompactPrimaryGesture(event);
        return;
    }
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
    if (pendingMobileCompactPrimaryClick && event.detail !== 0) {
        pendingMobileCompactPrimaryClick = false;
        event.preventDefault();
        return;
    }
    const speechAction = speechPrimaryActionState();
    if (speechAction === "recording") {
        pendingTouchSendCompatibilityClick = false;
        pendingMobileCompactPrimaryClick = false;
        event.preventDefault();
        activateSpeechPrimaryAction();
        return;
    }
    if (speechAction === "finalizing") {
        event.preventDefault();
        return;
    }
    if (pendingTouchSendCompatibilityClick && event.detail !== 0) {
        pendingTouchSendCompatibilityClick = false;
        event.preventDefault();
        return;
    }
    pendingTouchSendCompatibilityClick = false;
    if (isMobileCompactPrimaryActionLayout()) {
        pendingMobileCompactPrimaryClick = false;
        event.preventDefault();
        activateMobileCompactPrimaryAction();
        return;
    }
    const primaryAction = primaryComposerActionState();
    if (primaryAction === "voice") {
        event.preventDefault();
        handleVoiceEntry();
        return;
    }
    if (primaryAction === "sending") {
        event.preventDefault();
        if (activeAskRequest && !activeAskRequest.voiceStreamRequested) {
            abortActiveAskRequest();
        }
        return;
    }
    if (primaryAction === "finalizing") {
        event.preventDefault();
        return;
    }
    closeMessageActionMenu();
    sendMessage();
}

function isCompactPrimaryActionLayout() {
    return Boolean(
        sendBtn
        && mobileCompactActionCluster
        && document.documentElement.dataset.composerMode === "compact"
    );
}

function isMobileCompactPrimaryActionLayout() {
    return Boolean(
        isCompactPrimaryActionLayout()
        && window.matchMedia("(max-width: 768px)").matches
    );
}

function primaryComposerActionState() {
    const speechAction = speechPrimaryActionState();
    if (speechAction) return speechAction;
    if (askInFlight || sendBtn?.classList.contains("is-sending") || sendBtn?.disabled) return "sending";
    if (isMediaComposerMode()) return "media";
    return composerHasSendableContent() ? "send" : "voice";
}

function schedulePrimaryComposerActionUpdate() {
    if (primaryComposerActionUpdateQueued) return;
    primaryComposerActionUpdateQueued = true;
    const run = function () {
        primaryComposerActionUpdateQueued = false;
        renderPrimaryComposerAction();
    };
    if (typeof queueMicrotask === "function") queueMicrotask(run);
    else Promise.resolve().then(run);
}

function renderPrimaryComposerAction() {
    if (!sendBtn || !mobileCompactActionCluster) return;
    const icon = sendBtn.querySelector("i");
    const compact = isCompactPrimaryActionLayout();
    const state = primaryComposerActionState();

    if (!compact) {
        if (mobileCompactActionCluster.dataset.mobileCompactActive === "true") {
            closeMobileCompactActionRail();
            delete mobileCompactActionCluster.dataset.mobileCompactActive;
        }
        delete mobileCompactActionCluster.dataset.primaryAction;
    } else {
        mobileCompactActionCluster.dataset.mobileCompactActive = "true";
        mobileCompactActionCluster.dataset.primaryAction = state;
    }

    sendBtn.dataset.primaryAction = state;
    if (state === "sending" && activeAskRequest && !activeAskRequest.voiceStreamRequested) {
        sendBtn.dataset.streamStoppable = "true";
    } else {
        delete sendBtn.dataset.streamStoppable;
    }

    if (state === "voice") {
        sendBtn.title = "Open Voice mode";
        sendBtn.setAttribute("aria-label", "Open Voice mode");
        sendBtn.removeAttribute("aria-disabled");
        if (icon) icon.className = "fa-solid fa-wave-square";
        return;
    }

    if (state === "recording" || state === "finalizing") {
        sendBtn.title = state === "recording"
            ? "Finish recording and send"
            : "Finishing speech";
        sendBtn.setAttribute("aria-label", sendBtn.title);
        if (state === "finalizing") sendBtn.setAttribute("aria-disabled", "true");
        else sendBtn.removeAttribute("aria-disabled");
        if (icon) icon.className = state === "recording"
            ? "fa-solid fa-stop"
            : "fa-solid fa-hourglass-half";
        return;
    }

    sendBtn.removeAttribute("aria-disabled");
    if (icon) icon.className = "fa-solid fa-paper-plane";
    if (state === "sending") {
        const stoppable = sendBtn.dataset.streamStoppable === "true";
        sendBtn.title = stoppable ? "Stop generating" : "Sending message";
        sendBtn.setAttribute("aria-label", sendBtn.title);
        if (icon && stoppable) icon.className = "fa-solid fa-stop";
    } else {
        sendBtn.title = state === "media"
            ? `Generate ${mediaModeLabel(composerMode)}`
            : "Send message";
        sendBtn.setAttribute("aria-label", sendBtn.title);
    }
}

function setMobileCompactGestureState(state) {
    if (!mobileCompactActionCluster || !mobileCompactActionRail || !sendBtn) return;
    mobileCompactActionCluster.dataset.gestureState = state;
    const open = state === "rail-open" || state === "selecting";
    mobileCompactActionRail.setAttribute("aria-hidden", String(!open));
    sendBtn.setAttribute("aria-expanded", String(open));
    mobileCompactActionRail.querySelectorAll("[data-mobile-compact-quick-action]").forEach(function (control) {
        control.tabIndex = open && !control.disabled ? 0 : -1;
    });
}

function openMobileCompactActionRail({ focus = false } = {}) {
    if (!isMobileCompactPrimaryActionLayout()) return;
    setMobileCompactGestureState("rail-open");
    if (focus) {
        mobileCompactActionRail?.querySelector("[data-mobile-compact-quick-action]:not(:disabled)")?.focus();
    }
}

function closeMobileCompactActionRail({ restoreFocus = false } = {}) {
    if (!mobileCompactActionCluster) return;
    mobileCompactActionRail?.querySelectorAll(".is-selected").forEach(function (control) {
        control.classList.remove("is-selected");
    });
    setMobileCompactGestureState("idle");
    if (restoreFocus) sendBtn?.focus({ preventScroll: true });
}

function invokeMobileCompactQuickAction(action) {
    if (!action) return false;
    const source = document.querySelector(`[data-composer-quick-action-source="${action}"]`);
    if (!source || source.matches(":disabled, [aria-disabled='true']")) return false;
    source.click();
    return true;
}

function activateMobileCompactPrimaryAction() {
    const state = primaryComposerActionState();
    if (state === "recording") return activateSpeechPrimaryAction();
    if (state === "voice") return handleVoiceEntry();
    if (state === "sending" && activeAskRequest && !activeAskRequest.voiceStreamRequested) {
        abortActiveAskRequest();
        return true;
    }
    if (state !== "send" && state !== "media") return false;
    closeMessageActionMenu();
    sendMessage();
    beginSendButtonKeyboardDismissal();
    return true;
}

function beginMobileCompactPrimaryGesture(event) {
    if (!isMobileCompactPrimaryActionLayout() || event.button !== 0) return;
    cancelMobileCompactPrimaryGesture();
    pendingTouchSendCompatibilityClick = false;
    pendingMobileCompactPrimaryClick = false;
    mobileCompactPrimaryGesture = {
        pointerId: event.pointerId,
        railOpened: false,
        selectedAction: null,
        holdTimer: null,
    };
    setMobileCompactGestureState("holding");
    try {
        sendBtn.setPointerCapture(event.pointerId);
    } catch (_error) {
        // Capture is a gesture robustness enhancement, not a requirement for tap.
    }
    mobileCompactPrimaryGesture.holdTimer = window.setTimeout(function () {
        if (!mobileCompactPrimaryGesture || mobileCompactPrimaryGesture.pointerId !== event.pointerId) return;
        mobileCompactPrimaryGesture.railOpened = true;
        openMobileCompactActionRail();
    }, MOBILE_COMPACT_PRIMARY_HOLD_MS);
    event.preventDefault();
}

function mobileCompactQuickActionAtPoint(clientX, clientY) {
    const target = document.elementFromPoint(clientX, clientY);
    const control = target?.closest?.("[data-mobile-compact-quick-action]");
    return mobileCompactActionRail?.contains(control) ? control : null;
}

function updateMobileCompactGestureSelection(control) {
    if (!mobileCompactPrimaryGesture || !mobileCompactActionRail) return;
    mobileCompactActionRail.querySelectorAll("[data-mobile-compact-quick-action]").forEach(function (candidate) {
        candidate.classList.toggle("is-selected", candidate === control);
    });
    mobileCompactPrimaryGesture.selectedAction = control?.dataset.mobileCompactQuickAction || null;
    setMobileCompactGestureState(control ? "selecting" : "rail-open");
}

function handleMobileCompactPrimaryPointerMove(event) {
    const gesture = mobileCompactPrimaryGesture;
    if (!gesture || event.pointerId !== gesture.pointerId || !gesture.railOpened) return;
    updateMobileCompactGestureSelection(mobileCompactQuickActionAtPoint(event.clientX, event.clientY));
    event.preventDefault();
}

function finishMobileCompactPrimaryGesture(event, cancelled = false) {
    const gesture = mobileCompactPrimaryGesture;
    if (!gesture || (event?.pointerId !== undefined && event.pointerId !== gesture.pointerId)) return;
    if (gesture.holdTimer) window.clearTimeout(gesture.holdTimer);
    const railOpened = gesture.railOpened;
    const selectedAction = cancelled ? null : gesture.selectedAction;
    const pointerId = gesture.pointerId;
    mobileCompactPrimaryGesture = null;
    closeMobileCompactActionRail();
    if (sendBtn?.hasPointerCapture?.(pointerId)) sendBtn.releasePointerCapture(pointerId);
    if (cancelled) return;
    pendingMobileCompactPrimaryClick = true;
    if (railOpened) {
        if (selectedAction) invokeMobileCompactQuickAction(selectedAction);
        return;
    }
    activateMobileCompactPrimaryAction();
}

function handleMobileCompactPrimaryPointerUp(event) {
    if (!mobileCompactPrimaryGesture) return;
    event.preventDefault();
    finishMobileCompactPrimaryGesture(event);
}

function cancelMobileCompactPrimaryGesture(event) {
    if (!mobileCompactPrimaryGesture) return;
    finishMobileCompactPrimaryGesture(event, true);
}

function handleMobileCompactPrimaryKeydown(event) {
    if (!isMobileCompactPrimaryActionLayout()) return;
    if (event.key === "ArrowUp") {
        event.preventDefault();
        openMobileCompactActionRail({ focus: true });
    } else if (event.key === "Escape") {
        event.preventDefault();
        closeMobileCompactActionRail();
    }
}

if (sendBtn && window.MutationObserver) {
    new MutationObserver(schedulePrimaryComposerActionUpdate).observe(sendBtn, {
        attributes: true,
        attributeFilter: ["class", "disabled"],
    });
}
addMediaQueryChangeListener(
    window.matchMedia("(max-width: 768px)"),
    schedulePrimaryComposerActionUpdate,
);
document.addEventListener("veyro:speech-statechange", schedulePrimaryComposerActionUpdate);
schedulePrimaryComposerActionUpdate();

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

function markMobileComposerLayoutDirty(eventName) {
    mobileComposerMeasurementVersion += 1;
    scheduleMobileViewportSync(eventName);
}

function isChatNearLatest() {

    if (!chat) {
        return false;
    }

    return getChatDistanceFromLatest() <= CHAT_LATEST_THRESHOLD_PX;

}

function getKeyboardInset(viewport, layoutHeightOverride = null) {
    // Safari may pan the VisualViewport by the same distance that the
    // keyboard shrinks it. OffsetTop therefore belongs only to visible-frame
    // compensation; keyboard occlusion is the normalized height reduction.
    const layoutHeight = layoutHeightOverride ?? getMobileKeyboardLayoutHeight();
    const normalizedVisualHeight = getNormalizedMobileVisualViewportHeight(viewport);
    const inset = Math.round(Math.max(0, layoutHeight - normalizedVisualHeight));

    if (inset < 40) {
        return 0;
    }

    return inset;

}

function mobileViewportSampleMatchesClosedHeight(sample) {
    return Boolean(
        sample
        && sample.layoutHeight > 0
        && Math.abs(sample.normalizedHeight - sample.layoutHeight) <= MOBILE_VIEWPORT_CLOSED_HEIGHT_TOLERANCE
    );
}

function mobileViewportSampleHasStableSize(sample) {
    if (!sample?.geometry) return false;
    const previous = mobileViewportStateStability;
    const compatible = Boolean(
        previous
        && previous.generation === sample.generation
        && previous.keyboardState === sample.keyboardState
        && Math.abs(previous.normalizedHeight - sample.normalizedHeight) < MOBILE_VIEWPORT_STATE_STABILITY_TOLERANCE
        && Math.abs(previous.width - sample.geometry.width) < MOBILE_VIEWPORT_STATE_STABILITY_TOLERANCE
        && Math.abs(previous.scale - sample.geometry.scale) < 0.02
    );
    mobileViewportStateStability = {
        generation: sample.generation,
        keyboardState: sample.keyboardState,
        normalizedHeight: sample.normalizedHeight,
        width: sample.geometry.width,
        scale: sample.geometry.scale,
        count: compatible ? previous.count + 1 : 1,
    };
    return mobileViewportStateStability.count >= MOBILE_VIEWPORT_STATE_STABLE_SAMPLE_COUNT;
}

function updateMobileClosedViewportHeight(sample, stable) {
    if (
        !stable
        || document.activeElement === input
        || mobileKeyboardState !== MOBILE_KEYBOARD_STATE.CLOSED
        || !mobileViewportSampleMatchesClosedHeight(sample)
    ) {
        return false;
    }
    const nextHeight = Math.round(sample.normalizedHeight);
    if (mobileClosedViewportHeight === nextHeight) return false;
    mobileClosedViewportHeight = nextHeight;
    return true;
}

function captureMobileViewportSample(eventName) {
    const viewport = window.visualViewport;
    const geometry = getMobileVisibleViewportGeometry(viewport);
    const layoutHeight = getMobileKeyboardLayoutHeight();
    return {
        eventName,
        generation: mobileViewportGeneration,
        sequence: ++mobileViewportSampleSequence,
        keyboardState: mobileKeyboardState,
        geometry,
        innerHeight: window.innerHeight,
        effectiveBottom: geometry ? geometry.top + geometry.height : 0,
        normalizedHeight: geometry?.normalizedHeight || 0,
        layoutHeight,
        inset: geometry ? getKeyboardInset(geometry, layoutHeight) : 0,
    };
}

function mobileViewportSampleDecision(sample) {
    if (!mobileViewportSampleStillCurrent(sample)) {
        return { accepted: false, reason: "stale_epoch_or_sequence" };
    }
    if (!sample.geometry) {
        return { accepted: false, reason: "missing_geometry" };
    }
    const baseline = lastAcceptedMobileViewportGeometry || mobileViewportTransitionBaseline;
    if (!baseline) return { accepted: true };
    const previousNormalizedHeight = baseline.normalizedHeight || (baseline.height * (baseline.scale || 1));
    const delta = sample.normalizedHeight - previousNormalizedHeight;
    const oppositeDirection = (
        (sample.keyboardState === MOBILE_KEYBOARD_STATE.OPENING && delta > 8)
        || (sample.keyboardState === MOBILE_KEYBOARD_STATE.DISMISSING && delta < -8)
    );
    if (!oppositeDirection) return { accepted: true };

    // A full-height sample can arrive midway through Safari's current
    // transition. It needs one matching fresh frame before it may move the
    // keyboard state in the opposite direction.
    const pending = pendingSuspiciousMobileViewportSample;
    pendingSuspiciousMobileViewportSample = sample;
    const confirmed = Boolean(
        pending
        && pending.generation === sample.generation
        && pending.keyboardState === sample.keyboardState
        && Math.abs(pending.normalizedHeight - sample.normalizedHeight) < MOBILE_VIEWPORT_STATE_STABILITY_TOLERANCE
        && Math.abs(pending.geometry.width - sample.geometry.width) < MOBILE_VIEWPORT_STATE_STABILITY_TOLERANCE
        && Math.abs(pending.geometry.scale - sample.geometry.scale) < 0.02
    );
    return confirmed
        ? { accepted: true }
        : { accepted: false, reason: "opposite_direction_unconfirmed" };
}

function scheduleMobileViewportStateStability() {
    if (mobileViewportSyncFrame === null) {
        scheduleMobileViewportSync("STATE_STABILITY_CONFIRMATION");
    }
}

function syncMobileKeyboardStateFromViewport(sample, inset, stableSize) {
    const matchesClosedHeight = mobileViewportSampleMatchesClosedHeight(sample);

    if (mobileKeyboardState === MOBILE_KEYBOARD_STATE.OPENING) {
        if (inset < 80) return false;
        if (!stableSize) {
            scheduleMobileViewportStateStability();
            return false;
        }
        return setMobileKeyboardState(MOBILE_KEYBOARD_STATE.OPEN);
    }

    if (mobileKeyboardState === MOBILE_KEYBOARD_STATE.DISMISSING) {
        // A panned-open Safari viewport can have top + height equal to the
        // closed layout height. Only a stable normalized closed height ends
        // dismissal, never a zero-looking effective bottom.
        if (!matchesClosedHeight) return false;
        if (!stableSize) {
            scheduleMobileViewportStateStability();
            return false;
        }
        const stateChanged = setMobileKeyboardState(MOBILE_KEYBOARD_STATE.CLOSED);
        updateMobileClosedViewportHeight(sample, true);
        return stateChanged;
    }

    if (mobileKeyboardState === MOBILE_KEYBOARD_STATE.CLOSED) {
        if (!matchesClosedHeight) return false;
        if (!stableSize) {
            scheduleMobileViewportStateStability();
            return false;
        }
        return updateMobileClosedViewportHeight(sample, true);
    }

    // A blur normally enters DISMISSING first. Keep an open state from
    // collapsing on a transient small inset while its input is still active.
    if (mobileKeyboardState === MOBILE_KEYBOARD_STATE.OPEN && inset < 80 && document.activeElement !== input) {
        setMobileKeyboardState(MOBILE_KEYBOARD_STATE.DISMISSING);
        scheduleMobileViewportStateStability();
        return true;
    }
    return false;
}

function beginMobileKeyboardOpening() {
    if (!isMobileKeyboardLayout()) return;
    setMobileKeyboardState(MOBILE_KEYBOARD_STATE.OPENING);
    mobileViewportTransitionBaseline = getMobileVisibleViewportGeometry(window.visualViewport);
    pendingSuspiciousMobileViewportSample = null;
    cancelScheduledMobileViewportSync();
}

function mobileViewportSampleStillCurrent(sample) {
    return Boolean(
        sample
        && sample.generation === mobileViewportGeneration
        && sample.keyboardState === mobileKeyboardState
        && sample.sequence > lastAppliedMobileViewportSampleSequence
    );
}

function syncMobileViewportHeight(sample = null) {

    if (window.innerWidth > 768) {

        resetMobileViewportHeight();
        mobileClosedViewportHeight = 0;
        resetMobileVisibleFrame();
        return false;

    }

    const viewport = window.visualViewport;

    if (!viewport) {
        resetMobileVisibleFrame();
        return false;
    }

    // Read every browser/layout value before state work. Width
    // is the only viewport dimension that can change the composer footprint.
    const geometry = sample?.geometry || getMobileVisibleViewportGeometry(viewport);
    const currentSample = sample || {
        generation: mobileViewportGeneration,
        keyboardState: mobileKeyboardState,
        geometry,
        normalizedHeight: geometry?.normalizedHeight || 0,
        layoutHeight: getMobileKeyboardLayoutHeight(),
        inset: geometry ? getKeyboardInset(geometry) : 0,
    };
    const shouldMeasureComposer = lastMeasuredMobileViewportWidth === null
        || !geometry
        || Math.abs(geometry.width - lastMeasuredMobileViewportWidth) >= MOBILE_VIEWPORT_GEOMETRY_TOLERANCE
        || mobileComposerMeasurementVersion !== lastMeasuredMobileComposerVersion;
    const composerHeight = shouldMeasureComposer ? measureComposerHeight() : null;
    if (shouldMeasureComposer) {
        lastMeasuredMobileComposerVersion = mobileComposerMeasurementVersion;
        lastMeasuredMobileViewportWidth = geometry?.width ?? null;
    }
    const inset = currentSample.inset;

    if (
        mobileKeyboardState === MOBILE_KEYBOARD_STATE.OPENING
        && document.activeElement === input
        && inset < 80
    ) {
        // A rapid blur → focus reversal can deliver the prior close geometry
        // in the new generation. Keep the current frame until Safari reports
        // a real keyboard inset for this opening transition. The visible
        // frame was already updated from the raw VisualViewport rectangle.
        recordViewportDebugEvent("STALE_OPENING_CLOSE_SAMPLE");
        return false;
    }

    const stableSize = mobileViewportSampleHasStableSize(currentSample);
    const keyboardStateChanged = syncMobileKeyboardStateFromViewport(currentSample, inset, stableSize);
    // A listener has already applied raw frame geometry before this RAF. The
    // state machine remains secondary and cannot reject that visual update.
    const visibleFrameHeightChanged = Boolean(currentSample.visibleFrameHeightChanged);
    const composerHeightChanged = setMobileComposerHeight(composerHeight);
    // This is essential layout anchoring, unlike the deferred jump-button UI.
    // It runs only when frame HEIGHT or composer layout changed; a pure Safari
    // pan moves only the visible frame and must not move chat scroll.
    const anchorReconciled = (visibleFrameHeightChanged || composerHeightChanged)
        && reconcileMobileKeyboardOpenAnchor();
    lastKeyboardInset = inset;

    // The frame height is the only keyboard geometry. Do not pair it with a
    // composer translation, bottom inset, or keyboard-open padding change.
    if (visibleFrameHeightChanged || composerHeightChanged || keyboardStateChanged || anchorReconciled) {
        scheduleMobileViewportPostRender();
    }
    return true;

}

if (window.visualViewport) {

    window.visualViewport.addEventListener(
        "resize",
        function () {
            scheduleMobileViewportSync("VV_RESIZE");
        }
    );

    window.visualViewport.addEventListener(
        "scroll",
        function () {
            scheduleMobileViewportSync("VV_SCROLL");
        }
    );

    scheduleMobileViewportSync("INITIAL_VIEWPORT");

}

window.addEventListener("resize", function () { scheduleMobileViewportSync("WINDOW_RESIZE"); });

window.addEventListener(
    "orientationchange",
    function () {
        cancelScheduledMobileViewportSync();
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
        beginMobileKeyboardOpening();
        scheduleMobileViewportSync("FOCUS");
    });
    input.addEventListener("blur", function () {
        if (viewportTraceActive) recordViewportTrace("BLUR");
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
initialiseViewportTraceExport();

// ======================================================
// SKILLS + COMPLETE CHAT HISTORY
// Recent Chats stays a quick sidebar list; this is the paginated management
// surface and intentionally loads only conversation metadata.
// ======================================================

function setHistoryError(message = "") {
    showVeyroNotice({
        surface: historyError,
        message,
        type: message ? "error" : "",
        dismissLabel: "Dismiss history notice",
    });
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

function acquirePageScrollLock(owner) {
    pageScrollLockOwners.add(owner);
    document.documentElement.classList.add("veyro-page-scroll-locked");
}

function releasePageScrollLock(owner) {
    pageScrollLockOwners.delete(owner);
    if (!pageScrollLockOwners.size) {
        document.documentElement.classList.remove("veyro-page-scroll-locked");
    }
}

function shouldRestorePreviousFocus(control) {
    return Boolean(
        control?.isConnected
        && !(isMobileKeyboardLayout() && control === input)
    );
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
    setSidebarSearchOpen(false);
    closeAppearancePanel();
    closeSettingsPanel();
    closeMobileSidebar();
    const composerWasFocused = isMobileKeyboardLayout() && document.activeElement === input;
    if (composerWasFocused) {
        // History is a non-composer workspace. Start one explicit dismissal
        // before it claims focus, and never restore the type bar on close.
        beginMobileKeyboardDismissal();
    }
    historyPreviousFocus = composerWasFocused ? historyNav : document.activeElement;
    historyPanel.hidden = false;
    acquirePageScrollLock("history");
    skillsNav?.classList.remove("active");
    historyNav?.classList.add("active");
    historyNav?.setAttribute("aria-expanded", "true");
    exitHistorySelectionMode();
    loadHistoryPage(true);
    scheduleMobileViewportSync("HISTORY_OPEN");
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
    releasePageScrollLock("history");
    if (shouldRestorePreviousFocus(historyPreviousFocus)) {
        historyPreviousFocus.focus({ preventScroll: true });
    }
    historyPreviousFocus = null;
    scheduleMobileViewportSync("HISTORY_CLOSE");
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

function setSkillsPanelMessage(message) {
    if (skillsPanelMessage) {
        skillsPanelMessage.textContent = message || "No additional skills are available yet.";
    }
}

function clearSkillsPanelNoticeTimer() {
    clearVeyroNoticeLifetime(skillsPanel);
}

function scheduleSkillsPanelNoticeDismiss() {
    window.VeyroNoticeLifetime?.arm(skillsPanel, {
        onDismiss: function () { closeSkillsPanel({ restoreFocus: false }); },
    });
}

function showSkillsPanelNotice(trigger, message) {
    openSkillsPanel(trigger, { message, autoDismiss: true });
}

function openSkillsPanel(trigger, { message = null, autoDismiss = false } = {}) {
    if (!skillsPanel || !trigger) return;
    if (!skillsPanel.hidden && skillsPanelTrigger === trigger) {
        if (autoDismiss) {
            setSkillsPanelMessage(message);
            scheduleSkillsPanelNoticeDismiss();
            scheduleSkillsPanelPosition();
            return;
        }
        closeSkillsPanel({ restoreFocus: false });
        return;
    }
    clearSkillsPanelNoticeTimer();
    setSkillsPanelMessage(message);
    closeAppearancePanel();
    closeSettingsPanel();
    setSidebarSearchOpen(false);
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
    if (trigger === skillsNav || trigger === pluginBtn) skillsNav?.classList.add("active");
    else skillsNav?.classList.remove("active");
    [skillsNav, pluginBtn].forEach(function (control) {
        control?.setAttribute("aria-expanded", String(control === trigger));
    });
    requestAnimationFrame(function () {
        positionSkillsPanel();
        skillsPanel.focus();
    });
    if (autoDismiss) scheduleSkillsPanelNoticeDismiss();
}

function closeSkillsPanel({ restoreFocus = false } = {}) {
    if (!skillsPanel || skillsPanel.hidden) return;
    clearSkillsPanelNoticeTimer();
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
    setSkillsPanelMessage(null);
    if (restoreFocus && shouldRestorePreviousFocus(previousFocus)) {
        previousFocus.focus({ preventScroll: true });
    }
    scheduleBreakReminderPresentation();
}

skillsPanelDismiss?.addEventListener("click", function () {
    closeSkillsPanel({ restoreFocus: true });
});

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
    const viewport = getActionMenuViewport();
    const inset = 8;
    menu.style.top = `${Math.max(viewport.top + inset, Math.min(viewport.bottom - menu.offsetHeight - inset, rect.bottom))}px`;
    menu.style.left = `${Math.max(viewport.left + inset, Math.min(rect.right - menu.offsetWidth, viewport.right - menu.offsetWidth - inset))}px`;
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

// Top bar presentation uses preference persistence while desktop resizing is
// driven only from the bottom edge of the header.
function showTopbarSaveError(message) {
    const notice = document.getElementById("topbarSaveError");
    showVeyroNotice({
        surface: notice,
        message,
        type: message ? "error" : "",
        dismissLabel: "Dismiss top bar notice",
    });
}

function updateHiddenTopbarRestoreState() {
    const mobile = window.matchMedia("(max-width: 768px)").matches;
    const responsiveSidebar = isMobileSidebarLayout();
    const mode = ["normal", "compact", "hidden"].includes(userPreferences.desktop_topbar_mode)
        ? userPreferences.desktop_topbar_mode : "normal";
    const hidden = mobile
        ? userPreferences.mobile_topbar_visible === false
        : mode === "hidden";
    const restore = document.getElementById("topbarRestoreBtn");
    const topbarRestoreBrand = restore?.querySelector(".topbar-hidden-brand");
    const sidebarRestoreBrand = sidebarRestoreBtn?.querySelector(".sidebar-restore-brand");
    const menu = document.getElementById("hiddenTopbarMenuBtn");
    const restoreVisible = !mobile && hidden;
    const sidebarMode = normaliseDesktopSidebarMode(userPreferences.desktop_sidebar_mode);
    const sidebarWidth = normaliseDesktopSidebarWidth(userPreferences.desktop_sidebar_width);
    const sidebarRestoreVisible = !responsiveSidebar && sidebarMode === "hidden";
    const sidebarHasVisibleBrand = !responsiveSidebar
        && sidebarMode !== "hidden"
        && sidebarWidth >= SIDEBAR_FULL_MIN_WIDTH;
    const topbarRestoreBrandVisible = restoreVisible && !sidebarHasVisibleBrand;
    const sidebarRestoreBrandVisible = sidebarRestoreVisible && !topbarRestoreBrandVisible;

    if (restore) {
        restore.hidden = !restoreVisible;
        restore.setAttribute("aria-hidden", String(!restoreVisible));
        restore.classList.toggle("is-icon-only", !topbarRestoreBrandVisible);
    }
    if (topbarRestoreBrand) {
        topbarRestoreBrand.hidden = !topbarRestoreBrandVisible;
        topbarRestoreBrand.setAttribute("aria-hidden", String(!topbarRestoreBrandVisible));
    }
    if (sidebarRestoreBtn) {
        sidebarRestoreBtn.classList.toggle("is-icon-only", !sidebarRestoreBrandVisible);
    }
    if (sidebarRestoreBrand) {
        sidebarRestoreBrand.hidden = !sidebarRestoreBrandVisible;
        sidebarRestoreBrand.setAttribute("aria-hidden", String(!sidebarRestoreBrandVisible));
    }
    if (menu) {
        menu.hidden = !mobile || !hidden;
        menu.setAttribute("aria-hidden", String(menu.hidden));
    }
}

function renderTopbarPreferences() {
    const root = document.documentElement;
    const mobile = window.matchMedia("(max-width: 768px)").matches;
    const mode = ["normal", "compact", "hidden"].includes(userPreferences.desktop_topbar_mode)
        ? userPreferences.desktop_topbar_mode : "normal";
    const visible = userPreferences.mobile_topbar_visible !== false;
    const savedHeight = Math.min(96, Math.max(32, Number(userPreferences.desktop_topbar_height) || 48));
    const height = mode === "compact" ? 42 : savedHeight;
    const hidden = mobile ? !visible : mode === "hidden";
    const bar = document.querySelector(".topbar");
    const restore = document.getElementById("topbarRestoreBtn");
    const menu = document.getElementById("hiddenTopbarMenuBtn");
    const focused = document.activeElement;
    const focusWasInBar = bar?.contains(focused);
    root.dataset.desktopTopbarMode = mode;
    root.dataset.desktopTopbarHeight = String(height);
    root.dataset.mobileTopbarVisible = String(visible);
    root.style.setProperty("--veyro-desktop-topbar-height", `${height}px`);
    if (bar) bar.hidden = hidden;
    updateHiddenTopbarRestoreState();
    if (restore) restore.setAttribute("aria-disabled", String(savingSettings.has("desktop_topbar_mode")));
    if (hidden && focusWasInBar) (mobile ? menu : restore)?.focus({ preventScroll: true });
    else if (!hidden && (focused === restore || focused === menu)) {
        document.getElementById("mobileMenuBtn")?.focus({ preventScroll: true });
    }
}

function setupDesktopTopbarResize() {
    const bar = document.querySelector(".topbar");
    const resizeEdge = document.querySelector(".topbar-resize-edge");
    if (!bar || !resizeEdge || !window.PointerEvent) return;
    const MIN_VISIBLE_HEIGHT = 32;
    const MAX_TOPBAR_HEIGHT = 96;
    const HIDE_OVERSHOOT_PX = 28;
    let resize = null;

    function finishResize() {
        if (!resize) return;
        const finalHeight = Math.round(resize.height);
        const shouldHide = resize.hideIntent === true
            || resize.rawHeight <= MIN_VISIBLE_HEIGHT - HIDE_OVERSHOOT_PX;
        const pointerId = resize.pointerId;
        resize = null;
        bar.classList.remove("is-resizing");
        document.documentElement.classList.remove("topbar-resizing");
        bar.style.removeProperty("--veyro-desktop-topbar-height");
        if (resizeEdge.hasPointerCapture?.(pointerId)) resizeEdge.releasePointerCapture(pointerId);
        if (shouldHide) {
            bar.classList.add("is-closing");
            window.setTimeout(function () {
                void saveUserPreference("desktop_topbar_mode", "hidden").then(updateHiddenTopbarRestoreState);
                bar.classList.remove("is-closing");
            }, 220);
        } else {
            void (async function () {
                await saveUserPreference("desktop_topbar_height", finalHeight);
                await saveUserPreference("desktop_topbar_mode", "normal");
            }());
        }
    }

    resizeEdge.addEventListener("pointerdown", function (event) {
        const isPrimaryButton = event.button === 0;
        if (window.innerWidth <= 768 || !isPrimaryButton) return;
        const currentHeight = Math.min(
            MAX_TOPBAR_HEIGHT,
            Math.max(MIN_VISIBLE_HEIGHT, bar.getBoundingClientRect().height || 48),
        );
        resize = {
            pointerId: event.pointerId,
            startY: event.clientY,
            startHeight: currentHeight,
            height: currentHeight,
            rawHeight: currentHeight,
            hideIntent: false,
        };
        resizeEdge.setPointerCapture(event.pointerId);
        event.preventDefault();
    });

    resizeEdge.addEventListener("pointermove", function (event) {
        if (!resize || event.pointerId !== resize.pointerId) return;
        if ((event.buttons & 1) !== 1) {
            finishResize();
            return;
        }
        const delta = event.clientY - resize.startY;
        const rawHeight = resize.startHeight + delta;
        resize.rawHeight = rawHeight;
        resize.height = Math.min(MAX_TOPBAR_HEIGHT, Math.max(MIN_VISIBLE_HEIGHT, rawHeight));
        resize.hideIntent = MIN_VISIBLE_HEIGHT - rawHeight >= HIDE_OVERSHOOT_PX;
        bar.classList.add("is-resizing");
        document.documentElement.classList.add("topbar-resizing");
        bar.style.setProperty("--veyro-desktop-topbar-height", `${resize.height}px`);
    });

    resizeEdge.addEventListener("pointerup", function (event) {
        if (!resize || event.pointerId !== resize.pointerId) return;
        finishResize();
    });
    resizeEdge.addEventListener("pointercancel", finishResize);
    resizeEdge.addEventListener("lostpointercapture", function () {
        if (resize) finishResize();
    });
    window.addEventListener("blur", function () {
        if (resize) finishResize();
    });
}

document.getElementById("topbarRestoreBtn")?.addEventListener("click", () => {
    document.querySelector(".topbar")?.classList.add("is-restoring");
    void saveUserPreference("desktop_topbar_mode", "normal").then(updateHiddenTopbarRestoreState);
    window.setTimeout(() => document.querySelector(".topbar")?.classList.remove("is-restoring"), 260);
});
document.getElementById("hiddenTopbarMenuBtn")?.addEventListener("click", event => {
    event.stopPropagation();
    openMobileSidebar();
    settingsBtn?.focus({ preventScroll: true });
});
addMediaQueryChangeListener(window.matchMedia("(max-width: 768px)"), renderTopbarPreferences);
if (sidebar && window.MutationObserver) {
    new MutationObserver(updateHiddenTopbarRestoreState).observe(sidebar, {
        attributes: true,
        attributeFilter: ["class"],
    });
}
setupDesktopTopbarResize();
renderTopbarPreferences();
