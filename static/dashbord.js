// ======================================================
// DOM
// ======================================================

const totalChats =
    document.getElementById("totalChats");

const lastLogin =
    document.getElementById("lastLogin");

const activityList =
    document.getElementById("activityList");

const logoutBtn =
    document.querySelector('a[href="/logout"]');

// ======================================================
// LOAD DASHBOARD
// ======================================================

window.addEventListener("load", function () {

    loadDashboard();

});

// ======================================================
// LOAD DATA
// ======================================================

async function loadDashboard() {

    try {

        const res = await fetch("/me");

        const data = await res.json();

        if (!data.logged_in) {

            window.location.href = "/login";

            return;

        }

        addActivity(

            "Welcome " +

            (data.user.username || "User")

        );

    }

    catch (err) {

        console.error(err);

    }

}

// ======================================================
// ACTIVITY
// ======================================================

function addActivity(text) {

    if (!activityList) return;

    const item = document.createElement("div");

    item.className = "activity-item";

    item.textContent = text;

    activityList.prepend(item);

}
// ======================================================
// LOAD CHAT COUNT
// ======================================================

async function loadChatCount() {

    try {

        const res = await fetch("/conversations");

        const data = await res.json();

        if (totalChats) {

            totalChats.textContent = data.length;

        }

    }

    catch (err) {

        console.error(err);

    }

}

loadChatCount();

// ======================================================
// LAST LOGIN
// ======================================================

function updateLastLogin() {

    if (!lastLogin) return;

    const now = new Date();

    lastLogin.textContent =
        now.toLocaleString();

}

updateLastLogin();

// ======================================================
// LOGOUT CONFIRMATION
// ======================================================

if (logoutBtn) {

    logoutBtn.addEventListener("click", function (e) {

        const ok = confirm(
            "Are you sure you want to logout?"
        );

        if (!ok) {

            e.preventDefault();

        }

    });

}

// ======================================================
// AUTO REFRESH
// ======================================================

setInterval(function () {

    loadChatCount();

}, 30000);
// ======================================================
// CARD COUNT ANIMATION
// ======================================================

function animateNumber(element, target) {

    if (!element) return;

    let current = 0;

    const step = Math.max(1, Math.ceil(target / 25));

    const timer = setInterval(function () {

        current += step;

        if (current >= target) {

            current = target;

            clearInterval(timer);

        }

        element.textContent = current;

    }, 20);

}

window.addEventListener("load", function () {

    if (totalChats) {

        const value = parseInt(totalChats.textContent) || 0;

        totalChats.textContent = "0";

        animateNumber(totalChats, value);

    }

});

// ======================================================
// LIVE TIME
// ======================================================

function updateClock() {

    const version =
        document.getElementById("dashboardVersion");

    if (!version) return;

    const now = new Date();

    version.textContent =
        "Online • " + now.toLocaleTimeString();

}

setInterval(updateClock, 1000);

updateClock();

// ======================================================
// WELCOME ACTIVITY
// ======================================================

addActivity("Dashboard loaded successfully.");

addActivity("AI services are online.");

addActivity("System ready.");

// ======================================================
// FUTURE ADMIN HOOK
// ======================================================

function openAdminPanel() {

    window.location.href = "/admin";

}

// ======================================================
// DEBUG
// ======================================================

console.log("Dashboard Loaded Successfully");