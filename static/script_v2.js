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

        addMessage(
            "AI",
            data.reply ||
            data.error ||
            "No response",
            "ai"
        );
        sendSucceeded = Boolean(res.ok && data.reply);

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
           btn.type = "button";

btn.className = "recent-chat";
btn.dataset.chatId = chatItem.id;

btn.setAttribute(
    "role",
    "button"
);

btn.setAttribute(
    "tabindex",
    "0"
);

            const deleteBtn = document.createElement("button");

deleteBtn.type = "button";
deleteBtn.className = "recent-chat-delete";
deleteBtn.setAttribute("aria-label", "Delete chat");
deleteBtn.innerHTML =
    '<i class="fa-regular fa-trash-can"></i>';

const chatContent = document.createElement("div");

chatContent.className = "recent-chat-content";

const icon = document.createElement("i");

icon.className = "fa-regular fa-comment";

const title = document.createElement("span");

title.textContent = chatItem.title;

chatContent.appendChild(icon);
chatContent.appendChild(title);

btn.appendChild(deleteBtn);
btn.appendChild(chatContent);
// ======================================================
// MOBILE SWIPE DELETE
// ======================================================

let swipeStartX = 0;
let swipeStartY = 0;
let swipeCurrentX = 0;
let swipeTracking = false;
let swipeOpened = false;

chatContent.addEventListener("touchstart", function (e) {

    if (window.innerWidth > 768) {
        return;
    }

    if (!e.touches || !e.touches.length) {
        return;
    }

    swipeStartX = e.touches[0].clientX;
    swipeStartY = e.touches[0].clientY;
    swipeCurrentX = swipeStartX;
    swipeTracking = true;

    // Previous swipe state reset
    chatContent.style.transform =
        "translate3d(0, 0, 0)";

    deleteBtn.style.opacity = "0";
    deleteBtn.style.pointerEvents = "none";

    swipeOpened = false;

}, { passive: true });


chatContent.addEventListener("touchmove", function (e) {

    if (!swipeTracking || window.innerWidth > 768) {
        return;
    }

    if (!e.touches || !e.touches.length) {
        return;
    }

    swipeCurrentX = e.touches[0].clientX;

    const deltaX = swipeCurrentX - swipeStartX;

    const deltaY = Math.abs(
        e.touches[0].clientY - swipeStartY
    );

    // Vertical scrolling ko preserve karo
    if (deltaY > Math.abs(deltaX)) {
        swipeTracking = false;
        return;
    }

    // Sirf RIGHT swipe
    if (deltaX > 0) {

        const distance = Math.min(deltaX, 90);

        chatContent.style.transform =
    `translate3d(${distance}px, 0, 0)`;
    }

}, { passive: true });


chatContent.addEventListener("touchend", function () {

    if (!swipeTracking || window.innerWidth > 768) {
        return;
    }

    const deltaX =
        swipeCurrentX - swipeStartX;

    swipeTracking = false;

    if (deltaX >= 70) {

    chatContent.style.transform =
    "translate3d(78px, 0, 0)";

    deleteBtn.style.opacity = "1";
    deleteBtn.style.pointerEvents = "auto";

    swipeOpened = true;

} else {

    chatContent.style.transform =
        "translate3d(0, 0, 0)";

    deleteBtn.style.opacity = "0";
    deleteBtn.style.pointerEvents = "none";

    swipeOpened = false;
}

});
// ======================================================
// DELETE BUTTON ACTION
// ======================================================

deleteBtn.addEventListener("click", function (e) {

    e.preventDefault();
    e.stopPropagation();

    deleteChat(
        chatItem.id,
        btn
    );

});

           // ======================================================
// CHAT ACTION MENU
// ======================================================

let chatActionMenu = null;

function closeChatActionMenu() {

    if (chatActionMenu) {
        chatActionMenu.remove();
        chatActionMenu = null;
    }

}

function showChatActionMenu(chatItem, button) {

    closeChatActionMenu();

    const menu = document.createElement("div");

    menu.className = "chat-action-menu";

    menu.innerHTML = `
        <button type="button" data-action="pin">
            <i class="fa-solid fa-thumbtack"></i>
            <span>${chatItem.pinned ? "Unpin" : "Pin"}</span>
        </button>

        <button type="button" data-action="rename">
            <i class="fa-solid fa-pen"></i>
            <span>Rename</span>
        </button>

        <button type="button" data-action="tag">
            <i class="fa-solid fa-tag"></i>
            <span>Tag</span>
        </button>
    `;

    document.body.appendChild(menu);

    chatActionMenu = menu;

    const rect = button.getBoundingClientRect();

    const menuWidth = menu.offsetWidth || 180;
    const menuHeight = menu.offsetHeight || 150;

    let left = rect.left;
    let top = rect.bottom + 6;

    if (left + menuWidth > window.innerWidth - 10) {
        left = window.innerWidth - menuWidth - 10;
    }

    if (top + menuHeight > window.innerHeight - 10) {
        top = rect.top - menuHeight - 6;
    }

    menu.style.left = Math.max(10, left) + "px";
    menu.style.top = Math.max(10, top) + "px";

    menu.querySelectorAll("button").forEach(function (actionButton) {

        actionButton.addEventListener("click", function (event) {

            event.preventDefault();
            event.stopPropagation();

            const action = actionButton.dataset.action;

            closeChatActionMenu();

            if (action === "rename") {
                renameChat(chatItem.id);
                return;
            }

            if (action === "pin") {
                togglePinChat(chatItem.id, Boolean(chatItem.pinned));
                return;
            }

            if (action === "tag") {
                editChatTag(chatItem.id, chatItem.tag || "");
            }

        });

    });
}


