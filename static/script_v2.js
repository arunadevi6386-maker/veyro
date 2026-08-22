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
const micBtn = document.getElementById("micBtn");
const modelBtn = document.getElementById("modelBtn");
const newChatBtn = document.getElementById("newChatBtn");
const typing = document.getElementById("typing");
const recentChats = document.getElementById("recentChats");
const editResendNotice = document.getElementById("editResendNotice");
const cancelEditResend = document.getElementById("cancelEditResend");
const sidebar = document.getElementById("sidebar");
const sidebarToggle = document.getElementById("sidebarToggle");
const themeToggle = document.getElementById("themeToggle");
const appearanceBtn = document.getElementById("appearanceBtn");
const appearancePanel = document.getElementById("appearancePanel");
const appearanceClose = document.getElementById("appearanceClose");
const accentColorPicker = document.getElementById("accentColorPicker");
const accentPickerValue = document.querySelector(".accent-picker-value");
const resetAppearance = document.getElementById("resetAppearance");
const glassTransparencySection = document.getElementById("glassTransparencySection");
const glassTransparency = document.getElementById("glassTransparency");
const glassTransparencyValue = document.getElementById("glassTransparencyValue");

const DEFAULT_ACCENT = "#4f8cff";
const DEFAULT_GLASS_OPACITY = 55;
const ACCENT_PRESETS = [
    "#4f8cff",
    "#16a085",
    "#d9903d",
    "#cf6475",
    "#718096"
];

let voiceMode = false;
let activeConversationId = null;
let editResendMode = false;
let activeMessageActionMenu = null;
let activeNativeTextSelection = null;
let activeMobileLongPressCancel = null;
let sendSuccessResetTimer = null;
const regeneratingAssistantMessages = new Set();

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
    resetAppearance.addEventListener("click", function () {
        applyTheme("dark");
        applyAccent(DEFAULT_ACCENT);
        applyGlassOpacity(DEFAULT_GLASS_OPACITY);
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
});

document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
        closeAppearancePanel();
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

if (sidebarToggle && sidebar) {

    sidebarToggle.onclick = () => {

        if (window.innerWidth <= 768) {

            sidebar.classList.toggle("mobile-open");

        } else {

            sidebar.classList.toggle("collapsed");

        }

    };

}



// ======================================================
// MOBILE MENU BUTTON
// ======================================================

if (mobileMenuBtn && sidebar) {

    mobileMenuBtn.onclick = () => {

        sidebar.classList.toggle("mobile-open");

        const sidebarOverlay =
            document.getElementById("sidebarOverlay");

        if (sidebarOverlay) {

            sidebarOverlay.classList.toggle("active");

        }

    };

}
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

function closeMobileSidebar() {
    closeMessageActionMenu();

    if (sidebar) {
        sidebar.classList.remove("mobile-open");
    }

    if (sidebarOverlay) {
        sidebarOverlay.classList.remove("active");
    }

    resetChatSwipeStates();

}



// ======================================================
// MOBILE MENU BUTTON
// ======================================================

