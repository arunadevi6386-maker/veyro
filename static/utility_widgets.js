(function () {
    "use strict";

    const root = document.documentElement;
    const storageScope = root.dataset.utilityStorageScope || "anonymous";
    const timerStorageKey = `veyro:timers:${storageScope}`;
    const clockFormatStorageKey = `veyro:clock-format:${storageScope}`;
    const calendarStorageKey = `veyro:calendars:${storageScope}`;
    const renderedTimers = new Map();
    const timerControllers = new Map();
    const renderedReminders = new Map();
    const renderedClocks = new Set();
    const clockControllers = new Map();
    let reminderPollTimer = null;
    let reminderPollInFlight = false;
    let volatileTimers = {};

    function element(tag, className, text) {
        const node = document.createElement(tag);
        if (className) node.className = className;
        if (text !== undefined) node.textContent = text;
        return node;
    }

    function icon(name) {
        const node = element("i", `fa-solid fa-${name}`);
        node.setAttribute("aria-hidden", "true");
        return node;
    }

    function readTimers() {
        try {
            const parsed = JSON.parse(localStorage.getItem(timerStorageKey) || "{}");
            volatileTimers = parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : {};
            return volatileTimers;
        } catch (error) {
            return volatileTimers;
        }
    }

    function writeTimers(timers) {
        volatileTimers = timers;
        try {
            localStorage.setItem(timerStorageKey, JSON.stringify(timers));
        } catch (error) {
            // The visible timer still works for this render if storage is unavailable.
        }
    }

    function readClockHour12() {
        try {
            return localStorage.getItem(clockFormatStorageKey) !== "24";
        } catch (error) {
            return true;
        }
    }

    function writeClockHour12(hour12) {
        try {
            localStorage.setItem(clockFormatStorageKey, hour12 ? "12" : "24");
        } catch (error) {
            // The selected format remains active for the current card.
        }
    }

    function readCalendarViews() {
        try {
            const parsed = JSON.parse(localStorage.getItem(calendarStorageKey) || "{}");
            return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : {};
        } catch (error) {
            return {};
        }
    }

    function writeCalendarView(messageId, year, month) {
        if (!Number.isInteger(messageId)) return;
        const views = readCalendarViews();
        views[String(messageId)] = { year, month };
        try {
            localStorage.setItem(calendarStorageKey, JSON.stringify(views));
        } catch (error) {
            // Month navigation remains available for the mounted card.
        }
    }

    function normalizeEpochMilliseconds(value, fallback = null) {
        const numeric = Number(value);
        if (!Number.isFinite(numeric) || numeric <= 0) return fallback;
        return numeric < 1e12 ? numeric * 1000 : numeric;
    }

    function safeTimerState(value, fallback) {
        const durationMs = Number(value?.duration_ms ?? value?.durationMs ?? fallback.duration_ms);
        const startedAtMs = normalizeEpochMilliseconds(
            value?.started_at_ms ?? value?.startedAtMs ?? value?.startedAt,
            fallback.started_at_ms
        );
        const targetEndAtMs = normalizeEpochMilliseconds(
            value?.target_end_at_ms ?? value?.targetEndAtMs ?? value?.targetEndAt,
            fallback.target_end_at_ms
        );
        const pausedRemainingMs = Number(
            value?.paused_remaining_ms ?? value?.pausedRemainingMs ?? value?.remainingMs ?? fallback.paused_remaining_ms
        );
        const state = ["running", "paused", "ready", "completed", "cancelled"].includes(value?.state)
            ? value.state
            : fallback.state;
        return {
            duration_ms: Number.isFinite(durationMs) && durationMs > 0 ? durationMs : fallback.duration_ms,
            started_at_ms: startedAtMs,
            target_end_at_ms: targetEndAtMs,
            paused_remaining_ms: Number.isFinite(pausedRemainingMs) && pausedRemainingMs >= 0
                ? pausedRemainingMs
                : fallback.duration_ms,
            state,
            label: typeof value?.label === "string" && value.label.trim() ? value.label.slice(0, 80) : fallback.label,
            notified: value?.notified === true,
        };
    }

    function formatDuration(milliseconds) {
        const totalSeconds = Math.max(0, Math.ceil(milliseconds / 1000));
        const hours = Math.floor(totalSeconds / 3600);
        const minutes = Math.floor((totalSeconds % 3600) / 60);
        const seconds = totalSeconds % 60;
        const values = hours > 0 ? [hours, minutes, seconds] : [Math.floor(totalSeconds / 60), seconds];
        return values.map(value => String(value).padStart(2, "0")).join(":");
    }

    function showToast(title, detail) {
        let region = document.getElementById("utilityNotificationRegion");
        if (!region) {
            region = element("div", "utility-notification-region");
            region.id = "utilityNotificationRegion";
            region.setAttribute("aria-live", "assertive");
            document.body.appendChild(region);
        }
        const toast = element("div", "utility-notification");
        const heading = element("strong", "", title);
        const body = element("span", "", detail);
        toast.append(heading, body);
        region.appendChild(toast);
        window.setTimeout(() => toast.remove(), 8000);
    }

    function playCompletionTone() {
        try {
            const AudioContext = window.AudioContext || window.webkitAudioContext;
            if (!AudioContext) return;
            const context = new AudioContext();
            const oscillator = context.createOscillator();
            const gain = context.createGain();
            oscillator.frequency.value = 740;
            gain.gain.setValueAtTime(0.08, context.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.001, context.currentTime + 0.35);
            oscillator.connect(gain).connect(context.destination);
            oscillator.start();
            oscillator.stop(context.currentTime + 0.35);
            oscillator.addEventListener("ended", () => context.close());
        } catch (error) {
            // In-page status remains the reliable completion signal.
        }
    }

    function notifyCompletion(title, detail) {
        showToast(title, detail);
        playCompletionTone();
        if ("Notification" in window && Notification.permission === "granted") {
            try {
                new Notification(title, { body: detail, tag: `veyro-${title}-${detail}` });
            } catch (error) {
                // Notification APIs vary; the in-page alert is always retained.
            }
        }
    }

    function timerSnapshot(timer, now = Date.now()) {
        if (timer.state === "completed") return 0;
        if (timer.state !== "running") return timer.paused_remaining_ms;
        return Math.max(0, timer.target_end_at_ms - now);
    }

    function updateTimer(timerId, allowDetached = false) {
        const timers = readTimers();
        const timer = timers[timerId];
        if (!timer) return;
        const remaining = timerSnapshot(timer);
        if (timer.state === "running" && remaining <= 0) {
            timer.state = "completed";
            timer.paused_remaining_ms = 0;
            timer.target_end_at_ms = null;
            if (!timer.notified) {
                timer.notified = true;
                notifyCompletion("Timer complete", timer.label || "Timer");
            }
            timers[timerId] = timer;
            writeTimers(timers);
        }
        const view = renderedTimers.get(timerId);
        if (!view?.root) return;
        if (!view.root.isConnected && !allowDetached) {
            renderedTimers.delete(timerId);
            return;
        }
        view.time.textContent = formatDuration(remaining);
        view.status.textContent = timer.state === "running"
            ? "Running"
            : timer.state === "completed" ? "Complete" : timer.state === "paused" ? "Paused"
                : timer.state === "cancelled" ? "Cancelled" : "Ready";
        view.root.dataset.state = timer.state;
        view.start.textContent = timer.state === "paused" ? "Resume" : timer.state === "completed" ? "Restart" : "Start";
        view.start.hidden = timer.state === "running" || timer.state === "cancelled";
        view.pause.hidden = timer.state !== "running";
        view.cancel.hidden = timer.state === "cancelled";
        const progress = timer.state === "cancelled" ? 0 : Math.max(0, Math.min(1, remaining / timer.duration_ms));
        view.ring.style.setProperty("--utility-progress", `${progress * 360}deg`);
        view.ring.setAttribute("aria-label", `${Math.ceil(progress * 100)} percent remaining`);
        return timer.state;
    }

    function stopTimerController(timerId) {
        const controller = timerControllers.get(timerId);
        if (!controller) return;
        if (controller.frame !== null) window.cancelAnimationFrame(controller.frame);
        if (controller.deadlineTimer !== null) window.clearTimeout(controller.deadlineTimer);
        timerControllers.delete(timerId);
    }

    function scheduleTimerController(timerId) {
        stopTimerController(timerId);
        const timer = readTimers()[timerId];
        if (!timer || timer.state !== "running") return;
        const remainingMs = timerSnapshot(timer);
        if (remainingMs <= 0) {
            updateTimer(timerId);
            return;
        }
        const controller = { frame: null, deadlineTimer: null, lastPaintAt: 0 };
        timerControllers.set(timerId, controller);
        controller.deadlineTimer = window.setTimeout(function () {
            if (timerControllers.get(timerId) !== controller) return;
            updateTimer(timerId);
            scheduleTimerController(timerId);
        }, Math.min(remainingMs + 20, 2147483647));

        const paint = function (frameTime) {
            if (timerControllers.get(timerId) !== controller) return;
            const view = renderedTimers.get(timerId);
            if (!view?.root?.isConnected || document.visibilityState === "hidden") {
                if (view && !view.root.isConnected) renderedTimers.delete(timerId);
                controller.frame = null;
                return;
            }
            if (frameTime - controller.lastPaintAt >= 80) {
                controller.lastPaintAt = frameTime;
                if (updateTimer(timerId) !== "running") {
                    stopTimerController(timerId);
                    return;
                }
            }
            controller.frame = window.requestAnimationFrame(paint);
        };
        if (document.visibilityState !== "hidden" && renderedTimers.get(timerId)?.root?.isConnected) {
            controller.frame = window.requestAnimationFrame(paint);
        }
    }

    function changeTimer(timerId, action) {
        const timers = readTimers();
        const timer = timers[timerId];
        if (!timer) return;
        const now = Date.now();
        if (action === "pause" && timer.state === "running") {
            timer.paused_remaining_ms = timerSnapshot(timer, now);
            timer.target_end_at_ms = null;
            timer.state = "paused";
        } else if (action === "start" && timer.state !== "running") {
            const remainingMs = timer.state === "paused" && timer.paused_remaining_ms > 0
                ? timer.paused_remaining_ms
                : timer.duration_ms;
            timer.started_at_ms = now;
            timer.target_end_at_ms = now + remainingMs;
            timer.paused_remaining_ms = remainingMs;
            timer.state = "running";
            timer.notified = false;
        } else if (action === "reset") {
            timer.started_at_ms = null;
            timer.target_end_at_ms = null;
            timer.paused_remaining_ms = timer.duration_ms;
            timer.state = "ready";
            timer.notified = false;
        } else if (action === "cancel") {
            timer.paused_remaining_ms = timerSnapshot(timer, now);
            timer.target_end_at_ms = null;
            timer.state = "cancelled";
            timer.notified = true;
        }
        timers[timerId] = timer;
        writeTimers(timers);
        updateTimer(timerId);
        scheduleTimerController(timerId);
    }

    function renderTimer(data, context) {
        const durationMs = Number(data.duration_ms);
        const messageId = Number(context.messageId);
        if (!Number.isFinite(durationMs) || durationMs <= 0 || !Number.isInteger(messageId)) return null;
        const timerId = String(messageId);
        const now = Date.now();
        const payloadStartedAtMs = normalizeEpochMilliseconds(data.started_at_ms ?? data.started_at);
        const payloadTargetEndAtMs = normalizeEpochMilliseconds(data.target_end_at_ms ?? data.target_end_at);
        const autoStart = data.auto_start === true || data.state === "running";
        const startedAtMs = autoStart ? (payloadStartedAtMs || now) : payloadStartedAtMs;
        const targetEndAtMs = autoStart ? (payloadTargetEndAtMs || startedAtMs + durationMs) : null;
        const fallback = {
            duration_ms: durationMs,
            started_at_ms: startedAtMs,
            target_end_at_ms: targetEndAtMs,
            paused_remaining_ms: autoStart ? Math.max(0, targetEndAtMs - now) : durationMs,
            state: autoStart ? "running" : "ready",
            label: String(data.label || "Timer").slice(0, 80),
            notified: false,
        };
        const timers = readTimers();
        timers[timerId] = safeTimerState(timers[timerId], fallback);
        writeTimers(timers);

        const card = element("section", "utility-widget utility-timer-widget");
        card.dataset.timerId = timerId;
        card.setAttribute("aria-label", "Timer");
        const header = element("div", "utility-widget-header");
        const label = element("input", "utility-timer-label");
        label.type = "text";
        label.maxLength = 80;
        label.value = timers[timerId].label;
        label.setAttribute("aria-label", "Timer label");
        label.addEventListener("change", function () {
            const latest = readTimers();
            if (!latest[timerId]) return;
            latest[timerId].label = label.value.trim().slice(0, 80) || "Timer";
            label.value = latest[timerId].label;
            writeTimers(latest);
        });
        header.appendChild(label);
        const ring = element("div", "utility-progress-ring");
        ring.setAttribute("role", "img");
        const ringCenter = element("div", "utility-progress-ring-center");
        const time = element("time", "utility-timer-time", formatDuration(durationMs));
        ringCenter.appendChild(time);
        ring.appendChild(ringCenter);
        const status = element("div", "utility-widget-status");
        status.setAttribute("aria-live", "polite");
        const controls = element("div", "utility-widget-actions");
        const start = element("button", "utility-action", "Start");
        const pause = element("button", "utility-action", "Pause");
        const reset = element("button", "utility-action utility-action-secondary", "Reset");
        const cancel = element("button", "utility-action utility-action-danger", "Cancel");
        [start, pause, reset, cancel].forEach(button => { button.type = "button"; });
        start.addEventListener("click", () => changeTimer(timerId, "start"));
        pause.addEventListener("click", () => changeTimer(timerId, "pause"));
        reset.addEventListener("click", () => changeTimer(timerId, "reset"));
        cancel.addEventListener("click", () => changeTimer(timerId, "cancel"));
        controls.append(start, pause, reset, cancel);
        card.append(header, ring, status, controls);
        renderedTimers.set(timerId, { root: card, time, status, start, pause, cancel, ring });
        updateTimer(timerId, true);
        window.setTimeout(function () {
            updateTimer(timerId);
            scheduleTimerController(timerId);
        }, 0);
        return card;
    }

    function clockFormat(instant, timezone, hour12, includeDate) {
        const options = includeDate
            ? { year: "numeric", month: "long", day: "numeric", timeZone: timezone || undefined }
            : { hour: "2-digit", minute: "2-digit", hour12, timeZone: timezone || undefined };
        return new Intl.DateTimeFormat(includeDate ? "en-GB" : undefined, options).format(instant);
    }

    function clockParts(instant, timezone) {
        const parts = new Intl.DateTimeFormat("en-US", {
            hour: "2-digit", minute: "2-digit", second: "2-digit",
            hourCycle: "h23", timeZone: timezone || undefined,
        }).formatToParts(instant);
        const values = Object.fromEntries(parts.map(part => [part.type, part.value]));
        return {
            hour: Number(values.hour) % 24,
            minute: Number(values.minute),
            second: Number(values.second) + instant.getMilliseconds() / 1000,
        };
    }

    function updateClock(view, allowDetached = false) {
        if (!view.card.isConnected && !allowDetached) {
            renderedClocks.delete(view);
            return;
        }
        const instant = new Date();
        try {
            const parts = clockParts(instant, view.timezone);
            const secondDegrees = parts.second * 6;
            const minuteDegrees = (parts.minute + parts.second / 60) * 6;
            const hourDegrees = ((parts.hour % 12) + parts.minute / 60 + parts.second / 3600) * 30;
            view.secondHand.style.transform = `translateX(-50%) rotate(${secondDegrees}deg)`;
            view.minuteHand.style.transform = `translateX(-50%) rotate(${minuteDegrees}deg)`;
            view.hourHand.style.transform = `translateX(-50%) rotate(${hourDegrees}deg)`;
            view.time.textContent = clockFormat(instant, view.timezone, view.hour12(), false);
            view.day.textContent = new Intl.DateTimeFormat(undefined, {
                weekday: "long", timeZone: view.timezone || undefined,
            }).format(instant);
            view.date.textContent = clockFormat(instant, view.timezone, view.hour12(), true);
        } catch (error) {
            view.time.textContent = "Time unavailable";
            view.day.textContent = "Check the requested timezone.";
            view.date.textContent = "";
        }
    }

    function stopClockController(view) {
        const controller = clockControllers.get(view);
        if (!controller) return;
        if (controller.frame !== null) window.cancelAnimationFrame(controller.frame);
        clockControllers.delete(view);
    }

    function startClockController(view) {
        stopClockController(view);
        const controller = { frame: null, lastPaintAt: 0 };
        clockControllers.set(view, controller);
        const paint = function (frameTime) {
            if (clockControllers.get(view) !== controller) return;
            if (!view.card.isConnected) {
                renderedClocks.delete(view);
                stopClockController(view);
                return;
            }
            if (document.visibilityState === "hidden") {
                controller.frame = null;
                return;
            }
            if (frameTime - controller.lastPaintAt >= 80) {
                controller.lastPaintAt = frameTime;
                updateClock(view);
            }
            controller.frame = window.requestAnimationFrame(paint);
        };
        if (document.visibilityState !== "hidden") {
            controller.frame = window.requestAnimationFrame(paint);
        }
    }

    function renderClock(data) {
        const card = element("section", "utility-widget utility-clock-widget");
        card.setAttribute("aria-label", "Live clock");
        const face = element("div", "utility-clock-face");
        face.setAttribute("aria-hidden", "true");
        const hourHand = element("span", "utility-clock-hand utility-clock-hour");
        const minuteHand = element("span", "utility-clock-hand utility-clock-minute");
        const secondHand = element("span", "utility-clock-hand utility-clock-second");
        const pin = element("span", "utility-clock-pin");
        face.append(hourHand, minuteHand, secondHand, pin);
        const time = element("time", "utility-clock-time");
        const meta = element("div", "utility-clock-meta");
        const day = element("div", "utility-clock-day");
        const date = element("div", "utility-clock-date");
        meta.append(day, date);
        if (data.timezone) meta.appendChild(element("div", "utility-clock-zone", String(data.label || data.timezone)));
        const toggle = element("button", "utility-action utility-clock-toggle", "24-hour");
        toggle.type = "button";
        let hour12 = readClockHour12();
        toggle.textContent = hour12 ? "24-hour" : "12-hour";
        const view = {
            card, time, day, date, hourHand, minuteHand, secondHand,
            timezone: data.timezone || null,
            hour12: () => hour12,
        };
        toggle.addEventListener("click", function () {
            hour12 = !hour12;
            writeClockHour12(hour12);
            toggle.textContent = hour12 ? "24-hour" : "12-hour";
            updateClock(view);
        });
        card.append(face, time, meta, toggle);
        renderedClocks.add(view);
        updateClock(view, true);
        window.setTimeout(function () {
            updateClock(view);
            startClockController(view);
        }, 0);
        return card;
    }

    function reminderState(reminder) {
        if (reminder.status === "cancelled") return "Cancelled";
        if (reminder.triggered_at) return "Triggered";
        return reminder.enabled === false ? "Disabled" : "Scheduled";
    }

    function formatReminderDate(reminder) {
        try {
            return new Intl.DateTimeFormat(undefined, {
                dateStyle: "medium", timeStyle: "short", timeZone: reminder.timezone,
            }).format(new Date(reminder.scheduled_for));
        } catch (error) {
            return reminder.scheduled_for;
        }
    }

    function reminderLocalInput(reminder) {
        try {
            const parts = new Intl.DateTimeFormat("en-CA", {
                year: "numeric", month: "2-digit", day: "2-digit",
                hour: "2-digit", minute: "2-digit", hourCycle: "h23",
                timeZone: reminder.timezone,
            }).formatToParts(new Date(reminder.scheduled_for));
            const values = Object.fromEntries(parts.map(part => [part.type, part.value]));
            return `${values.year}-${values.month}-${values.day}T${values.hour}:${values.minute}`;
        } catch (error) {
            return "";
        }
    }

    function reminderTimestamp(value) {
        if (typeof value === "number") return normalizeEpochMilliseconds(value);
        const text = String(value || "").trim();
        if (!text) return null;
        const normalized = /(?:Z|[+-]\d{2}:?\d{2})$/i.test(text)
            ? text
            : `${text.replace(" ", "T")}Z`;
        const timestamp = Date.parse(normalized);
        return Number.isFinite(timestamp) ? timestamp : null;
    }

    function formatReminderClock(reminder) {
        try {
            return new Intl.DateTimeFormat(undefined, {
                hour: "2-digit", minute: "2-digit",
                timeZone: reminder.timezone,
            }).format(new Date(reminder.scheduled_for));
        } catch (error) {
            return "--:--";
        }
    }

    function updateReminderCountdown(view, now = Date.now(), allowDetached = false) {
        if (!view.root.isConnected && !allowDetached) {
            renderedReminders.delete(String(view.reminder.id));
            return;
        }
        const reminder = view.reminder;
        const dueAtMs = reminderTimestamp(reminder.scheduled_for);
        const createdAtMs = reminderTimestamp(reminder.created_at);
        view.dueTime.textContent = formatReminderClock(reminder);
        if (reminder.status === "cancelled") {
            view.countdown.textContent = "Cancelled";
            view.dial.style.setProperty("--utility-progress", "0deg");
            return;
        }
        if (reminder.triggered_at) {
            view.countdown.textContent = "Triggered";
            view.dial.style.setProperty("--utility-progress", "0deg");
            return;
        }
        if (reminder.enabled === false) {
            view.countdown.textContent = "Paused";
            return;
        }
        if (!Number.isFinite(dueAtMs)) {
            view.countdown.textContent = "Schedule unavailable";
            return;
        }
        const remainingMs = Math.max(0, dueAtMs - now);
        const totalMs = Number.isFinite(createdAtMs) && dueAtMs > createdAtMs
            ? dueAtMs - createdAtMs
            : Math.max(remainingMs, 1000);
        const progress = Math.max(0, Math.min(1, remainingMs / totalMs));
        view.dial.style.setProperty("--utility-progress", `${progress * 360}deg`);
        view.dial.setAttribute("aria-label", `${formatDuration(remainingMs)} until reminder`);
        view.countdown.textContent = remainingMs > 0 ? `Due in ${formatDuration(remainingMs)}` : "Due now";
    }

    async function requestJson(url, options = {}) {
        const response = await fetch(url, {
            ...options,
            headers: { "Content-Type": "application/json", ...(options.headers || {}) },
        });
        if (response.status === 401) {
            window.location.href = "/login";
            throw new Error("Sign in again to manage this reminder.");
        }
        const payload = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(payload.error || "Reminder could not be updated.");
        return payload;
    }

    function updateReminderView(view, reminder, allowDetached = false) {
        view.reminder = reminder;
        view.title.textContent = reminder.title;
        view.schedule.textContent = `${formatReminderDate(reminder)} · ${reminder.timezone}`;
        view.status.textContent = reminderState(reminder);
        view.status.dataset.status = view.status.textContent.toLowerCase();
        const closed = reminder.status === "cancelled";
        view.toggle.disabled = closed;
        view.edit.disabled = closed;
        view.toggle.textContent = reminder.enabled === false ? "Enable" : "Disable";
        updateReminderCountdown(view, Date.now(), allowDetached);
    }

    function scheduleReminderPoll() {
        if (reminderPollTimer !== null) window.clearTimeout(reminderPollTimer);
        reminderPollTimer = null;
        if (document.visibilityState === "hidden") return;
        let hasVisibleReminder = false;
        renderedReminders.forEach(function (view, id) {
            if (!view.root.isConnected) renderedReminders.delete(id);
            else hasVisibleReminder = true;
        });
        reminderPollTimer = window.setTimeout(pollDueReminders, hasVisibleReminder ? 1000 : 15000);
    }

    function showReminderEditor(view) {
        const reminder = view.reminder;
        const form = element("form", "utility-reminder-editor");
        const title = element("input", "utility-field");
        title.type = "text";
        title.maxLength = 160;
        title.required = true;
        title.value = reminder.title;
        title.setAttribute("aria-label", "Reminder title");
        const when = element("input", "utility-field");
        when.type = "datetime-local";
        when.required = true;
        when.value = reminderLocalInput(reminder);
        when.setAttribute("aria-label", "Reminder date and time");
        const timezone = element("input", "utility-field");
        timezone.type = "text";
        timezone.required = true;
        timezone.value = reminder.timezone;
        timezone.setAttribute("aria-label", "IANA timezone");
        const error = element("div", "utility-widget-error");
        error.setAttribute("role", "alert");
        const actions = element("div", "utility-widget-actions");
        const save = element("button", "utility-action", "Save");
        save.type = "submit";
        const cancel = element("button", "utility-action utility-action-secondary", "Cancel");
        cancel.type = "button";
        cancel.addEventListener("click", () => form.remove());
        actions.append(save, cancel);
        form.append(title, when, timezone, error, actions);
        form.addEventListener("submit", async function (event) {
            event.preventDefault();
            save.disabled = true;
            error.textContent = "";
            try {
                const payload = await requestJson(`/api/reminders/${reminder.id}`, {
                    method: "PATCH",
                    body: JSON.stringify({
                        title: title.value,
                        scheduled_for: when.value.replace("T", " "),
                        timezone: timezone.value,
                    }),
                });
                updateReminderView(view, payload.reminder);
                form.remove();
            } catch (requestError) {
                error.textContent = requestError.message;
            } finally {
                save.disabled = false;
            }
        });
        view.root.appendChild(form);
        title.focus();
    }

    function renderReminder(data) {
        if (!data.reminder || !Number.isInteger(Number(data.reminder.id))) return null;
        const reminder = { ...data.reminder };
        const id = String(reminder.id);
        const card = element("section", "utility-widget utility-reminder-widget");
        card.dataset.reminderId = id;
        card.setAttribute("aria-label", "Reminder");
        const status = element("span", "utility-reminder-status");
        const dial = element("div", "utility-reminder-dial");
        dial.setAttribute("role", "img");
        const dialCenter = element("div", "utility-reminder-dial-center");
        const dueTime = element("time", "utility-reminder-time", "--:--");
        const dueLabel = element("span", "utility-reminder-due-label", "Due time");
        dialCenter.append(dueTime, dueLabel);
        dial.appendChild(dialCenter);
        const title = element("strong", "utility-reminder-title");
        const countdown = element("div", "utility-reminder-countdown");
        countdown.setAttribute("aria-live", "polite");
        const schedule = element("div", "utility-reminder-schedule");
        const actions = element("div", "utility-widget-actions");
        const edit = element("button", "utility-action", "Edit");
        const toggle = element("button", "utility-action utility-action-secondary", "Disable");
        const remove = element("button", "utility-action utility-action-danger", "Delete");
        [edit, toggle, remove].forEach(button => { button.type = "button"; });
        actions.append(edit, toggle, remove);
        card.append(dial, title, countdown, schedule, status, actions);
        const view = {
            root: card, reminder, title, status, schedule, edit, toggle, remove,
            dial, dueTime, countdown,
        };
        renderedReminders.set(id, view);
        edit.addEventListener("click", () => showReminderEditor(view));
        toggle.addEventListener("click", async function () {
            toggle.disabled = true;
            try {
                const payload = await requestJson(`/api/reminders/${id}`, {
                    method: "PATCH",
                    body: JSON.stringify({ enabled: view.reminder.enabled === false }),
                });
                updateReminderView(view, payload.reminder);
            } catch (error) {
                showToast("Reminder", error.message);
            } finally {
                if (view.reminder.status !== "cancelled") toggle.disabled = false;
            }
        });
        remove.addEventListener("click", async function () {
            remove.disabled = true;
            try {
                const payload = await requestJson(`/api/reminders/${id}`, { method: "DELETE" });
                updateReminderView(view, payload.reminder);
            } catch (error) {
                remove.disabled = false;
                showToast("Reminder", error.message);
            }
        });
        updateReminderView(view, reminder, true);
        window.setTimeout(function () {
            updateReminderCountdown(view);
            scheduleReminderPoll();
        }, 0);
        requestJson(`/api/reminders/${id}`)
            .then(payload => updateReminderView(view, payload.reminder))
            .catch(error => {
                if (error.message !== "Reminder not found.") return;
                status.textContent = "Unavailable";
            });
        return card;
    }

    function utcCalendarDate(year, monthIndex, day) {
        const value = new Date(0);
        value.setUTCHours(0, 0, 0, 0);
        value.setUTCFullYear(year, monthIndex, day);
        return value;
    }

    function currentDateInTimezone(timezone) {
        try {
            const parts = new Intl.DateTimeFormat("en-CA", {
                year: "numeric", month: "2-digit", day: "2-digit", timeZone: timezone || undefined,
            }).formatToParts(new Date());
            const values = Object.fromEntries(parts.map(part => [part.type, part.value]));
            return `${values.year}-${values.month}-${values.day}`;
        } catch (error) {
            const local = new Date();
            return `${String(local.getFullYear()).padStart(4, "0")}-${String(local.getMonth() + 1).padStart(2, "0")}-${String(local.getDate()).padStart(2, "0")}`;
        }
    }

    function renderCalendar(data, context) {
        const selectedMatch = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(data.selected_date || ""));
        const initialYear = Number(data.year);
        const initialMonth = Number(data.month);
        if (!selectedMatch || !Number.isInteger(initialYear) || initialYear < 1 || initialYear > 9999 ||
            !Number.isInteger(initialMonth) || initialMonth < 1 || initialMonth > 12) return null;
        const selectedDate = String(data.selected_date);
        const todayDate = currentDateInTimezone(data.timezone);
        const messageId = Number(context.messageId);
        const saved = Number.isInteger(messageId) ? readCalendarViews()[String(messageId)] : null;
        let shownYear = Number.isInteger(saved?.year) && saved.year >= 1 && saved.year <= 9999 ? saved.year : initialYear;
        let shownMonth = Number.isInteger(saved?.month) && saved.month >= 1 && saved.month <= 12 ? saved.month : initialMonth;

        const card = element("section", "utility-widget veyro-calendar-widget");
        card.setAttribute("aria-label", "Calendar");
        const header = element("div", "calendar-header");
        const previous = element("button", "calendar-nav calendar-prev", "‹");
        const heading = element("div", "calendar-month-year");
        const next = element("button", "calendar-nav calendar-next", "›");
        previous.type = next.type = "button";
        previous.setAttribute("aria-label", "Previous month");
        next.setAttribute("aria-label", "Next month");
        header.append(previous, heading, next);
        const weekdays = element("div", "calendar-weekdays");
        ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].forEach(label => {
            weekdays.appendChild(element("span", "", label));
        });
        const grid = element("div", "calendar-grid");
        const result = element("div", "calendar-result");
        const selectedInstant = utcCalendarDate(Number(selectedMatch[1]), Number(selectedMatch[2]) - 1, Number(selectedMatch[3]));
        result.append(
            element("strong", "", new Intl.DateTimeFormat(undefined, { weekday: "long", timeZone: "UTC" }).format(selectedInstant)),
            element("small", "", new Intl.DateTimeFormat("en-GB", {
                day: "numeric", month: "long", year: "numeric", timeZone: "UTC",
            }).format(selectedInstant))
        );

        function paintMonth() {
            const first = utcCalendarDate(shownYear, shownMonth - 1, 1);
            const daysInMonth = utcCalendarDate(shownYear, shownMonth, 0).getUTCDate();
            heading.textContent = new Intl.DateTimeFormat(undefined, {
                month: "long", year: "numeric", timeZone: "UTC",
            }).format(first);
            grid.replaceChildren();
            for (let empty = 0; empty < first.getUTCDay(); empty += 1) {
                const spacer = element("span", "calendar-day calendar-day-empty");
                spacer.setAttribute("aria-hidden", "true");
                grid.appendChild(spacer);
            }
            for (let day = 1; day <= daysInMonth; day += 1) {
                const iso = `${String(shownYear).padStart(4, "0")}-${String(shownMonth).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
                const cell = element("span", "calendar-day", String(day));
                if (iso === todayDate) cell.classList.add("calendar-day-today");
                if (iso === selectedDate) {
                    cell.classList.add("calendar-day-selected");
                    cell.setAttribute("aria-current", "date");
                }
                grid.appendChild(cell);
            }
            writeCalendarView(messageId, shownYear, shownMonth);
        }

        function moveMonth(offset) {
            const moved = utcCalendarDate(shownYear, shownMonth - 1 + offset, 1);
            shownYear = moved.getUTCFullYear();
            shownMonth = moved.getUTCMonth() + 1;
            paintMonth();
        }
        previous.addEventListener("click", () => moveMonth(-1));
        next.addEventListener("click", () => moveMonth(1));
        card.append(header, weekdays, grid, result);
        paintMonth();
        return card;
    }

    function render(widget, context = {}) {
        if (!widget || typeof widget !== "object" || !widget.data || typeof widget.data !== "object") return null;
        if (widget.type === "clock") return renderClock(widget.data);
        if (widget.type === "timer") return renderTimer(widget.data, context);
        if (widget.type === "reminder") return renderReminder(widget.data);
        if (widget.type === "calendar") return renderCalendar(widget.data, context);
        return null;
    }

    async function pollDueReminders() {
        if (document.visibilityState === "hidden" || reminderPollInFlight) {
            scheduleReminderPoll();
            return;
        }
        reminderPollInFlight = true;
        try {
            const payload = await requestJson("/api/reminders/due", { method: "GET", headers: {} });
            (payload.reminders || []).forEach(function (reminder) {
                const view = renderedReminders.get(String(reminder.id));
                if (view) updateReminderView(view, reminder);
                notifyCompletion("Reminder", reminder.title);
            });
        } catch (error) {
            // Polling is best-effort; normal chat remains unaffected.
        } finally {
            reminderPollInFlight = false;
            scheduleReminderPoll();
        }
    }

    function resyncLiveWidgets() {
        Object.keys(readTimers()).forEach(function (timerId) {
            updateTimer(timerId);
            scheduleTimerController(timerId);
        });
        renderedClocks.forEach(function (view) {
            updateClock(view);
            startClockController(view);
        });
        renderedReminders.forEach(view => updateReminderCountdown(view));
    }

    window.setInterval(function () {
        renderedReminders.forEach(view => updateReminderCountdown(view));
    }, 250);
    document.addEventListener("visibilitychange", function () {
        if (document.visibilityState === "visible") {
            resyncLiveWidgets();
            pollDueReminders();
        }
        else scheduleReminderPoll();
    });
    window.addEventListener("pageshow", resyncLiveWidgets);
    window.addEventListener("focus", resyncLiveWidgets);
    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", function () {
            resyncLiveWidgets();
            pollDueReminders();
        }, { once: true });
    } else {
        resyncLiveWidgets();
        pollDueReminders();
    }

    window.VeyroUtilityWidgets = Object.freeze({ render, pollDueReminders });
}());
