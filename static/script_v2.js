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
function showImagePreview(file) {

    if (!file || !previewImg || !imagePreview) {
        return;
    }

    previewImg.src = URL.createObjectURL(file);

    imagePreview.style.display = "flex";

}

function clearImageInputs() {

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
        previewImg.src = "";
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

    const body = document.createElement("div");
    body.className = "text";
    body.textContent = text;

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

    if (imageFile) {

        const img = document.createElement("img");

        img.src = URL.createObjectURL(imageFile);

        img.className = "chat-image";

        bubble.appendChild(img);

    }

}

   chat.appendChild(message);

requestAnimationFrame(() => {
    chat.scrollTop = chat.scrollHeight;
});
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

    hideWelcome();

    addMessage(
        "You",
        message || "📷 Image",
        "user"
    );

    input.value = "";
    input.style.height = "28px";

    clearImageInputs();

    showTyping();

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

            hideTyping();
            sendBtn.disabled = false;
            return;

        }

        if (res.status === 403) {

            hideTyping();
            sendBtn.disabled = false;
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

        hideTyping();

        console.error(
            "SEND MESSAGE ERROR:",
            err
        );

        addMessage(
            "System",
            "Server Error",
            "ai"
        );
    }

    sendBtn.disabled = false;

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

            btn.appendChild(icon);
            btn.appendChild(title);

            btn.onclick = () => {

                openConversation(chatItem.id, btn);

            };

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
function resetMobileViewportHeight() {

    document.documentElement.style.setProperty(
        "--keyboard-offset",
        "0px"
    );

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

    const inset = Math.max(
        0,
        window.innerHeight - viewport.height - viewport.offsetTop
    );

    document.documentElement.style.setProperty(
        "--keyboard-offset",
        inset + "px"
    );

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

window.addEventListener(
    "orientationchange",
    syncMobileViewportHeight
);

if (input) {

    input.addEventListener("focus", syncMobileViewportHeight);
    input.addEventListener("blur", syncMobileViewportHeight);

}