if (mobileMenuBtn && sidebar) {

    mobileMenuBtn.onclick = (event) => {

        event.stopPropagation();
        closeMessageActionMenu();

        const isOpen =
            sidebar.classList.contains("mobile-open");

        if (isOpen) {

            closeMobileSidebar();

        } else {

            resetChatSwipeStates();
            sidebar.classList.add("mobile-open");

            if (input) {
                input.blur();
            }

            if (sidebarOverlay) {
                sidebarOverlay.classList.add("active");
            }

        }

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


// Window resize
window.addEventListener("resize", function () {

    if (window.innerWidth > 768) {
        updateDesktopSidebar();
    }

});


// ======================================================
// CLICK OUTSIDE SIDEBAR
// ======================================================

document.addEventListener("click", (event) => {

    if (window.innerWidth > 768) {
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

    sendBtn.onclick = () => {

        closeMessageActionMenu();
        sendMessage();

    };

}

if (input) {

    input.addEventListener("focus", closeMessageActionMenu);

    input.addEventListener("keydown", function (e) {

        if (e.key === "Enter" && !e.shiftKey) {

            e.preventDefault();

            sendMessage();

        }

    });

    input.addEventListener("input", function () {

        closeMessageActionMenu();
        this.style.height = "auto";

        this.style.height = this.scrollHeight + "px";

    });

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
            showAttachmentError("Unsupported file type. Use JPG, JPEG, PNG, WEBP, GIF, PDF, DOCX, or TXT.");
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

[modelBtn, micBtn].forEach(function (control) {
    if (control) {
        control.addEventListener("click", closeMessageActionMenu);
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
    regeneratingAssistantMessages.add(assistantMessageId);
    message.classList.add("is-regenerating");
    const regenerateButton = message.querySelector("[data-regenerate]");
    if (regenerateButton) {
        regenerateButton.disabled = true;
    }
    try {
        const res = await fetch("/regenerate_response", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                conversation_id: conversationId,
                assistant_message_id: assistantMessageId,
            }),
        });
        if (isUnauthorized(res)) {
            return;
        }
        const data = await res.json();
        if (!res.ok) {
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
        if (body && typeof data.reply === "string") {
            closeMessageActionMenu();
            body.textContent = data.reply;
            body.style.display = "";
            scrollChatToLatest();
        }
    } catch (error) {
        console.error("REGENERATE RESPONSE ERROR:", error);
        showUpstreamRateLimitError("Something went wrong. Please try again.", null);
    } finally {
        regeneratingAssistantMessages.delete(assistantMessageId);
        message.classList.remove("is-regenerating");
        if (regenerateButton) {
            regenerateButton.disabled = false;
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
        if (activeMobileLongPressCancel) {
            activeMobileLongPressCancel();
        }
    }, { passive: true });
}

function openReportResponseDialog(message) {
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
    const category = document.createElement("select");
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
    const name = document.createElement("div");
    name.className = "name";
    name.textContent = sender;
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
    if (type === "user" && isImageFallbackLabel && !messageAttachments.length) {
        body.textContent = rawText;
    }
    if (!body.textContent) {
        body.style.display = "none";
    }

    if (type === "user") {
        bubble.appendChild(name);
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

function scrollChatToLatest() {

    if (!chat) {
        return;
    }

    chat.scrollTop = chat.scrollHeight;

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
}

function hideTyping(requestState) {
    if (!typing) {
        return;
    }

    const requestId = requestState ? String(requestState.id) : "";
    if (!requestId || typing.dataset.requestId === requestId) {
        typing.style.display = "none";
        delete typing.dataset.requestId;
    }
}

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

function createImmutableRequestSnapshot(message, attachments) {
    return Object.freeze({
        message,
        attachments: Object.freeze(attachments.slice()),
    });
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

    if (!chat || !input || !sendBtn || askInFlight) {
        return;
    }

    const message = (
        typeof options.message === "string" ? options.message : input.value
    ).trim();
    const wasEditing = editResendMode;
    const suppressAttachments = Boolean(options.suppressAttachments);

    let attachments = suppressAttachments ? [] : composerAttachments.slice();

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
        pendingRateLimitedRequest.attachments.every(function (attachment, index) {
            return attachment.file === attachments[index].file;
        })
    );

    if (!suppressAttachments) {
        attachments = detachComposerAttachmentsForRequest();
    }

    const snapshot = createImmutableRequestSnapshot(message, attachments);
    attachments = snapshot.attachments;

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
        : addMessage("You", message, "user", { attachments });
    requestState.element = userMessageElement;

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

            chatContent.appendChild(icon);
            chatContent.appendChild(textWrap);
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
    abortActiveAskRequest();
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
                }

            );

        });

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
        abortActiveAskRequest();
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
    onSave
}) {

    const existing = document.getElementById("chatInputModal");

    if (existing) {
        existing.remove();
    }

    const overlay = document.createElement("div");
    overlay.id = "chatInputModal";
    overlay.className = "chat-input-modal";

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
        overlay.remove();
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

function showDeleteChatModal(title, onConfirm) {

    const existing = document.getElementById("chatDeleteModal");

    if (existing) {
        return;
    }

    const overlay = document.createElement("div");
    overlay.id = "chatDeleteModal";
    overlay.className = "chat-delete-modal";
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
    }

    function handleKeydown(event) {
        if (event.key === "Escape") {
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

    showDeleteChatModal(title, async function () {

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
    });

}

// ======================================================
// AUTO REFRESH HISTORY
// ======================================================

const originalSendMessage = sendMessage;

sendMessage = async function (...args) {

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
let lastKeyboardInset = 0;

function resetMobileViewportHeight() {

    lastKeyboardInset = 0;

    document.documentElement.style.setProperty(
        "--keyboard-offset",
        "0px"
    );
    document.documentElement.classList.remove("keyboard-open");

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

function getKeyboardInset(viewport) {

    // iOS Safari: innerHeight stays at the layout size while visualViewport
    // shrinks. Keep this as the Day 1 source of truth.
    const iosInset = Math.max(
        0,
        window.innerHeight - viewport.height - viewport.offsetTop
    );

    // Android Chrome often shrinks innerHeight with the keyboard, so iosInset
    // is ~0. .app is 100dvh and usually does not shrink, so the gap between
    // that layout box and the visual viewport is the real overlay.
    const app = document.querySelector(".app");
    const layoutHeight = app
        ? app.getBoundingClientRect().height
        : (document.documentElement.clientHeight || window.innerHeight || 0);

    const visualBottom = viewport.height + viewport.offsetTop;
    const covered = Math.max(0, layoutHeight - visualBottom);

    let inset = Math.max(iosInset, covered);

    inset = Math.round(inset);

    if (inset < 40) {
        return 0;
    }

    return inset;

}

function syncMobileViewportHeight() {

    if (window.innerWidth > 768) {

        resetMobileViewportHeight();
        return;

    }

    const viewport = window.visualViewport;

    if (!viewport) {
        return;
    }

    // Android Chrome may pan the document to keep the focused field visible.
    // That pan stacks on translateY and looks like a layout jump.
    if (window.scrollY || window.scrollX) {
        window.scrollTo(0, 0);
    }

    const inset = getKeyboardInset(viewport);
    const composerHeight = measureComposerHeight();

    document.documentElement.style.setProperty(
        "--composer-height",
        composerHeight + "px"
    );

    const crossedZero = (inset === 0) !== (lastKeyboardInset === 0);
    const jitter = Math.abs(inset - lastKeyboardInset) < 8;

    if (jitter && !crossedZero) {
        return;
    }

    const keyboardNewlyOpen = lastKeyboardInset < 80 && inset >= 80;

    lastKeyboardInset = inset;

    document.documentElement.style.setProperty(
        "--keyboard-offset",
        inset + "px"
    );

    document.documentElement.classList.toggle(
        "keyboard-open",
        inset >= 80
    );

    if (
        keyboardNewlyOpen &&
        chat &&
        chat.querySelector(".message")
    ) {
        scrollChatToLatest();
    }

}

if (window.visualViewport) {

    window.visualViewport.addEventListener(
        "resize",
        syncMobileViewportHeight
    );

    window.visualViewport.addEventListener(
        "scroll",
        syncMobileViewportHeight
    );

    syncMobileViewportHeight();

}

window.addEventListener("resize", syncMobileViewportHeight);

window.addEventListener(
    "orientationchange",
    syncMobileViewportHeight
);

if (input) {

    input.addEventListener("focus", syncMobileViewportHeight);
    input.addEventListener("blur", function () {
        window.setTimeout(syncMobileViewportHeight, 120);
    });

}