// Close menu when clicking somewhere else

document.addEventListener("click", function (event) {

    if (
        chatActionMenu &&
        !chatActionMenu.contains(event.target)
    ) {
        closeChatActionMenu();
    }

});


// Desktop right-click

btn.addEventListener("contextmenu", function (e) {

    e.preventDefault();
    e.stopPropagation();

    showChatActionMenu(chatItem, btn);

});


// Mobile long press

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

        title: "Chat tag",

        value: currentTag || "",

        placeholder: "e.g. Work, Study, Important",

        saveText: "Save tag",

        onSave: async function (tag) {

            if (tag.length > 30) {

                alert(
                    "Tag must be 30 characters or less."
                );

                return false;
            }

            try {

                const res = await fetch("/tag_chat", {

                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        id: id,
                        tag: tag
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
                        "Could not update tag."
                    );

                    return false;
                }

                await loadConversations();

                return true;

            } catch (error) {

                console.error(
                    "TAG CHAT ERROR:",
                    error
                );

                return false;

            }

        }

    });

}
// ======================================================
// CHAT INPUT MODAL
// ======================================================

function showChatInputModal({
    title,
    value = "",
    placeholder = "",
    saveText = "Save",
    onSave
}) {

    const existing = document.getElementById(
        "chatInputModal"
    );

    if (existing) {
        existing.remove();
    }

    const overlay = document.createElement("div");

    overlay.id = "chatInputModal";
    overlay.className = "chat-input-modal";

    overlay.innerHTML = `
        <div class="chat-input-modal-card" role="dialog" aria-modal="true">

            <div class="chat-input-modal-header">

                <div class="chat-input-modal-icon">
                    <i class="fa-solid fa-pen"></i>
                </div>

                <div>
                    <h3>${title}</h3>
                    <p>Make a change to this chat.</p>
                </div>

                <button
                    type="button"
                    class="chat-input-modal-close"
                    aria-label="Close"
                >
                    <i class="fa-solid fa-xmark"></i>
                </button>

            </div>

            <div class="chat-input-modal-body">

                <input
                    type="text"
                    class="chat-input-modal-field"
                    maxlength="60"
                    placeholder="${placeholder}"
                    value="${value.replace(/"/g, "&quot;")}"
                    autocomplete="off"
                >

            </div>

            <div class="chat-input-modal-actions">

                <button
                    type="button"
                    class="chat-input-modal-cancel"
                >
                    Cancel
                </button>

                <button
                    type="button"
                    class="chat-input-modal-save"
                >
                    ${saveText}
                </button>

            </div>

        </div>
    `;

    document.body.appendChild(overlay);

    const field = overlay.querySelector(
        ".chat-input-modal-field"
    );

    const closeBtn = overlay.querySelector(
        ".chat-input-modal-close"
    );

    const cancelBtn = overlay.querySelector(
        ".chat-input-modal-cancel"
    );

    const saveBtn = overlay.querySelector(
        ".chat-input-modal-save"
    );

    function close() {
        overlay.remove();
    }

    closeBtn.addEventListener("click", close);
    cancelBtn.addEventListener("click", close);

    overlay.addEventListener("click", function (event) {

        if (event.target === overlay) {
            close();
        }

    });

    saveBtn.addEventListener("click", async function () {

        const result = await onSave(
            field.value.trim()
        );

        if (result !== false) {
            close();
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

async function deleteChat(id, button = null) {

    const confirmed = window.confirm(
        "Delete this chat? This removes it from your account and cannot be undone."
    );

    if (!confirmed) {
        return;
    }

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

        if (!data.success) {

            alert(
                data.error ||
                "Could not delete this chat."
            );

            return;
        }

        const chatButton =
            button ||
            document.querySelector(
                `.recent-chat[data-chat-id="${id}"]`
            );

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

    } catch (error) {

        console.error(
            "DELETE CHAT ERROR:",
            error
        );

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