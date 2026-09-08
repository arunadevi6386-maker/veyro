"use strict";

const API_ROOT = "/admin/api/v1";
const SECTION_TITLES = {
    overview: "Overview",
    users: "Users",
    roles: "Roles & Permissions",
    moderation: "Feedback & Reports",
    "ai-usage": "AI & Usage",
    "ai-models": "AI Models",
    attachments: "Attachments",
    legal: "Legal & Consent",
    audit: "Audit Log",
    health: "System Health",
    settings: "Settings",
};

const state = {
    identity: null,
    permissions: new Set(),
    csrfToken: "",
    activeSection: "overview",
    period: "7d",
    userPage: 1,
    auditPage: 1,
    selectedUsers: new Set(),
    controllers: new Map(),
    refreshTimer: null,
    lastFocused: null,
};

const app = document.getElementById("adminApp");
const nav = document.getElementById("adminNav");
const sidebar = document.getElementById("adminSidebar");
const navScrim = document.getElementById("navScrim");
const pageTitle = document.getElementById("pageTitle");
const pageStatus = document.getElementById("pageStatus");
const periodSelect = document.getElementById("periodSelect");
const adminDialog = document.getElementById("adminDialog");
const dialogTitle = document.getElementById("dialogTitle");
const dialogEyebrow = document.getElementById("dialogEyebrow");
const dialogBody = document.getElementById("dialogBody");
const dialogActions = document.getElementById("dialogActions");
const toastRegion = document.getElementById("toastRegion");


class AdminApiError extends Error {
    constructor(message, status, requestId) {
        super(message);
        this.name = "AdminApiError";
        this.status = status;
        this.requestId = requestId || null;
    }
}


function text(value, fallback = "—") {
    if (value === null || value === undefined || value === "") {
        return fallback;
    }
    return String(value);
}


function number(value) {
    return new Intl.NumberFormat().format(Number(value) || 0);
}


function bytes(value) {
    let size = Math.max(0, Number(value) || 0);
    const units = ["B", "KB", "MB", "GB"];
    let unit = 0;
    while (size >= 1024 && unit < units.length - 1) {
        size /= 1024;
        unit += 1;
    }
    return `${size >= 10 || unit === 0 ? size.toFixed(0) : size.toFixed(1)} ${units[unit]}`;
}


function dateTime(value) {
    if (!value) return "Never";
    const parsed = new Date(value);
    if (Number.isNaN(parsed.getTime())) return text(value);
    return parsed.toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
}


function element(tag, options = {}, children = []) {
    const node = document.createElement(tag);
    Object.entries(options).forEach(function ([key, value]) {
        if (value === undefined || value === null) return;
        if (key === "className") {
            node.className = value;
        } else if (key === "text") {
            node.textContent = value;
        } else if (key === "dataset") {
            Object.entries(value).forEach(function ([dataKey, dataValue]) {
                node.dataset[dataKey] = String(dataValue);
            });
        } else if (key === "checked") {
            node.checked = Boolean(value);
        } else if (key === "disabled") {
            node.disabled = Boolean(value);
        } else if (key in node && key !== "style") {
            node[key] = value;
        } else {
            node.setAttribute(key, String(value));
        }
    });
    const normalized = Array.isArray(children) ? children : [children];
    normalized.forEach(function (child) {
        if (child === null || child === undefined) return;
        node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    });
    return node;
}


function clear(node) {
    if (node) node.replaceChildren();
}


function hasPermission(permission) {
    return state.permissions.has(permission);
}


function setStatus(message) {
    if (pageStatus) pageStatus.textContent = message || "";
}


function toast(message, kind = "success") {
    if (!toastRegion) return;
    const item = element("div", { className: `toast ${kind}` });
    toastRegion.appendChild(item);
    if (window.VeyroNoticeLifetime?.show) {
        window.VeyroNoticeLifetime.show({
            surface: item,
            message,
            type: kind,
            removeOnDismiss: true,
            dismissLabel: "Dismiss notification",
        });
        return;
    }
    item.textContent = message;
}


function skeleton(container, count = 4) {
    clear(container);
    for (let index = 0; index < count; index += 1) {
        container.appendChild(element("div", { className: "skeleton", "aria-hidden": "true" }));
    }
}


function emptyState(container, message) {
    clear(container);
    container.appendChild(element("div", { className: "empty-state", text: message }));
}


function errorState(container, error, retry) {
    clear(container);
    const wrapper = element("div", { className: "error-state" });
    wrapper.appendChild(element("p", { text: error.message || "This section could not be loaded." }));
    if (typeof retry === "function") {
        const button = element("button", { type: "button", text: "Retry" });
        button.addEventListener("click", retry, { once: true });
        wrapper.appendChild(button);
    }
    container.appendChild(wrapper);
}


async function api(path, options = {}) {
    const method = String(options.method || "GET").toUpperCase();
    const abortKey = options.abortKey;
    if (abortKey && state.controllers.has(abortKey)) {
        state.controllers.get(abortKey).abort();
    }
    const controller = new AbortController();
    if (abortKey) state.controllers.set(abortKey, controller);
    const headers = new Headers(options.headers || {});
    headers.set("Accept", options.responseType === "blob" ? "text/csv, application/json" : "application/json");
    if (method !== "GET" && method !== "HEAD") {
        headers.set("Content-Type", "application/json");
        headers.set("X-CSRF-Token", state.csrfToken);
    }
    try {
        const response = await fetch(path, {
            method,
            headers,
            body: options.body === undefined ? undefined : JSON.stringify(options.body),
            signal: controller.signal,
            credentials: "same-origin",
        });
        if (!response.ok) {
            const payload = await response.json().catch(function () { return null; });
            const message = payload && payload.error
                ? payload.error
                : "The administration request failed.";
            throw new AdminApiError(message, response.status, payload && payload.request_id);
        }
        if (options.responseType === "blob") {
            return { data: await response.blob(), headers: response.headers };
        }
        const payload = await response.json().catch(function () { return null; });
        if (!payload || payload.ok === false) {
            const message = payload && payload.error
                ? payload.error
                : "The administration request failed.";
            throw new AdminApiError(message, response.status, payload && payload.request_id);
        }
        return payload;
    } finally {
        if (abortKey && state.controllers.get(abortKey) === controller) {
            state.controllers.delete(abortKey);
        }
    }
}


function buildQuery(values) {
    const params = new URLSearchParams();
    Object.entries(values).forEach(function ([key, value]) {
        if (value !== "" && value !== null && value !== undefined) {
            params.set(key, String(value));
        }
    });
    return params.toString();
}


async function triggerDownload(path, filename = "veyro-export.csv") {
    try {
        const response = await api(path, { responseType: "blob" });
        const url = URL.createObjectURL(response.data);
        const link = element("a", { href: url, download: filename });
        document.body.appendChild(link);
        link.click();
        link.remove();
        URL.revokeObjectURL(url);
    } catch (error) {
        toast(error.message, "error");
    }
}


function metricCard(label, value, note, tone) {
    const card = element("article", { className: "metric-card" });
    card.appendChild(element("p", { text: label }));
    card.appendChild(element("strong", { text: text(value) }));
    if (note) card.appendChild(element("small", { className: tone || "", text: note }));
    return card;
}


