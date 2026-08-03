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

if (sidebarToggle && sidebar) {

    sidebarToggle.onclick = () => {

        sidebar.classList.toggle("collapsed");

    };

}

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
// ======================================================
// IMAGE PREVIEW
// ======================================================

if (imageInput) {

    imageInput.onchange = function () {

        const file = imageInput.files[0];

        if (!file) return;

        previewImg.src = URL.createObjectURL(file);

        imagePreview.style.display = "flex";

    };

}

if (removeImage) {

    removeImage.onclick = function () {

        imageInput.value = "";

        previewImg.src = "";

        imagePreview.style.display = "none";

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

        copyBtn.innerHTML =
            '<i class="fa-regular fa-copy"></i>';

        copyBtn.onclick = async function () {

            await navigator.clipboard.writeText(text);

            copyBtn.innerHTML =
                '<i class="fa-solid fa-check"></i>';

            setTimeout(() => {

                copyBtn.innerHTML =
                    '<i class="fa-regular fa-copy"></i>';

            }, 1200);

        };

        bubble.appendChild(copyBtn);

    }

    message.appendChild(bubble);
    // ======================================================
// SHOW IMAGE IN CHAT
// ======================================================

if (type === "user" && imageInput.files.length > 0) {

    const img = document.createElement("img");

    img.src = URL.createObjectURL(imageInput.files[0]);

    img.className = "chat-image";

    bubble.appendChild(img);

}

    chat.appendChild(message);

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
// SEND MESSAGE
// ======================================================

async function sendMessage() {

    if (!chat || !input || !sendBtn) return;

    const message = input.value.trim();

    const image =
    imageInput && imageInput.files.length
        ? imageInput.files[0]
        : cameraInput && cameraInput.files.length
        ? cameraInput.files[0]
        : null;
        console.log("IMAGE =", image);

    if (message === "" && !image) return;

    hideWelcome();

    addMessage(
        "You",
        message || "📷 Image",
        "user"
    );

    input.value = "";

    if (imageInput) {
        imageInput.value = "";
        imagePreview.style.display = "none";
previewImg.src = "";
    }

    showTyping();

    sendBtn.disabled = true;

    const formData = new FormData();

    formData.append("message", message);
    if (documentInput && documentInput.files.length) {

    formData.append("document", documentInput.files[0]);

}

    if (image) {

        formData.append("image", image);

    }

    try {

        const res = await fetch("/ask", {

            method: "POST",

            body: formData

        });

        const data = await res.json();

        hideTyping();

        addMessage(

            "AI",

            data.reply ||
            data.error ||
            "No response",

            "ai"

        );

    }

    catch (err) {

        hideTyping();

        console.error(err);

        addMessage(

            "System",

            "Server Error",

            "ai"

        );

    }

    sendBtn.disabled = false;

    input.focus();

}
// ======================================================
// LOAD CONVERSATIONS
// ======================================================

async function loadConversations() {

    if (!recentChats) return;

    try {

        const res = await fetch("/conversations");

        const chats = await res.json();

        recentChats.innerHTML = "";

        chats.forEach(chatItem => {

            const btn = document.createElement("button");

            btn.className = "recent-chat";

            btn.innerHTML = `
    <i class="fa-regular fa-comment"></i>
    <span>${chatItem.title}</span>
`;

            btn.onclick = () => {

                loadConversation(chatItem.id);

            };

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

            await fetch("/new_chat", {

                method: "POST"

            });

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