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
const previewImg = document.getElementById("previewImg");
const removeImage = document.getElementById("removeImage");
const micBtn = document.getElementById("micBtn");
const modelBtn = document.getElementById("modelBtn");
const newChatBtn = document.getElementById("newChatBtn");
const typing = document.getElementById("typing");
const recentChats = document.getElementById("recentChats");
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
const ALLOWED_IMAGE_TYPES = {
    "image/jpeg": true,
    "image/jpg": true,
    "image/png": true,
    "image/webp": true,
    "image/gif": true
};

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

        sendMessage();

    };

}

if (input) {

    input.addEventListener("keydown", function (e) {

        if (e.key === "Enter" && !e.shiftKey) {

            e.preventDefault();

            sendMessage();

        }

    });

    input.addEventListener("input", function () {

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

        attachMenu.classList.toggle("show");

    };

}
// ======================================================
// ATTACH IMAGE
// ======================================================

if (attachImage && imageInput) {

    attachImage.onclick = function () {

        imageInput.click();

        attachMenu.classList.remove("show");
        

    };

}
// ======================================================
// ATTACH DOCUMENT
// ======================================================

if (attachDocument && documentInput) {

    attachDocument.onclick = function () {

        documentInput.click();

        attachMenu.classList.remove("show");

    };

}
// ======================================================
// CAMERA
// ======================================================

if (attachCamera && cameraInput) {

    attachCamera.onclick = function () {

        cameraInput.click();

        attachMenu.classList.remove("show");

    };

}
let composerImagePreviewSrc = "";

function showImagePreview(file) {

    if (!file || !previewImg || !imagePreview) {
        return;
    }

    if (!isAllowedImageFile(file)) {
        alert("Unsupported image format. Please use JPG, PNG, WEBP, or GIF.");
        clearImageInputs();
        return;
    }

    if (file.size > MAX_IMAGE_UPLOAD_BYTES) {
        alert("Image is too large. Please upload a smaller photo or screenshot.");
        clearImageInputs();
        return;
    }

    const reader = new FileReader();

    reader.onload = function () {
        composerImagePreviewSrc = reader.result;
        previewImg.src = composerImagePreviewSrc;
        previewImg.alt = "Selected image";
        imagePreview.style.display = "flex";
        if (typeof syncMobileViewportHeight === "function") {
            syncMobileViewportHeight();
        }
    };

    reader.onerror = function () {
        alert("Could not preview this image. Please try another photo.");
        clearImageInputs();
    };

    reader.readAsDataURL(file);

}

function clearImageInputs() {

    composerImagePreviewSrc = "";

    if (imageInput) {
        imageInput.value = "";
    }

    if (cameraInput) {
        cameraInput.value = "";
    }

    if (imagePreview) {
        imagePreview.style.display = "none";
    }

    if (previewImg) {
        previewImg.removeAttribute("src");
        previewImg.alt = "Selected image";
    }

    if (typeof syncMobileViewportHeight === "function") {
        syncMobileViewportHeight();
    }

}

// ======================================================
// IMAGE PREVIEW
// ======================================================

if (imageInput) {

    imageInput.onchange = function () {

        const file = imageInput.files[0];

        if (!file) return;

        if (cameraInput) {
            cameraInput.value = "";
        }

        showImagePreview(file);

    };

}

if (cameraInput) {

    cameraInput.onchange = function () {

        const file = cameraInput.files[0];

        if (!file) return;

        if (imageInput) {
            imageInput.value = "";
        }

        showImagePreview(file);

    };

}

if (removeImage) {

    removeImage.onclick = function () {

        clearImageInputs();

    };

}

// ======================================================
// ADD MESSAGE
// ======================================================

function addMessage(sender, text, type) {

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

function scrollChatToLatest() {

    if (!chat) {
        return;
    }

    chat.scrollTop = chat.scrollHeight;

}

// ======================================================
// SHOW / HIDE TYPING
// ======================================================

function showTyping() {

    if (typing) {

        typing.style.display = "flex";

    }

}

function hideTyping() {

    if (typing) {

        typing.style.display = "none";

    }

}

// ======================================================
// AUTH / API ERROR HANDLING
// ======================================================

let authRedirecting = false;
let askInFlight = false;
let pendingRateLimitedRequest = null;
let rateLimitNotice = null;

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

async function sendMessage() {

    if (!chat || !input || !sendBtn || askInFlight) {
        return;
    }

    const message = input.value.trim();

    const image =
        imageInput && imageInput.files.length
            ? imageInput.files[0]
            : cameraInput && cameraInput.files.length
                ? cameraInput.files[0]
                : null;

    console.log("IMAGE =", image);

    if (message === "" && !image) {
        return;
    }

    if (image && !isAllowedImageFile(image)) {
        alert("Unsupported image format. Please use JPG, PNG, WEBP, or GIF.");
        return;
    }

    if (image && image.size > MAX_IMAGE_UPLOAD_BYTES) {
        alert("Image is too large. Please upload a smaller photo or screenshot.");
        return;
    }

    const hasDocument = Boolean(
        documentInput &&
        documentInput.files.length
    );
    const isRateLimitRetry = Boolean(
        pendingRateLimitedRequest &&
        !image &&
        !hasDocument &&
        pendingRateLimitedRequest.message === message
    );

    askInFlight = true;

    hideWelcome();

    const userMessageElement = isRateLimitRetry
        ? pendingRateLimitedRequest.element
        : addMessage("You", message, "user");

    if (!isRateLimitRetry) {
        pendingRateLimitedRequest = null;
    }

    input.value = "";
    input.style.height = "28px";

    clearImageInputs();

    showTyping();
    scrollChatToLatest();

    sendBtn.disabled = true;
    sendBtn.classList.remove("is-sent");
    sendBtn.classList.add("is-sending");
    let sendSucceeded = false;

    const formData = new FormData();

    formData.append("message", message);

    if (
        documentInput &&
        documentInput.files.length
    ) {
        formData.append(
            "document",
            documentInput.files[0]
        );
    }

    if (image) {
        formData.append("image", image);
    }

    try {

        const res = await fetch("/ask", {
            method: "POST",
            body: formData
        });

        if (isUnauthorized(res)) {
            return;
        }

        if (res.status === 403) {
            showForbiddenError();
            return;
        }

        const data = await res.json();

        hideTyping();

        if (res.status === 429) {
            const retryAfter = Number(data.retry_after);
            const safeRetryAfter = (
                Number.isInteger(retryAfter) &&
                retryAfter >= 0 &&
                retryAfter <= 60
            ) ? retryAfter : null;

            if (!image && !hasDocument && userMessageElement) {
                pendingRateLimitedRequest = {
                    message,
                    element: userMessageElement,
                };
                input.value = message;
            }

            showUpstreamRateLimitError(
                data.error || "AI service is busy right now. Please try again shortly.",
                safeRetryAfter
            );
            return;
        }

        addMessage(
            "AI",
            data.reply ||
            data.error ||
            "No response",
            "ai"
        );
        sendSucceeded = Boolean(res.ok && data.reply);

        if (sendSucceeded) {
            pendingRateLimitedRequest = null;
            clearUpstreamRateLimitError();
        }

    } catch (err) {

        console.error(
            "SEND MESSAGE ERROR:",
            err
        );

        hideTyping();

        addMessage(
            "System",
            "Server Error",
            "ai"
        );
    } finally {
    hideTyping();

    askInFlight = false;
    sendBtn.classList.remove("is-sending");
    sendBtn.disabled = false;

    if (sendSucceeded) {
        sendBtn.classList.add("is-sent");

        window.setTimeout(function () {
            if (sendBtn) {
                sendBtn.classList.remove("is-sent");
            }
        }, 280);
    }
}

    // IMPORTANT:
    // Do NOT call input.focus() here.
}
// ======================================================
// CHAT ACTION MENU
// ======================================================

function showChatActionMenu(chatItem, chatButton, includeDelete = false) {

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

    try {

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
                    : "ai"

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

sendMessage = async function () {

    await originalSendMessage();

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
