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

let voiceMode = false;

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
// SIDEBAR INTERNAL BUTTON
// ======================================================

if (sidebarToggle && sidebar) {

    sidebarToggle.onclick = (event) => {

        event.stopPropagation();

        if (window.innerWidth <= 768) {

            closeMobileSidebar();

        } else {

            sidebar.classList.toggle("collapsed");

        }

    };

}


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

copyBtn.onclick = async function () {

    try {

        if (
            navigator.clipboard &&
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

            document.execCommand("copy");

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

    if (!chat || !input || !sendBtn) {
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

    hideWelcome();

    addMessage(
        "You",
        message,
        "user"
    );

    input.value = "";
    input.style.height = "28px";

    clearImageInputs();

    showTyping();
    scrollChatToLatest();

    sendBtn.disabled = true;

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

        addMessage(
            "AI",
            data.reply ||
            data.error ||
            "No response",
            "ai"
        );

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
        sendBtn.disabled = false;
    }

    // IMPORTANT:
    // Do NOT call input.focus() here.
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

            const btn = document.createElement("button");

            btn.className = "recent-chat";
            btn.type = "button";

            const icon = document.createElement("i");
            icon.className = "fa-regular fa-comment";

            const title = document.createElement("span");
            title.textContent = chatItem.title;

            const deleteBtn = document.createElement("button");
            deleteBtn.type = "button";
            deleteBtn.className = "recent-chat-delete";
            deleteBtn.setAttribute("aria-label", "Delete chat");
            deleteBtn.innerHTML = '<i class="fa-regular fa-trash-can"></i>';

            btn.appendChild(icon);
            btn.appendChild(title);
            btn.appendChild(deleteBtn);

            btn.onclick = () => {

                openConversation(chatItem.id, btn);

            };

            deleteBtn.addEventListener("click", function (e) {

                e.preventDefault();
                e.stopPropagation();
                deleteChat(chatItem.id);

            });

            btn.addEventListener("contextmenu", function (e) {

                e.preventDefault();
                renameChat(chatItem.id);

            });

            let longPressTimer = null;
            let longPressFired = false;

            btn.addEventListener("touchstart", function () {

                longPressFired = false;

                longPressTimer = setTimeout(function () {

                    longPressFired = true;
                    renameChat(chatItem.id);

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
                }

            });

            btn.addEventListener("touchmove", cancelLongPress);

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
// RENAME CHAT
// ======================================================

async function renameChat(id) {

    const title = prompt("Enter new chat name:");

    if (!title) return;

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
            return;
        }

        if (res.status === 403) {
            showForbiddenError();
            return;
        }

        const data = await res.json();

        if (data.success) {

            loadConversations();

        }

    }

    catch (err) {

        console.error(err);

    }

}


async function deleteChat(id) {

    const confirmed = window.confirm(
        "Delete this chat? This removes it from your account and cannot be undone."
    );

    if (!confirmed) return;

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
            return;
        }

        if (res.status === 403) {
            showForbiddenError();
            return;
        }

        const data = await res.json();

        if (data.success) {

            location.reload();

        }

    }

    catch (err) {

        console.error(err);

    }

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