function statusBadge(value) {
    return element("span", {
        className: `status-badge ${String(value || "").toLowerCase()}`,
        text: text(value),
    });
}


function tableCell(label, child) {
    const cell = element("td", { dataset: { label } });
    cell.append(child instanceof Node ? child : document.createTextNode(text(child)));
    return cell;
}


function recordItem(title, meta, body) {
    const item = element("article", { className: "record-item" });
    const heading = element("div", { className: "record-heading" });
    heading.appendChild(element("strong", { text: title }));
    heading.appendChild(element("small", { text: meta }));
    item.appendChild(heading);
    if (body) item.appendChild(element("p", { text: body }));
    return item;
}


function openDialog(title, content, actions = [], eyebrow = "Administration") {
    state.lastFocused = document.activeElement;
    dialogTitle.textContent = title;
    dialogEyebrow.textContent = eyebrow;
    clear(dialogBody);
    clear(dialogActions);
    dialogBody.append(content);
    actions.forEach(function (action) {
        const button = element("button", {
            type: action.type || "button",
            className: action.danger ? "danger-button" : "secondary-button",
            text: action.label,
            disabled: action.disabled,
        });
        button.addEventListener("click", action.run);
        dialogActions.appendChild(button);
    });
    const closeButton = element("button", { type: "button", className: "secondary-button", text: "Close" });
    closeButton.addEventListener("click", closeDialog);
    dialogActions.appendChild(closeButton);
    adminDialog.hidden = false;
    adminDialog.setAttribute("aria-hidden", "false");
    adminDialog.showModal();
    window.setTimeout(function () {
        const focusable = adminDialog.querySelector("input, select, textarea, button");
        if (focusable) focusable.focus();
    }, 0);
}


function closeDialog() {
    if (adminDialog.open) {
        adminDialog.close();
        return;
    }
    adminDialog.hidden = true;
    adminDialog.setAttribute("aria-hidden", "true");
}


function requestReauthentication(error, retry) {
    if (!error || error.status !== 401) return false;
    const content = element("div");
    content.appendChild(element("p", { text: "Confirm your local administrator password. Google administrators must sign in again." }));
    const label = element("label", { text: "Administrator password" });
    const password = element("input", { type: "password", autocomplete: "current-password" });
    label.appendChild(password);
    content.appendChild(label);
    openDialog("Recent authentication required", content, [{
        label: "Confirm and continue",
        run: async function (event) {
            const button = event.currentTarget;
            button.disabled = true;
            try {
                await api(`${API_ROOT}/reauth`, { method: "POST", body: { reauth_password: password.value } });
                closeDialog();
                await retry();
            } catch (reauthError) {
                toast(reauthError.message, "error");
                button.disabled = false;
            }
        },
    }], "Sensitive administrator action");
    return true;
}


