// ======================================================
// DOM
// ======================================================

const totalUsers =
    document.getElementById("totalUsers");

const totalChats =
    document.getElementById("totalChats");

const totalRequests =
    document.getElementById("totalRequests");

const onlineUsers =
    document.getElementById("onlineUsers");

const userTable =
    document.getElementById("userTable");

const refreshBtn =
    document.getElementById("refreshBtn");

// ======================================================
// PAGE LOAD
// ======================================================

window.addEventListener("load", function () {

    loadDashboard();

    loadUsers();

});

// ======================================================
// LOAD DASHBOARD
// ======================================================

async function loadDashboard() {

    try {

        const res = await fetch("/admin/stats");

        const data = await res.json();

        if (totalUsers) {

            totalUsers.textContent =
                data.total_users || 0;

        }

        if (totalChats) {

            totalChats.textContent =
                data.total_chats || 0;

        }

        if (totalRequests) {

            totalRequests.textContent =
                data.total_requests || 0;

        }

        if (onlineUsers) {

            onlineUsers.textContent =
                data.online_users || 0;

        }

    }

    catch (err) {

        console.error(err);

    }

}
// ======================================================
// LOAD USERS
// ======================================================

async function loadUsers() {

    try {

        const res = await fetch("/admin/users");

        const users = await res.json();

        if (!userTable) return;

        userTable.innerHTML = "";

        if (users.length === 0) {

            userTable.innerHTML = `

                <tr>

                    <td colspan="6"
                        style="text-align:center;padding:30px;">

                        No Users Found

                    </td>

                </tr>

            `;

            return;

        }

        users.forEach(user => {

            const row = document.createElement("tr");

            row.innerHTML = `

                <td data-label="ID">${user.id}</td>

                <td data-label="Username">${user.username}</td>

                <td data-label="Email">${user.email}</td>

                <td data-label="Role">${user.role}</td>

                <td data-label="Status">

                    <span class="status">

                        Active

                    </span>

                </td>

                <td data-label="Actions">

                    <button
                        class="edit-btn"
                        onclick="editUser(${user.id})">

                        Edit

                    </button>

                    <button
                        class="delete-btn"
                        onclick="deleteUser(${user.id})">

                        Delete

                    </button>

                </td>

            `;

            userTable.appendChild(row);

        });

    }

    catch (err) {

        console.error(err);

    }

}

// ======================================================
// DELETE USER
// ======================================================

async function deleteUser(id) {

    const ok = confirm(
        "Delete this user?"
    );

    if (!ok) return;

    try {

        const res = await fetch("/admin/delete_user", {

            method: "POST",

            headers: {

                "Content-Type": "application/json"

            },

            body: JSON.stringify({

                id: id

            })

        });

        const data = await res.json();

        if (data.success) {

            loadUsers();

            loadDashboard();

        }

        else {

            alert(data.error || "Delete Failed");

        }

    }

    catch (err) {

        console.error(err);

    }

}

// ======================================================
// EDIT USER
// ======================================================

function editUser(id) {

    alert(
        "Edit User ID : " + id +
        "\n\nComing Soon..."
    );

}
// ======================================================
// REFRESH BUTTON
// ======================================================

if (refreshBtn) {

    refreshBtn.addEventListener("click", function () {

        loadDashboard();

        loadUsers();

        updateClock();

    });

}

// ======================================================
// COUNTER ANIMATION
// ======================================================

function animateValue(element, target) {

    if (!element) return;

    let current = 0;

    target = Number(target) || 0;

    const step = Math.max(1, Math.ceil(target / 30));

    const timer = setInterval(function () {

        current += step;

        if (current >= target) {

            current = target;

            clearInterval(timer);

        }

        element.textContent = current;

    }, 20);

}

// ======================================================
// LIVE CLOCK
// ======================================================

function updateClock() {

    const version =
        document.getElementById("adminVersion");

    if (!version) return;

    version.textContent =
        "Online • " +
        new Date().toLocaleTimeString();

}

setInterval(updateClock, 1000);

updateClock();

// ======================================================
// AUTO REFRESH
// ======================================================

setInterval(function () {

    loadDashboard();

    loadUsers();

}, 60000);

// ======================================================
// BUTTON EVENTS
// ======================================================

const addUserBtn =
    document.getElementById("addUserBtn");

if (addUserBtn) {

    addUserBtn.addEventListener("click", function () {

        alert(
            "Add User feature will be implemented next."
        );

    });

}

// ======================================================
// INITIAL ANIMATION
// ======================================================

window.addEventListener("load", function () {

    setTimeout(function () {

        animateValue(totalUsers, totalUsers.textContent);

        animateValue(totalChats, totalChats.textContent);

        animateValue(totalRequests, totalRequests.textContent);

        animateValue(onlineUsers, onlineUsers.textContent);

    }, 300);

});

// ======================================================
// DEBUG
// ======================================================

console.log("Admin Dashboard Loaded Successfully");
