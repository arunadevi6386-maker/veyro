console.log("Script Loaded");

console.log(document.getElementById("sendBtn"));
console.log(document.getElementById("message"));
console.log(document.getElementById("chat"));

// ================= New Chat =================

const newChatBtn = document.getElementById("newChatBtn");

newChatBtn.addEventListener("click", async function () {

    const res = await fetch("/new_chat", {
        method: "POST"
    });

    // Chat clear
    chat.innerHTML = "";

    // Welcome Screen wapas show
    chat.innerHTML = `
        <div id="welcomeScreen" class="welcome-screen">

            <div class="welcome-logo">
                ✨
            </div>

            <h1>AI Website</h1>

            <p>
                What would you like to do today?
            </p>

            <div class="quick-actions">

                <button class="quick-card">💻 Code</button>
                <button class="quick-card">🌐 Search</button>
                <button class="quick-card">📄 PDF</button>
                <button class="quick-card">🖼 Image</button>

            </div>

        </div>
    `;

    input.value = "";
    imageInput.value = "";
    input.focus();

});

const chat = document.getElementById("chat");
const input = document.getElementById("message");
// ================= Auto Resize =================

input.addEventListener("input", function () {

    this.style.height = "auto";

    this.style.height = this.scrollHeight + "px";

});
const sendBtn = document.getElementById("sendBtn");
const typing = document.getElementById("typing");
const imageInput = document.getElementById("imageInput");
// ================= Image Preview =================

imageInput.addEventListener("change", function () {

    const file = imageInput.files[0];

    if (!file) return;

    const reader = new FileReader();

    reader.onload = function (e) {

        addMessage(
            "You",
            "📷 " + file.name,
            "user"
        );

    };

    reader.readAsDataURL(file);

});
const micBtn = document.getElementById("micBtn");
console.log("script loaded");

let voiceMode = false;

// ================= Message =================

function addMessage(sender, text, type) {

    const message = document.createElement("div");
    message.className = "message " + type;

    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.textContent = type === "user" ? "🧑" : "🤖";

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
        copyBtn.textContent = "📋 Copy";

        copyBtn.onclick = async function () {

            await navigator.clipboard.writeText(text);

            copyBtn.textContent = "✅ Copied";

            setTimeout(() => {

                copyBtn.textContent = "📋 Copy";

            },1500);

        };

        bubble.appendChild(copyBtn);

    }

    if(type==="user"){

        message.appendChild(bubble);
        message.appendChild(avatar);

    }else{

        message.appendChild(avatar);
        message.appendChild(bubble);

    }

    chat.appendChild(message);

    chat.scrollTop = chat.scrollHeight;

}
// ================= Send =================

async function sendMessage() {

    console.log("sendMessage called");

    const message = input.value.trim();
    const image = imageInput.files[0];

    if (message === "" && !image) return;

    // Welcome Screen Hide
    const welcomeScreen = document.getElementById("welcomeScreen");
    if (welcomeScreen) {
        welcomeScreen.style.display = "none";
    }

    addMessage("You", message || "📷 Image Uploaded", "user");

    input.value = "";

    typing.style.display = "block";
    sendBtn.disabled = true;

    const formData = new FormData();
    formData.append("message", message);

    if (image) {
        formData.append("image", image);
    }

    try {

        const res = await fetch("/ask", {
            method: "POST",
            body: formData
        });

        console.log("Response Status:", res.status);

        const data = await res.json();

        typing.style.display = "none";

        const reply = data.reply || data.error || "No response";

        addMessage("AI", reply, "ai");

        // Voice Reply (sirf mic mode me)
        if (voiceMode && "speechSynthesis" in window) {

            window.speechSynthesis.cancel();

            const speech = new SpeechSynthesisUtterance(reply);

            speech.lang = "hi-IN";
            speech.rate = 1;
            speech.pitch = 1;
            speech.volume = 1;

            window.speechSynthesis.speak(speech);

            voiceMode = false;
        }

        imageInput.value = "";
        input.focus();

    } catch (err) {

        typing.style.display = "none";

        addMessage("System", "Server Error", "ai");

        console.error(err);

    }

    sendBtn.disabled = false;
    input.focus();

}

// ================= Buttons =================

sendBtn.addEventListener("click", function () {

    voiceMode = false;
    sendMessage();

});

input.addEventListener("keydown", function (e) {

    if (e.key === "Enter") {

        e.preventDefault();

        voiceMode = false;

        sendMessage();

    }

});

// ================= Voice Input =================

if ("webkitSpeechRecognition" in window) {

    const recognition = new webkitSpeechRecognition();

    recognition.lang = "hi-IN";
    recognition.continuous = false;
    recognition.interimResults = false;

    micBtn.addEventListener("click", function () {

        recognition.start();

    });

    recognition.onresult = function (event) {

        input.value = event.results[0][0].transcript;

        voiceMode = true;

        sendMessage();

    };

    recognition.onerror = function (event) {

        console.log("Voice Error:", event.error);

    };

} else {

    console.log("Speech Recognition not supported.");

}
// ================= Recent Chats =================

async function loadConversations() {

    const res = await fetch("/conversations");
    const data = await res.json();

    const recentChats = document.getElementById("recentChats");
    recentChats.innerHTML = "";

    data.forEach(chat => {

        const item = document.createElement("div");

        item.className = "chat-item";
        item.textContent = chat.title;
        item.dataset.id = chat.id;

        // Left Click -> Open Chat
        item.addEventListener("click", function () {

            document.querySelectorAll(".chat-item").forEach(i => {
                i.classList.remove("active");
            });

            item.classList.add("active");

            loadConversation(chat.id);

        });

        // Right Click -> Rename Chat
        item.addEventListener("contextmenu", async function (e) {

            e.preventDefault();

            const newTitle = prompt("Rename Chat", chat.title);

            if (!newTitle || newTitle.trim() === "") return;

            const res = await fetch("/rename_chat", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    id: chat.id,
                    title: newTitle.trim()
                })
            });

            const result = await res.json();

            if (result.success) {
                loadConversations();
            } else {
                alert(result.error || "Rename failed");
            }

        });

        recentChats.appendChild(item);

    });

}
async function loadConversation(id) {

    const res = await fetch(`/conversation/${id}`);

    const data = await res.json();

    chat.innerHTML = "";

    data.forEach(message => {

        if (message.role === "user") {

            addMessage("You", message.content, "user");

        } else {

            addMessage("AI", message.content, "ai");

        }

    });

}
loadConversations();
// ================= Sidebar Collapse =================

const sidebarToggle = document.getElementById("sidebarToggle");

if(sidebarToggle){

    sidebarToggle.onclick = function(){

        document.querySelector(".sidebar").classList.toggle("collapsed");

    };

}