function trapDialogFocus(event) {
    if (event.key === "Escape") {
        event.preventDefault();
        closeDialog();
        return;
    }
    if (event.key !== "Tab") return;
    const focusable = Array.from(adminDialog.querySelectorAll(
        "button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [href]"
    ));
    if (!focusable.length) return;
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


function closeNavigation() {
    app.classList.remove("nav-open");
    navScrim.hidden = true;
    document.getElementById("openNavBtn").setAttribute("aria-expanded", "false");
}


function openNavigation() {
    app.classList.add("nav-open");
    navScrim.hidden = false;
    document.getElementById("openNavBtn").setAttribute("aria-expanded", "true");
}


function applyPermissions() {
    document.querySelectorAll("[data-permission]").forEach(function (node) {
        node.hidden = !hasPermission(node.dataset.permission);
    });
    document.querySelectorAll("[data-requires]").forEach(function (node) {
        node.hidden = !hasPermission(node.dataset.requires);
    });
    const identity = document.getElementById("adminIdentity");
    clear(identity);
    if (state.identity) {
        identity.appendChild(element("strong", { text: state.identity.username }));
        identity.appendChild(document.createTextNode(`${state.identity.role} · ${state.identity.email}`));
    }
}


async function loadSession() {
    const response = await api(`${API_ROOT}/session`, { abortKey: "session" });
    state.identity = response.data;
    state.csrfToken = response.data.csrf_token;
    state.permissions = new Set(response.data.permissions || []);
    applyPermissions();
}


function comparisonNote(value) {
    if (value === null || value === undefined) return "No prior-period baseline";
    const prefix = value > 0 ? "+" : "";
    return `${prefix}${value}% vs previous period`;
}


async function loadOverview() {
    const cardsNode = document.getElementById("overviewCards");
    const trendNode = document.getElementById("messageTrend");
    skeleton(cardsNode, 8);
    clear(trendNode);
    setStatus("Loading overview…");
    try {
        const response = await api(`${API_ROOT}/overview?period=${encodeURIComponent(state.period)}`, { abortKey: "overview" });
        const data = response.data;
        const cards = data.cards;
        clear(cardsNode);
        const definitions = [
            ["Total users", number(cards.total_users), `${number(cards.active_users.dau)} DAU · ${number(cards.active_users.wau)} WAU`],
            ["New registrations", number(cards.new_registrations), comparisonNote(cards.new_registrations_change), cards.new_registrations_change >= 0 ? "positive" : "negative"],
            ["Conversations", number(cards.conversations), `${number(cards.user_messages)} user · ${number(cards.assistant_messages)} assistant messages`],
            ["Messages in period", number(cards.period_messages), comparisonNote(cards.period_messages_change), cards.period_messages_change >= 0 ? "positive" : "negative"],
            ["AI success rate", cards.ai_success_rate === null ? "Tracking started…" : `${cards.ai_success_rate}%`, `${number(cards.provider_failures)} failures · ${number(cards.provider_rate_limits)} rate limits`],
            ["Provider fallbacks", number(cards.provider_fallbacks), `${text(cards.latency_p50_ms)} ms p50 · ${text(cards.latency_p95_ms)} ms p95`],
            ["Attachments", number(cards.attachment_count), `${bytes(cards.attachment_bytes)} · ${Object.entries(cards.attachment_types || {}).map(function ([kind, count]) { return `${kind} ${number(count)}`; }).join(" · ") || "No attachments"}`],
            ["Feedback", cards.feedback_positive_ratio === null ? "No ratings" : `${cards.feedback_positive_ratio}% positive`, `${number(cards.feedback_good)} up · ${number(cards.feedback_bad)} down`],
            ["Pending reports", number(cards.pending_reports), "Open, reviewing or escalated"],
            ["Login activity", number(cards.login_successes), `${number(cards.login_failures)} failed logins in period`],
            ["Account state", number(cards.suspended_users + cards.deactivated_users), `${number(cards.suspended_users)} suspended · ${number(cards.deactivated_users)} deactivated`],
            ["Account source", number(cards.google_accounts), `${number(cards.local_accounts)} local · ${number(cards.google_accounts)} Google`],
            ["Terms acceptance", `${cards.terms_acceptance_rate}%`, `Current version ${cards.terms_current_version}`],
            ["System", bytes(cards.database_size_bytes), `${number(cards.application_uptime_seconds)}s uptime · version ${cards.application_version}`],
        ];
        definitions.forEach(function (definition) {
            cardsNode.appendChild(metricCard(...definition));
        });
        const tracking = document.getElementById("overviewTracking");
        tracking.textContent = data.tracking.note || `AI tracking started ${dateTime(data.tracking.ai_started_at)}.`;
        renderTrend(trendNode, data.messages_daily);
        setStatus(`Overview updated ${new Date().toLocaleTimeString()}.`);
    } catch (error) {
        if (error.name === "AbortError") return;
        errorState(cardsNode, error, loadOverview);
        setStatus("Overview unavailable.");
    }
}


function renderTrend(container, rows) {
    clear(container);
    if (!rows || !rows.length) {
        emptyState(container, "No message activity exists in this period.");
        return;
    }
    const maximum = Math.max(1, ...rows.flatMap(function (row) {
        return [Number(row.user_messages) || 0, Number(row.assistant_messages) || 0];
    }));
    rows.forEach(function (row) {
        const day = element("div", { className: "trend-day" });
        const bars = element("div", { className: "trend-bars" });
        const user = element("span", {
            className: "trend-bar",
            title: `${row.day}: ${row.user_messages} user messages`,
            "aria-label": `${row.day}: ${row.user_messages} user messages`,
        });
        user.style.height = `${Math.max(2, Number(row.user_messages) / maximum * 100)}%`;
        const assistant = element("span", {
            className: "trend-bar assistant",
            title: `${row.day}: ${row.assistant_messages} assistant messages`,
            "aria-label": `${row.day}: ${row.assistant_messages} assistant messages`,
        });
        assistant.style.height = `${Math.max(2, Number(row.assistant_messages) / maximum * 100)}%`;
        bars.append(user, assistant);
        day.append(bars, element("span", { text: row.day.slice(5) }));
        container.appendChild(day);
    });
}


function formValues(form) {
    const values = {};
    new FormData(form).forEach(function (value, key) {
        values[key] = String(value).trim();
    });
    return values;
}


function currentUserQuery(page = state.userPage) {
    return {
        ...formValues(document.getElementById("userFilters")),
        page,
        page_size: 25,
        direction: "desc",
    };
}


async function loadUsers(page = state.userPage) {
    const tbody = document.getElementById("usersTable");
    clear(tbody);
    tbody.appendChild(element("tr", {}, [element("td", { colSpan: 8, className: "empty-state", text: "Loading users…" })]));
    state.userPage = page;
    const query = currentUserQuery(page);
    const encoded = buildQuery(query);
    const url = new URL(window.location.href);
    Object.entries(query).forEach(function ([key, value]) {
        if (value) url.searchParams.set(`users_${key}`, value);
        else url.searchParams.delete(`users_${key}`);
    });
    history.replaceState(null, "", url);
    try {
        const response = await api(`${API_ROOT}/users?${encoded}`, { abortKey: "users" });
        renderUsers(response.data, response.pagination);
        setStatus(`${number(response.pagination.total)} matching users.`);
    } catch (error) {
        if (error.name === "AbortError") return;
        clear(tbody);
        const cell = element("td", { colSpan: 8 });
        errorState(cell, error, function () { loadUsers(page); });
        tbody.appendChild(element("tr", {}, [cell]));
    }
}


function renderUsers(users, pagination) {
    const tbody = document.getElementById("usersTable");
    clear(tbody);
    if (!users.length) {
        tbody.appendChild(element("tr", {}, [element("td", { colSpan: 8, className: "empty-state", text: "No users match these filters." })]));
    }
    users.forEach(function (user) {
        const row = element("tr");
        const checkbox = element("input", {
            type: "checkbox",
            checked: state.selectedUsers.has(user.id),
            "aria-label": `Select ${user.username}`,
            dataset: { selectUser: user.id },
        });
        row.appendChild(tableCell("Select", checkbox));
        row.appendChild(tableCell("ID", user.id));
        const userCell = element("span");
        userCell.append(element("strong", { text: user.username }), element("br"), element("small", { text: user.email }));
        row.appendChild(tableCell("User", userCell));
        row.appendChild(tableCell("Account", user.account_type));
        row.appendChild(tableCell("Role", user.effective_role));
        row.appendChild(tableCell("Status", statusBadge(user.status)));
        row.appendChild(tableCell("Last login", dateTime(user.last_login_at)));
        const actions = element("div", { className: "row-actions" });
        actions.appendChild(element("button", { type: "button", text: "Details", dataset: { userDetail: user.id } }));
        if (hasPermission("users.manage_status")) {
            const targetStatus = user.status === "active" ? "suspended" : "active";
            actions.appendChild(element("button", {
                type: "button",
                text: targetStatus === "active" ? "Activate" : "Suspend",
                dataset: { userStatus: user.id, status: targetStatus },
            }));
        }
        row.appendChild(tableCell("Actions", actions));
        tbody.appendChild(row);
    });
    renderPagination(document.getElementById("usersPagination"), pagination, loadUsers);
    updateBulkBar();
}


function renderPagination(container, pagination, loader) {
    clear(container);
    container.appendChild(element("span", { text: `Page ${pagination.page} of ${pagination.pages} · ${number(pagination.total)} records` }));
    const previous = element("button", { type: "button", text: "Previous", disabled: pagination.page <= 1 });
    const next = element("button", { type: "button", text: "Next", disabled: pagination.page >= pagination.pages });
    previous.addEventListener("click", function () { loader(pagination.page - 1); });
    next.addEventListener("click", function () { loader(pagination.page + 1); });
    container.append(previous, next);
}


function updateBulkBar() {
    const bar = document.getElementById("bulkBar");
    const count = state.selectedUsers.size;
    bar.hidden = count === 0;
    document.getElementById("bulkCount").textContent = `${count} selected`;
}


async function updateUserStatus(userId, status, button) {
    if (button) button.disabled = true;
    try {
        await api(`${API_ROOT}/users/${userId}/status`, {
            method: "PATCH",
            body: { status },
        });
        toast(`User status changed to ${status}.`);
        await loadUsers();
    } catch (error) {
        toast(error.message, "error");
    } finally {
        if (button && button.isConnected) button.disabled = false;
    }
}


function detailField(label, value) {
    const item = element("div", { className: "detail-item" });
    item.append(element("span", { text: label }), element("strong", { text: text(value) }));
    return item;
}


async function openUserDetail(userId) {
    const loading = element("div", { className: "skeleton" });
    openDialog("User details", loading, [], `User #${userId}`);
    try {
        const response = await api(`${API_ROOT}/users/${userId}`, { abortKey: "user-detail" });
        renderUserDetail(response.data);
    } catch (error) {
        errorState(dialogBody, error, function () { openUserDetail(userId); });
    }
}


function renderUserDetail(user) {
    clear(dialogBody);
    clear(dialogActions);
    dialogTitle.textContent = user.username;
    dialogEyebrow.textContent = `User #${user.id}`;
    const grid = element("div", { className: "detail-grid" });
    [
        ["Email", user.email], ["Account", user.account_type], ["Roles", (user.roles || [user.effective_role]).join(", ")],
        ["Status", user.status], ["Created", dateTime(user.created_at)], ["Last login", dateTime(user.last_login_at)],
        ["Consent", user.terms_version || "Pending"], ["Conversations", number(user.conversation_count)],
        ["Messages", number(user.message_count)], ["Attachments", number(user.attachment_count)],
        ["Last message", dateTime(user.last_message_at)], ["Last feedback", dateTime(user.last_feedback_at)],
    ].forEach(function (entry) { grid.appendChild(detailField(entry[0], entry[1])); });
    dialogBody.appendChild(grid);

    if (hasPermission("roles.manage")) {
        const roleLabel = element("label", { text: "Assign primary role" });
        const select = element("select", { id: "detailRoleSelect" });
        ["user", "support", "moderator", "admin", "superadmin"].forEach(function (role) {
            select.appendChild(element("option", { value: role, text: role, selected: role === user.effective_role }));
        });
        roleLabel.appendChild(select);
        const save = element("button", { type: "button", text: "Save role" });
        save.addEventListener("click", async function () {
            save.disabled = true;
            try {
                await api(`${API_ROOT}/users/${user.id}/role`, { method: "PATCH", body: { role: select.value } });
                toast("Role updated. Existing sessions were revoked.");
                closeDialog();
                loadUsers();
            } catch (error) {
                if (requestReauthentication(error, async function () {
                    await api(`${API_ROOT}/users/${user.id}/role`, { method: "PATCH", body: { role: select.value } });
                    toast("Role updated. Existing sessions were revoked.");
                    await loadUsers();
                })) return;
                toast(error.message, "error");
                save.disabled = false;
            }
        });
        dialogBody.append(roleLabel, save);
    }

    if (hasPermission("users.manage_status")) {
        const noteLabel = element("label", { text: "Private admin note" });
        const note = element("textarea", { maxLength: 1000, placeholder: "Visible only to authorized administrators" });
        noteLabel.appendChild(note);
        const noteButton = element("button", { type: "button", text: "Add note" });
        noteButton.addEventListener("click", async function () {
            noteButton.disabled = true;
            try {
                await api(`${API_ROOT}/users/${user.id}/notes`, { method: "POST", body: { note: note.value } });
                toast("Private note added.");
                openUserDetail(user.id);
            } catch (error) {
                toast(error.message, "error");
                noteButton.disabled = false;
            }
        });
        dialogBody.append(noteLabel, noteButton);
        if (user.admin_notes && user.admin_notes.length) {
            const notes = element("div", { className: "record-list" });
            user.admin_notes.forEach(function (item) {
                notes.appendChild(recordItem(item.author || "Former administrator", dateTime(item.created_at), item.note));
            });
            dialogBody.appendChild(notes);
        }
    }

    const close = element("button", { type: "button", className: "secondary-button", text: "Close" });
    close.addEventListener("click", closeDialog);
    dialogActions.appendChild(close);
    if (hasPermission("users.manage_status")) {
        const revoke = element("button", { type: "button", text: "Revoke sessions" });
        revoke.addEventListener("click", function () { simpleUserPost(user.id, "sessions/revoke", revoke, "Sessions revoked."); });
        const reset = element("button", { type: "button", text: "Reset rate limits" });
        reset.addEventListener("click", function () { simpleUserPost(user.id, "rate-limits/reset", reset, "User rate limits reset."); });
        dialogActions.append(revoke, reset);
        const desiredStatuses = [];
        if (user.status === "active") desiredStatuses.push(["Suspend", "suspended"], ["Deactivate", "deactivated"]);
        if (user.status === "suspended") desiredStatuses.push(["Unsuspend", "active"], ["Deactivate", "deactivated"]);
        if (user.status === "deactivated") desiredStatuses.push(["Reactivate", "active"]);
        desiredStatuses.forEach(function ([label, status]) {
            const statusButton = element("button", {
                type: "button",
                className: status === "active" ? "secondary-button" : "danger-button",
                text: label,
            });
            statusButton.addEventListener("click", async function () {
                statusButton.disabled = true;
                try {
                    await api(`${API_ROOT}/users/${user.id}/status`, { method: "PATCH", body: { status } });
                    toast(`Account ${label.toLowerCase()} action completed.`);
                    closeDialog();
                    await loadUsers();
                } catch (error) {
                    toast(error.message, "error");
                    statusButton.disabled = false;
                }
            });
            dialogActions.appendChild(statusButton);
        });
    }
    if (hasPermission("users.export")) {
        const exportUser = element("button", { type: "button", className: "secondary-button", text: "Export safe data" });
        exportUser.addEventListener("click", function () {
            triggerDownload(`${API_ROOT}/users/${user.id}/export`, `veyro-user-${user.id}.csv`);
        });
        dialogActions.appendChild(exportUser);
    }
    if (hasPermission("users.delete")) {
        const softDelete = element("button", { type: "button", className: "danger-button", text: "Soft-delete" });
        softDelete.addEventListener("click", function () { softDeleteUser(user, softDelete); });
        const permanent = element("button", { type: "button", className: "danger-button", text: "Permanent delete" });
        permanent.addEventListener("click", function () { openPermanentDelete(user); });
        dialogActions.append(softDelete, permanent);
    }
}


async function simpleUserPost(userId, suffix, button, successMessage) {
    button.disabled = true;
    try {
        await api(`${API_ROOT}/users/${userId}/${suffix}`, { method: "POST", body: {} });
        toast(successMessage);
    } catch (error) {
        toast(error.message, "error");
    } finally {
        button.disabled = false;
    }
}


async function softDeleteUser(user, button) {
    button.disabled = true;
    try {
        await api(`${API_ROOT}/users/${user.id}`, { method: "DELETE", body: {} });
        toast("Account soft-deleted.");
        closeDialog();
        loadUsers();
    } catch (error) {
        toast(error.message, "error");
        button.disabled = false;
    }
}


function openPermanentDelete(user) {
    const content = element("div");
    content.appendChild(element("p", { text: "This transaction permanently deletes the account and owned chat data. Immutable audit records remain." }));
    const confirmationLabel = element("label", { text: `Type DELETE ${user.email}` });
    const confirmation = element("input", { autocomplete: "off" });
    confirmationLabel.appendChild(confirmation);
    const passwordLabel = element("label", { text: "Password confirmation if your recent authentication expired" });
    const password = element("input", { type: "password", autocomplete: "current-password" });
    passwordLabel.appendChild(password);
    content.append(confirmationLabel, passwordLabel);
    openDialog("Permanent deletion", content, [{
        label: "Delete permanently",
        danger: true,
        run: async function (event) {
            const button = event.currentTarget;
            button.disabled = true;
            try {
                await api(`${API_ROOT}/users/${user.id}/permanent-delete`, {
                    method: "POST",
                    body: { confirmation: confirmation.value, reauth_password: password.value },
                });
                toast("Account permanently deleted.");
                closeDialog();
                loadUsers();
            } catch (error) {
                toast(error.message, "error");
                button.disabled = false;
            }
        },
    }], `User #${user.id}`);
}


async function bulkAction(action, button) {
    if (!state.selectedUsers.size) return;
    button.disabled = true;
    try {
        if (action === "export") {
            const response = await api(`${API_ROOT}/users/bulk`, {
                method: "POST",
                body: { user_ids: Array.from(state.selectedUsers), action },
                responseType: "blob",
            });
            const url = URL.createObjectURL(response.data);
            const link = element("a", { href: url, download: "veyro-selected-users.csv" });
            document.body.appendChild(link);
            link.click();
            link.remove();
            URL.revokeObjectURL(url);
        } else {
            await api(`${API_ROOT}/users/bulk`, {
                method: "POST",
                body: { user_ids: Array.from(state.selectedUsers), action },
            });
            toast(`Bulk ${action} completed.`);
            state.selectedUsers.clear();
            await loadUsers();
        }
    } catch (error) {
        toast(error.message, "error");
    } finally {
        button.disabled = false;
    }
}


async function loadRoles() {
    const container = document.getElementById("rolesGrid");
    skeleton(container, 4);
    try {
        const response = await api(`${API_ROOT}/roles`, { abortKey: "roles" });
        clear(container);
        response.data.forEach(function (role) {
            const card = element("article", { className: "role-card" });
            card.append(element("h3", { text: role.name }), element("p", { text: role.description }));
            const list = element("ul", { className: "permission-list" });
            role.permissions.forEach(function (permission) { list.appendChild(element("li", { text: permission })); });
            card.appendChild(list);
            container.appendChild(card);
        });
    } catch (error) {
        if (error.name !== "AbortError") errorState(container, error, loadRoles);
    }
}


async function loadModeration() {
    const feedbackList = document.getElementById("feedbackList");
    const reportList = document.getElementById("reportList");
    skeleton(feedbackList, 3);
    skeleton(reportList, 3);
    const reportStatus = document.getElementById("reportStatusFilter").value;
    const feedbackQuery = buildQuery({
        ...formValues(document.getElementById("feedbackFilters")),
        page_size: 25,
    });
    const tasks = [];
    if (hasPermission("feedback.view")) {
        tasks.push(api(`${API_ROOT}/feedback?${feedbackQuery}`, { abortKey: "feedback" }).then(renderFeedback).catch(function (error) {
            if (error.name !== "AbortError") errorState(feedbackList, error, loadModeration);
        }));
    } else {
        emptyState(feedbackList, "Your role cannot view feedback.");
    }
    tasks.push(api(`${API_ROOT}/reports?page_size=25&status=${encodeURIComponent(reportStatus)}`, { abortKey: "reports" }).then(renderReports).catch(function (error) {
        if (error.name !== "AbortError") errorState(reportList, error, loadModeration);
    }));
    await Promise.all(tasks);
}


function renderFeedback(response) {
    const summary = document.getElementById("feedbackSummary");
    const list = document.getElementById("feedbackList");
    clear(summary);
    clear(list);
    const values = response.data.summary;
    [["Thumbs up", values.good], ["Thumbs down", values.bad], ["Positive ratio", values.positive_ratio === null ? "No ratings" : `${values.positive_ratio}%`]].forEach(function (entry) {
        const item = element("div", { className: "mini-metric" });
        item.append(element("small", { text: entry[0] }), element("strong", { text: text(entry[1]) }));
        summary.appendChild(item);
    });
    if (!response.data.items.length) {
        emptyState(list, "No feedback records match this view.");
        return;
    }
    response.data.items.forEach(function (item) {
        list.appendChild(recordItem(
            `${item.rating === "good" ? "Thumbs up" : "Thumbs down"} · message #${item.assistant_message_id}`,
            dateTime(item.updated_at),
            `User #${item.user_id} · conversation #${item.conversation_id}`,
        ));
    });
}


function renderReports(response) {
    const list = document.getElementById("reportList");
    clear(list);
    if (!response.data.length) {
        emptyState(list, "The report queue is empty.");
        return;
    }
    response.data.forEach(function (report) {
        const item = recordItem(
            `${report.category} · report #${report.id}`,
            dateTime(report.created_at),
            `Message #${report.assistant_message_id} · reporter #${report.reporter_user_id || "removed"}`,
        );
        const actions = element("div", { className: "row-actions" });
        actions.appendChild(statusBadge(report.status));
        if (hasPermission("reports.manage")) {
            const update = element("button", { type: "button", text: "Update" });
            update.addEventListener("click", function () { openReportUpdate(report); });
            actions.appendChild(update);
        }
        if (hasPermission("reports.view_content")) {
            const view = element("button", { type: "button", text: "View content" });
            view.addEventListener("click", function () { openReportContent(report.id); });
            actions.appendChild(view);
        }
        item.appendChild(actions);
        list.appendChild(item);
    });
}


function openReportUpdate(report) {
    const content = element("div");
    const statusLabel = element("label", { text: "Queue status" });
    const status = element("select");
    ["open", "reviewing", "resolved", "dismissed", "escalated"].forEach(function (value) {
        status.appendChild(element("option", { value, text: value, selected: value === report.status }));
    });
    statusLabel.appendChild(status);
    const noteLabel = element("label", { text: "Internal resolution note" });
    const note = element("textarea", { maxLength: 1000, value: report.resolution_note || "" });
    noteLabel.appendChild(note);
    content.append(statusLabel, noteLabel);
    openDialog(`Report #${report.id}`, content, [{
        label: "Save report",
        run: async function (event) {
            event.currentTarget.disabled = true;
            try {
                await api(`${API_ROOT}/reports/${report.id}`, {
                    method: "PATCH",
                    body: { status: status.value, resolution_note: note.value },
                });
                toast("Report updated.");
                closeDialog();
                loadModeration();
            } catch (error) {
                toast(error.message, "error");
                event.currentTarget.disabled = false;
            }
        },
    }], "Moderation queue");
}


async function openReportContent(reportId) {
    openDialog(`Report #${reportId} content`, element("div", { className: "skeleton" }), [], "Sensitive audited read");
    try {
        const response = await api(`${API_ROOT}/reports/${reportId}/content`, { abortKey: "report-content" });
        clear(dialogBody);
        const user = element("article", { className: "record-item" }, [element("strong", { text: "User message" }), element("p", { text: response.data.user_content || "Unavailable" })]);
        const assistant = element("article", { className: "record-item" }, [element("strong", { text: "Reported assistant response" }), element("p", { text: response.data.assistant_content || "Unavailable" })]);
        dialogBody.append(user, assistant);
    } catch (error) {
        errorState(dialogBody, error, function () { openReportContent(reportId); });
    }
}


async function loadAiUsage() {
    const cards = document.getElementById("aiCards");
    const table = document.getElementById("aiUsageTable");
    skeleton(cards, 4);
    clear(table);
    try {
        const response = await api(`${API_ROOT}/ai-usage?period=${encodeURIComponent(state.period)}`, { abortKey: "ai-usage" });
        const data = response.data;
        clear(cards);
        cards.append(
            metricCard("Observed requests", number(data.groups.reduce(function (sum, row) { return sum + Number(row.requests || 0); }, 0)), data.tracking_started_at ? `Tracking since ${dateTime(data.tracking_started_at)}` : "Tracking starts with the next request"),
            metricCard("Fallback percentage", data.fallback_percentage === null ? "Tracking started…" : `${data.fallback_percentage}%`, "Configured fallback stages only"),
            metricCard("Latency p50", data.latency_p50_ms === null ? "Unavailable" : `${data.latency_p50_ms} ms`, "Observed provider calls"),
            metricCard("Latency p95", data.latency_p95_ms === null ? "Unavailable" : `${data.latency_p95_ms} ms`, "Observed provider calls"),
        );
        renderAiConfiguration(data.configuration);
        if (!data.groups.length) {
            table.appendChild(element("tr", {}, [element("td", { colSpan: 9, className: "empty-state", text: "Tracking starts when a provider call is observed." })]));
        }
        data.groups.forEach(function (row) {
            const tr = element("tr");
            [row.provider, row.model_id, row.stage, row.requests, row.successes, row.fallbacks, row.rate_limits, row.failures, `${row.average_latency_ms || 0} ms`].forEach(function (value, index) {
                tr.appendChild(tableCell(["Provider", "Model", "Stage", "Requests", "Success", "Fallback", "429", "Failures", "Avg latency"][index], value));
            });
            table.appendChild(tr);
        });
    } catch (error) {
        if (error.name !== "AbortError") errorState(cards, error, loadAiUsage);
    }
}


function renderAiConfiguration(configuration) {
    const container = document.getElementById("aiConfiguration");
    clear(container);
    Object.entries(configuration).forEach(function ([key, value]) {
        const item = element("dl", { className: "definition-item" });
        item.append(element("dt", { text: key.replaceAll("_", " ") }), element("dd", { text: Array.isArray(value) ? value.join(", ") : text(value) }));
        container.appendChild(item);
    });
}


async function loadAttachments() {
    const cards = document.getElementById("attachmentCards");
    skeleton(cards, 4);
    try {
        const response = await api(`${API_ROOT}/attachments`, { abortKey: "attachments" });
        const data = response.data;
        clear(cards);
        cards.append(
            metricCard("Accepted metadata", number(data.accepted_count), data.privacy),
            metricCard("Metadata size", bytes(data.metadata_bytes_total), "Raw files are not stored"),
            metricCard("Zero-byte rejections", number(data.zero_byte_rejections), "Tracking started with admin analytics"),
            metricCard("Orphan metadata", number(data.orphan_metadata_count), data.orphan_metadata_count ? "Review required" : "No orphan rows detected"),
        );
        const types = document.getElementById("attachmentTypes");
        clear(types);
        if (!data.by_type.length) emptyState(types, "No attachment metadata exists.");
        data.by_type.forEach(function (item) {
            types.appendChild(recordItem(item.attachment_type.toUpperCase(), `${number(item.count)} files`, `${bytes(item.total_bytes)} total · ${bytes(item.average_bytes)} average`));
        });
        const failures = document.getElementById("attachmentFailures");
        clear(failures);
        if (!data.rejections.length) emptyState(failures, "No tracked validation failures.");
        data.rejections.forEach(function (item) { failures.appendChild(recordItem(item.category, `${number(item.count)} rejected`, "No filename or content stored")); });
    } catch (error) {
        if (error.name !== "AbortError") errorState(cards, error, loadAttachments);
    }
}


async function loadLegal() {
    const cards = document.getElementById("legalCards");
    const table = document.getElementById("consentTable");
    skeleton(cards, 4);
    clear(table);
    try {
        const response = await api(`${API_ROOT}/legal`, { abortKey: "legal" });
        const data = response.data;
        const summary = data.summary;
        clear(cards);
        cards.append(
            metricCard("Current version", data.current_terms_version, data.legal_text_management),
            metricCard("Current acceptances", number(summary.current_count), `${number(summary.total)} total accounts`),
            metricCard("Outdated", number(summary.outdated_count), "Accepted an earlier version"),
            metricCard("Pending", number(summary.pending_count), `${number(summary.deletion_count)} soft-deleted accounts`),
        );
        if (!data.recent_acceptances.length) {
            table.appendChild(element("tr", {}, [element("td", { colSpan: 6, className: "empty-state", text: "No consent records exist." })]));
        }
        data.recent_acceptances.forEach(function (item) {
            const row = element("tr");
            [item.username, item.email, item.terms_version, dateTime(item.terms_accepted_at), item.registration_source, item.status].forEach(function (value, index) {
                row.appendChild(tableCell(["User", "Email", "Version", "Accepted", "Source", "Status"][index], index === 5 ? statusBadge(value) : value));
            });
            table.appendChild(row);
        });
    } catch (error) {
        if (error.name !== "AbortError") errorState(cards, error, loadLegal);
    }
}


function currentAuditQuery(page = state.auditPage) {
    return { ...formValues(document.getElementById("auditFilters")), page, page_size: 25 };
}


async function loadAudit(page = state.auditPage) {
    state.auditPage = page;
    const table = document.getElementById("auditTable");
    clear(table);
    table.appendChild(element("tr", {}, [element("td", { colSpan: 6, className: "empty-state", text: "Loading audit records…" })]));
    try {
        const response = await api(`${API_ROOT}/audit?${buildQuery(currentAuditQuery(page))}`, { abortKey: "audit" });
        clear(table);
        if (!response.data.length) table.appendChild(element("tr", {}, [element("td", { colSpan: 6, className: "empty-state", text: "No immutable audit records match." })]));
        response.data.forEach(function (item) {
            const row = element("tr");
            [dateTime(item.created_at), item.actor_username || `#${item.actor_user_id || "removed"}`, item.action, `${item.target_type} ${item.target_id || ""}`, statusBadge(item.result), item.request_id].forEach(function (value, index) {
                row.appendChild(tableCell(["Time", "Actor", "Action", "Target", "Result", "Request ID"][index], value));
            });
            table.appendChild(row);
        });
        renderPagination(document.getElementById("auditPagination"), response.pagination, loadAudit);
    } catch (error) {
        if (error.name !== "AbortError") {
            clear(table);
            const cell = element("td", { colSpan: 6 });
            errorState(cell, error, function () { loadAudit(page); });
            table.appendChild(element("tr", {}, [cell]));
        }
    }
}


async function loadHealth() {
    const cards = document.getElementById("healthCards");
    skeleton(cards, 4);
    try {
        const response = await api(`${API_ROOT}/health`, { abortKey: "health" });
        const data = response.data;
        clear(cards);
        cards.append(
            metricCard("Database", data.database.connected ? "Connected" : "Unavailable", `${bytes(data.database.size_bytes)} · schema ${data.database.schema && data.database.schema.version}`),
            metricCard("Process uptime", `${number(data.process_uptime_seconds)} s`, `Version ${data.application_version}`),
            metricCard("Railway volume", data.railway_volume, `Backups: ${data.backups}`),
            metricCard("Recent errors", number(data.recent_errors), `${number(data.recent_rate_limits)} provider rate limits`),
            metricCard("Maintenance", data.maintenance_mode ? "Enabled" : "Disabled", "Administrators bypass maintenance"),
            metricCard("Registration", data.registration_enabled ? "Enabled" : "Disabled", "Login and legal pages remain available"),
        );
        const providers = document.getElementById("providerHealth");
        clear(providers);
        if (!data.recent_provider_status.length) emptyState(providers, "No provider observations in the last 24 hours.");
        data.recent_provider_status.forEach(function (item) {
            providers.appendChild(recordItem(`${item.provider} · ${item.status}`, `${number(item.count)} events`, `Last observed ${dateTime(item.last_seen_at)}`));
        });
        setStatus(`Health updated ${new Date().toLocaleTimeString()}.`);
    } catch (error) {
        if (error.name !== "AbortError") errorState(cards, error, loadHealth);
    }
}


async function loadSettings() {
    const form = document.getElementById("settingsForm");
    skeleton(form, 6);
    try {
        const response = await api(`${API_ROOT}/settings`, { abortKey: "settings" });
        clear(form);
        response.data.forEach(function (setting) { form.appendChild(settingCard(setting)); });
    } catch (error) {
        if (error.name !== "AbortError") errorState(form, error, loadSettings);
    }
}


function modelEnableReason(model) {
    if (!model.configured) return "Provider is not configured";
    if (!model.license_ready) return "License/access required";
    if (!model.routing_enabled) return "Provider routing is disabled";
    if (!model.live_verified) return "Live verification required";
    if (model.health_state === "COOLDOWN") return "Model is cooling down";
    if (!["HEALTHY", "DEGRADED"].includes(model.health_state)) return "Provider is not healthy";
    return "";
}


async function loadAiModels() {
    const table = document.getElementById("aiModelsTable");
    clear(table);
    table.appendChild(element("tr", {}, [element("td", { colSpan: 8, className: "empty-state", text: "Loading approved models…" })]));
    try {
        const response = await api(`${API_ROOT}/ai-models`, { abortKey: "ai-models" });
        clear(table);
        response.data.forEach(function (model) {
            const row = element("tr");
            const controls = element("div", { className: "table-actions" });
            const canManage = hasPermission("settings.manage");
            const test = element("button", { type: "button", text: "Run test", disabled: !canManage, dataset: { modelTest: model.key } });
            const enableReason = modelEnableReason(model);
            const enabled = Boolean(model.user_routing_enabled);
            const toggle = element("button", {
                type: "button",
                text: enabled ? "Disable users" : "Enable users",
                disabled: !canManage || (!enabled && Boolean(enableReason)),
                title: !enabled ? enableReason : "",
                dataset: { modelRouting: model.key, enabled: String(!enabled) },
            });
            controls.append(test, toggle);
            const summary = model.last_failure_class ? `Last: ${model.last_failure_class}` : (model.live_verified ? "Verified" : "Not yet verified");
            [
                `${model.provider} · ${model.model_id}`,
                model.task_classes.join(", "),
                `${statusBadge(model.configured ? "Configured" : "Unconfigured")} ${statusBadge(model.routing_enabled ? "Routing on" : "Routing off")}`,
                `${statusBadge(model.health_state)} ${statusBadge(model.live_verified ? "Verified" : "Unverified")} ${statusBadge(model.license_ready ? "Access ready" : "License needed")}`,
                `${statusBadge(enabled ? "Intent on" : "Intent off")} ${statusBadge(model.user_eligible ? "Eligible" : "Blocked")}`,
                dateTime(model.last_checked_at),
                `${summary}${model.cooldown_until ? ` • Cooldown ${dateTime(model.cooldown_until)}` : ""}`,
                controls,
            ].forEach(function (value, index) {
                row.appendChild(tableCell(["Model", "Tasks", "Provider", "Readiness", "User routing", "Last check", "Failure / cooldown", "Actions"][index], value));
            });
            table.appendChild(row);
        });
        setStatus(`AI model status updated ${new Date().toLocaleTimeString()}.`);
    } catch (error) {
        if (error.name !== "AbortError") {
            clear(table);
            const cell = element("td", { colSpan: 8 });
            errorState(cell, error, loadAiModels);
            table.appendChild(element("tr", {}, [cell]));
        }
    }
}


async function runModelTest(modelKey, button) {
    button.disabled = true;
    try {
        const response = await api(`${API_ROOT}/ai-models/${encodeURIComponent(modelKey)}/test`, { method: "POST", body: {} });
        toast(response.data.live_verified ? "Live verification succeeded." : `Test completed: ${response.data.health_state}.`);
        await loadAiModels();
    } catch (error) {
        toast(error.message, "error");
        button.disabled = false;
    }
}


async function setModelRouting(modelKey, enabled, button) {
    button.disabled = true;
    try {
        await api(`${API_ROOT}/ai-models/${encodeURIComponent(modelKey)}/user-routing`, { method: "PATCH", body: { enabled } });
        toast(enabled ? "Model enabled for users." : "Model disabled for users.");
        await loadAiModels();
    } catch (error) {
        toast(error.message, "error");
        button.disabled = false;
    }
}


function settingCard(setting) {
    const card = element("article", { className: "setting-card" });
    const title = element("strong", { text: setting.setting_key.replaceAll("_", " ") });
    const description = element("p", { text: setting.description });
    const meta = element("p", { className: "setting-meta", text: `Type ${setting.value_type} · updated ${dateTime(setting.updated_at)}` });
    let input;
    if (setting.value_type === "bool") {
        input = element("input", { type: "checkbox", checked: Boolean(setting.value), "aria-label": setting.setting_key });
    } else if (setting.value_type === "int") {
        input = element("input", { type: "number", min: 7, max: 365, value: setting.value });
    } else if (setting.value_type === "datetime") {
        const localValue = setting.value ? String(setting.value).slice(0, 16) : "";
        input = element("input", { type: "datetime-local", value: localValue });
    } else {
        input = element("textarea", { maxLength: 240, value: setting.value || "" });
    }
    input.disabled = !hasPermission("settings.manage");
    const save = element("button", { type: "button", text: "Save setting", disabled: !hasPermission("settings.manage") });
    save.addEventListener("click", async function () {
        save.disabled = true;
        let value;
        if (setting.value_type === "bool") value = input.checked;
        else if (setting.value_type === "int") value = Number(input.value);
        else if (setting.value_type === "datetime") value = input.value ? new Date(input.value).toISOString() : null;
        else value = input.value;
        try {
            await api(`${API_ROOT}/settings/${encodeURIComponent(setting.setting_key)}`, { method: "PATCH", body: { value } });
            toast("Setting saved and audited.");
            loadSettings();
        } catch (error) {
            if (requestReauthentication(error, async function () {
                await api(`${API_ROOT}/settings/${encodeURIComponent(setting.setting_key)}`, { method: "PATCH", body: { value } });
                toast("Setting saved and audited.");
                await loadSettings();
            })) return;
            toast(error.message, "error");
            save.disabled = false;
        }
    });
    card.append(title, description, meta, input, save);
    return card;
}


const loaders = {
    overview: loadOverview,
    users: loadUsers,
    roles: loadRoles,
    moderation: loadModeration,
    "ai-usage": loadAiUsage,
    "ai-models": loadAiModels,
    attachments: loadAttachments,
    legal: loadLegal,
    audit: loadAudit,
    health: loadHealth,
    settings: loadSettings,
};


async function showSection(section, pushHistory = true) {
    if (!SECTION_TITLES[section]) section = "overview";
    const navButton = nav.querySelector(`[data-section="${CSS.escape(section)}"]`);
    if (!navButton || navButton.hidden) {
        section = "overview";
    }
    state.activeSection = section;
    document.querySelectorAll("[data-panel]").forEach(function (panel) {
        const active = panel.dataset.panel === section;
        panel.hidden = !active;
        panel.classList.toggle("is-active", active);
    });
    nav.querySelectorAll("[data-section]").forEach(function (button) {
        if (button.dataset.section === section) button.setAttribute("aria-current", "page");
        else button.removeAttribute("aria-current");
    });
    pageTitle.textContent = SECTION_TITLES[section];
    periodSelect.closest("label").hidden = !["overview", "ai-usage"].includes(section);
    closeNavigation();
    if (pushHistory) history.replaceState(null, "", `${window.location.pathname}${window.location.search}#${section}`);
    setStatus("");
    await loaders[section]();
    document.getElementById("adminContent").focus({ preventScroll: true });
}


function debounce(callback, delay) {
    let timer = null;
    return function (...args) {
        window.clearTimeout(timer);
        timer = window.setTimeout(function () { callback(...args); }, delay);
    };
}


function restoreUserFiltersFromUrl() {
    const params = new URLSearchParams(window.location.search);
    const form = document.getElementById("userFilters");
    Array.from(form.elements).forEach(function (control) {
        if (!control.name) return;
        const value = params.get(`users_${control.name}`);
        if (value !== null) control.value = value;
    });
    const page = Number(params.get("users_page"));
    if (Number.isInteger(page) && page > 0) state.userPage = page;
}


function bindEvents() {
    nav.addEventListener("click", function (event) {
        const button = event.target.closest("[data-section]");
        if (button) showSection(button.dataset.section);
    });
    document.getElementById("openNavBtn").addEventListener("click", openNavigation);
    document.getElementById("closeNavBtn").addEventListener("click", closeNavigation);
    navScrim.addEventListener("click", closeNavigation);
    document.getElementById("refreshBtn").addEventListener("click", function (event) {
        const button = event.currentTarget;
        button.disabled = true;
        Promise.resolve(loaders[state.activeSection]()).finally(function () { button.disabled = false; });
    });
    periodSelect.addEventListener("change", function () {
        state.period = periodSelect.value;
        if (["overview", "ai-usage"].includes(state.activeSection)) loaders[state.activeSection]();
    });

    const userFilters = document.getElementById("userFilters");
    const debouncedUsers = debounce(function () { loadUsers(1); }, 320);
    userFilters.addEventListener("input", function (event) {
        if (event.target.name === "q") debouncedUsers();
    });
    userFilters.addEventListener("change", function (event) {
        if (event.target.name !== "q") loadUsers(1);
    });
    document.getElementById("usersTable").addEventListener("change", function (event) {
        const checkbox = event.target.closest("[data-select-user]");
        if (!checkbox) return;
        const userId = Number(checkbox.dataset.selectUser);
        if (checkbox.checked) state.selectedUsers.add(userId);
        else state.selectedUsers.delete(userId);
        updateBulkBar();
    });
    document.getElementById("usersTable").addEventListener("click", function (event) {
        const detail = event.target.closest("[data-user-detail]");
        if (detail) openUserDetail(Number(detail.dataset.userDetail));
        const status = event.target.closest("[data-user-status]");
        if (status) updateUserStatus(Number(status.dataset.userStatus), status.dataset.status, status);
    });
    document.getElementById("bulkBar").addEventListener("click", function (event) {
        const button = event.target.closest("[data-bulk]");
        if (button) bulkAction(button.dataset.bulk, button);
    });
    document.getElementById("reportStatusFilter").addEventListener("change", loadModeration);
    document.getElementById("feedbackFilters").addEventListener("input", debounce(loadModeration, 320));
    document.getElementById("feedbackFilters").addEventListener("change", loadModeration);
    const debouncedAudit = debounce(function () { loadAudit(1); }, 320);
    document.getElementById("auditFilters").addEventListener("input", debouncedAudit);
    document.getElementById("auditFilters").addEventListener("change", function () { loadAudit(1); });
    document.getElementById("aiModelsTable").addEventListener("click", function (event) {
        const test = event.target.closest("[data-model-test]");
        if (test) return runModelTest(test.dataset.modelTest, test);
        const routing = event.target.closest("[data-model-routing]");
        if (routing) return setModelRouting(routing.dataset.modelRouting, routing.dataset.enabled === "true", routing);
    });

    document.getElementById("exportUsersBtn").addEventListener("click", function () {
        triggerDownload(`${API_ROOT}/exports/users?${buildQuery(currentUserQuery(1))}`);
    });
    document.getElementById("exportAiBtn").addEventListener("click", function () { triggerDownload(`${API_ROOT}/exports/ai-usage?period=${encodeURIComponent(state.period)}`); });
    document.getElementById("exportConsentBtn").addEventListener("click", function () { triggerDownload(`${API_ROOT}/exports/consent`); });
    document.getElementById("exportAuditBtn").addEventListener("click", function () { triggerDownload(`${API_ROOT}/exports/audit?${buildQuery(currentAuditQuery(1))}`); });
    document.getElementById("exportFeedbackBtn").addEventListener("click", function () {
        triggerDownload(
            `${API_ROOT}/exports/feedback?${buildQuery(formValues(document.getElementById("feedbackFilters")))}`,
            "veyro-feedback.csv",
        );
    });
    document.getElementById("exportReportsBtn").addEventListener("click", function () { triggerDownload(`${API_ROOT}/exports/reports?status=${encodeURIComponent(document.getElementById("reportStatusFilter").value)}`); });

    adminDialog.addEventListener("keydown", trapDialogFocus);
    adminDialog.addEventListener("close", function () {
        adminDialog.hidden = true;
        adminDialog.setAttribute("aria-hidden", "true");
        if (state.lastFocused && state.lastFocused.isConnected) state.lastFocused.focus();
        state.lastFocused = null;
    });
    window.addEventListener("hashchange", function () { showSection(window.location.hash.slice(1) || "overview", false); });
    document.addEventListener("visibilitychange", scheduleAutoRefresh);
}


function scheduleAutoRefresh() {
    if (state.refreshTimer) window.clearInterval(state.refreshTimer);
    state.refreshTimer = null;
    if (document.hidden) return;
    state.refreshTimer = window.setInterval(function () {
        if (state.activeSection === "overview") loadOverview();
        if (state.activeSection === "health") loadHealth();
    }, 60000);
}


async function initializeAdmin() {
    bindEvents();
    restoreUserFiltersFromUrl();
    try {
        await loadSession();
        const requested = window.location.hash.slice(1) || "overview";
        await showSection(requested, false);
        scheduleAutoRefresh();
    } catch (error) {
        if (error.status === 401) {
            window.location.assign("/login");
            return;
        }
        setStatus(error.message || "Administration could not be initialized.");
        toast(error.message || "Administration could not be initialized.", "error");
    }
}


initializeAdmin();
