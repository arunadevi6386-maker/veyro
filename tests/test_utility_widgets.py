import pathlib
import time
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from tests._database_isolation import activate_test_database

activate_test_database()

from app import app
from database import (
    create_conversation,
    create_reminder,
    create_user,
    delete_user,
    get_due_owned_reminders,
    get_user_by_email,
    list_owned_reminders,
    load_message_records,
)
from services.utilities import (
    CURRENT_DATE,
    CURRENT_TIME,
    REMINDER_CREATE,
    TIMER_CREATE,
    execute_chat_utility,
    parse_chat_utility_intent,
    rebase_running_timer_widget,
)


ROOT = pathlib.Path(__file__).resolve().parents[1]


class NaturalUtilityIntentTests(unittest.TestCase):
    def test_calendar_date_and_day_phrasings_resolve_against_user_timezone(self):
        now = datetime(2026, 9, 12, 10, tzinfo=timezone.utc)
        cases = {
            "date batao": ("2026-09-12", "Saturday"),
            "aaj date kya hai": ("2026-09-12", "Saturday"),
            "aaj ki date kya hai": ("2026-09-12", "Saturday"),
            "today date": ("2026-09-12", "Saturday"),
            "today's date": ("2026-09-12", "Saturday"),
            "what is today's date": ("2026-09-12", "Saturday"),
            "aaj kaun sa din hai": ("2026-09-12", "Saturday"),
            "aaj kon sa din h": ("2026-09-12", "Saturday"),
            "today kaun sa day hai": ("2026-09-12", "Saturday"),
            "what day is today": ("2026-09-12", "Saturday"),
            "kal kaun sa din hai": ("2026-09-13", "Sunday"),
            "parso kaun sa din hai": ("2026-09-14", "Monday"),
        }
        for phrase, (selected_date, weekday) in cases.items():
            with self.subTest(phrase=phrase):
                result = execute_chat_utility(1, phrase, browser_timezone="Asia/Kolkata", now=now)
                self.assertEqual(result.capability, CURRENT_DATE)
                self.assertEqual(result.data["widget"]["type"], "calendar")
                self.assertEqual(result.data["selected_date"], selected_date)
                self.assertEqual(result.data["weekday"], weekday)
                self.assertEqual(result.data["widget"]["data"]["selected_date"], selected_date)
                self.assertEqual(result.reply, f"{weekday}, {result.data['display_date']}")

    def test_calendar_uses_one_instant_across_timezone_midnight_boundaries(self):
        instant = datetime(2026, 9, 11, 23, 30, tzinfo=timezone.utc)
        los_angeles = execute_chat_utility(1, "today date", browser_timezone="America/Los_Angeles", now=instant)
        tokyo = execute_chat_utility(1, "today date", browser_timezone="Asia/Tokyo", now=instant)
        self.assertEqual((los_angeles.data["selected_date"], los_angeles.data["weekday"]), ("2026-09-11", "Friday"))
        self.assertEqual((tokyo.data["selected_date"], tokyo.data["weekday"]), ("2026-09-12", "Saturday"))
        for result in (los_angeles, tokyo):
            selected = result.data["selected_date"]
            self.assertEqual(result.data["widget"]["data"]["selected_date"], selected)
            self.assertEqual(datetime.fromisoformat(selected).strftime("%A"), result.data["weekday"])
            self.assertIn(result.data["weekday"], result.reply)
            self.assertIn(result.data["display_date"], result.reply)

    def test_calendar_specific_relative_and_leap_dates_are_exact(self):
        now = datetime(2026, 9, 12, 10, tzinfo=timezone.utc)
        cases = {
            "15 September ko kaun sa din hai?": ("2026-09-15", "Tuesday"),
            "1 January 2027 kaun sa din hai?": ("2027-01-01", "Friday"),
            "What day is 20 October 2026?": ("2026-10-20", "Tuesday"),
            "next Monday kab hai?": ("2026-09-14", "Monday"),
            "agli Friday kab hai?": ("2026-09-18", "Friday"),
            "is Sunday ko kaunsi date hai?": ("2026-09-13", "Sunday"),
            "29 February 2028 kaun sa din hai?": ("2028-02-29", "Tuesday"),
        }
        for phrase, expected in cases.items():
            with self.subTest(phrase=phrase):
                result = execute_chat_utility(1, phrase, browser_timezone="Asia/Kolkata", now=now)
                self.assertEqual((result.data["selected_date"], result.data["weekday"]), expected)

    def test_calendar_detection_does_not_hijack_informational_questions(self):
        for phrase in (
            "JavaScript Date object kaise kaam karta hai?",
            "calendar app kaise banaye?",
            "time complexity me date parsing kya hai?",
            "history me Monday ka importance kya hai?",
        ):
            with self.subTest(phrase=phrase):
                self.assertIsNone(parse_chat_utility_intent(phrase))

    def test_clock_phrasings_and_known_city_mapping(self):
        local = parse_chat_utility_intent("What time is it?")
        hinglish_local = parse_chat_utility_intent("Abhi kitne baje hain?")
        london = parse_chat_utility_intent("London me time kya hai")
        tokyo = parse_chat_utility_intent("Tokyo ka current time batao")
        self.assertEqual(local.capability, CURRENT_TIME)
        self.assertEqual(hinglish_local.capability, CURRENT_TIME)
        self.assertIsNone(local.timezone_name)
        self.assertEqual(london.timezone_name, "Europe/London")
        self.assertEqual(tokyo.timezone_name, "Asia/Tokyo")

    def test_unknown_clock_location_requests_clarity(self):
        result = execute_chat_utility(1, "Springfield me time kya hai", browser_timezone="Asia/Kolkata")
        self.assertEqual(result.capability, CURRENT_TIME)
        self.assertEqual(result.data["error_code"], "timezone_required")
        self.assertNotIn("widget", result.data)

    def test_local_clock_rebinds_to_device_timezone_but_city_clock_is_retained(self):
        now = datetime(2026, 9, 11, 10, tzinfo=timezone.utc)
        local = execute_chat_utility(1, "What time is it?", browser_timezone="Asia/Kolkata", now=now)
        city = execute_chat_utility(1, "London me time kya hai", browser_timezone="Asia/Kolkata", now=now)
        self.assertIsNone(local.data["widget"]["data"]["timezone"])
        self.assertTrue(local.data["widget"]["data"]["use_device_timezone"])
        self.assertEqual(city.data["widget"]["data"]["timezone"], "Europe/London")
        self.assertFalse(city.data["widget"]["data"]["use_device_timezone"])

    def test_timer_phrasings_have_exact_durations(self):
        cases = {
            "Set a timer for 1 hour": 3600000,
            "10 minute ka timer lagao": 600000,
            "2 minute 30 second timer": 150000,
            "timer lagao 3sec ka": 3000,
            "timer lagao 3 sec ka": 3000,
            "timer lagao 3 seconds ka": 3000,
            "timer lagao 5 sec ka": 5000,
            "timer lagao 2 minute 30 second ka": 150000,
        }
        for phrase, expected in cases.items():
            with self.subTest(phrase=phrase):
                intent = parse_chat_utility_intent(phrase)
                self.assertEqual(intent.capability, TIMER_CREATE)
                self.assertEqual(intent.duration_ms, expected)

    def test_unrelated_timer_and_time_questions_are_not_hijacked(self):
        for phrase in (
            "How does a timer work?",
            "Can you explain how time zones work?",
            "Write a story about a clockmaker.",
            "What is a reminder app?",
            "timer kaise kaam karta hai?",
        ):
            self.assertIsNone(parse_chat_utility_intent(phrase))

    def test_timer_runtime_rebase_preserves_explicit_millisecond_units(self):
        seed = execute_chat_utility(
            1,
            "timer lagao 3sec ka",
            now=datetime(2026, 9, 11, 10, tzinfo=timezone.utc),
        ).data["widget"]
        visible_at = datetime(2026, 9, 11, 10, 0, 2, tzinfo=timezone.utc)
        rebased = rebase_running_timer_widget(seed, now=visible_at)
        expected_start = int(visible_at.timestamp() * 1000)
        self.assertEqual(rebased["data"]["duration_ms"], 3000)
        self.assertEqual(rebased["data"]["started_at_ms"], expected_start)
        self.assertEqual(rebased["data"]["target_end_at_ms"], expected_start + 3000)

    def test_hinglish_reminders_are_conservative_about_ampm(self):
        medicine = parse_chat_utility_intent("6:30 PM par medicine yaad dilana")
        ambiguous = parse_chat_utility_intent("Kal 8 baje papa ko call karne ka reminder laga do")
        meeting = parse_chat_utility_intent("Monday 10 AM meeting yaad dilana")
        self.assertEqual(medicine.capability, REMINDER_CREATE)
        self.assertEqual(medicine.relative_day, "today")
        self.assertEqual(meeting.weekday, 0)
        result = execute_chat_utility(
            1,
            "Kal 8 baje papa ko call karne ka reminder laga do",
            browser_timezone="Asia/Kolkata",
            now=datetime(2026, 9, 11, 10, tzinfo=timezone.utc),
        )
        self.assertEqual(result.data["error_code"], "ambiguous_reminder_time")
        self.assertNotIn("widget", result.data)


class UtilityWidgetIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:12]
        email = f"widget-{suffix}@example.com"
        create_user(email.split("@", 1)[0], email, "test-pass-123")
        self.user_id = get_user_by_email(email)["id"]
        self.conversation_id = create_conversation(self.user_id, "Widgets")
        with self.client.session_transaction() as session_data:
            session_data["user_id"] = self.user_id
            session_data["role"] = "user"
            session_data["conversation_id"] = self.conversation_id

    def tearDown(self):
        try:
            delete_user(self.user_id)
        except Exception:
            pass

    @patch("app.complete_text", side_effect=AssertionError("provider must not be called"))
    def test_owner_today_phrases_route_to_persisted_calendar_widgets(self, provider):
        for phrase in ("today date", "aaj kon sa din h"):
            with self.subTest(phrase=phrase):
                response = self.client.post("/ask", data={"message": phrase, "timezone": "UTC"})
                self.assertEqual(response.status_code, 200)
                payload = response.get_json()
                widget = payload["widget"]
                self.assertEqual(widget["type"], "calendar")
                self.assertEqual(widget["data"]["selected_date"], payload["utility"]["selected_date"])
                selected = datetime.fromisoformat(widget["data"]["selected_date"])
                self.assertEqual(selected.strftime("%A"), payload["utility"]["weekday"])
                self.assertEqual(payload["reply"], f"{payload['utility']['weekday']}, {payload['utility']['display_date']}")
        records = load_message_records(self.conversation_id, self.user_id)
        self.assertEqual([record["role"] for record in records], ["user", "assistant", "user", "assistant"])
        self.assertTrue(all(record.get("widget", {}).get("type") == "calendar" for record in records if record["role"] == "assistant"))
        history = self.client.get(f"/conversation/{self.conversation_id}").get_json()
        self.assertEqual([item.get("widget") for item in history if item["role"] == "assistant"], [
            record["widget"] for record in records if record["role"] == "assistant"
        ])
        provider.assert_not_called()

    @patch("app.complete_text", side_effect=AssertionError("provider must not be called"))
    def test_short_reminder_spellings_create_one_renderable_serialized_widget_each(self, provider):
        for expected_count, phrase in enumerate(("reminder lagao 3 sec ka", "remainder lagao 3 sec ka"), start=1):
            with self.subTest(phrase=phrase):
                response = self.client.post("/ask", data={"message": phrase, "timezone": "UTC"})
                self.assertEqual(response.status_code, 200)
                payload = response.get_json()
                self.assertNotIn("Something went wrong", response.get_data(as_text=True))
                self.assertEqual(payload["widget"]["type"], "reminder")
                self.assertEqual(payload["utility"]["widget"], payload["widget"])
                reminders = list_owned_reminders(self.user_id)
                self.assertEqual(len(reminders), expected_count)
                self.assertEqual(len({reminder["id"] for reminder in reminders}), expected_count)
                due_at = datetime.fromisoformat(payload["widget"]["data"]["reminder"]["scheduled_for"].replace("Z", "+00:00"))
                self.assertGreater((due_at - datetime.now(timezone.utc)).total_seconds(), 2)
        records = load_message_records(self.conversation_id, self.user_id)
        self.assertEqual(len(records), 4)
        self.assertEqual([record.get("widget", {}).get("type") for record in records if record["role"] == "assistant"], [
            "reminder", "reminder"
        ])
        provider.assert_not_called()

    @patch("app.complete_text", side_effect=AssertionError("provider must not be called"))
    def test_three_second_reminder_due_claim_fires_once(self, provider):
        response = self.client.post("/ask", data={"message": "remainder lagao 3 sec ka", "timezone": "UTC"})
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        reminder = payload["widget"]["data"]["reminder"]
        due_at = datetime.fromisoformat(reminder["scheduled_for"].replace("Z", "+00:00"))
        self.assertGreater(due_at, datetime.now(timezone.utc))
        first = get_due_owned_reminders(self.user_id, now_utc=due_at + timedelta(milliseconds=1))
        second = get_due_owned_reminders(self.user_id, now_utc=due_at + timedelta(seconds=1))
        self.assertEqual([item["id"] for item in first], [reminder["id"]])
        self.assertEqual(second, [])
        persisted = load_message_records(self.conversation_id, self.user_id)[-1]["widget"]
        self.assertEqual(persisted, payload["widget"])
        provider.assert_not_called()

    @patch("app.complete_text", side_effect=AssertionError("provider must not be called"))
    def test_calendar_has_one_persisted_assistant_message_and_survives_reload(self, provider):
        response = self.client.post("/ask", data={
            "message": "What day is 20 October 2026?",
            "timezone": "Asia/Kolkata",
        })
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["widget"]["type"], "calendar")
        self.assertEqual(payload["widget"]["data"]["selected_date"], "2026-10-20")
        self.assertEqual(payload["widget"]["data"]["year"], 2026)
        self.assertEqual(payload["widget"]["data"]["month"], 10)
        records = load_message_records(self.conversation_id, self.user_id)
        self.assertEqual([record["role"] for record in records], ["user", "assistant"])
        self.assertEqual(records[-1]["widget"], payload["widget"])
        history = self.client.get(f"/conversation/{self.conversation_id}").get_json()
        self.assertEqual(len(history), 2)
        self.assertEqual(history[-1]["widget"], payload["widget"])
        provider.assert_not_called()

    @patch("app.complete_text", side_effect=AssertionError("provider must not be called"))
    def test_one_clock_request_creates_one_persisted_widget_message(self, provider):
        response = self.client.post("/ask", data={
            "message": "London me time kya hai",
            "timezone": "Asia/Kolkata",
        })
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["widget"]["type"], "clock")
        records = load_message_records(self.conversation_id, self.user_id)
        self.assertEqual([record["role"] for record in records], ["user", "assistant"])
        self.assertEqual(records[-1]["widget"], payload["widget"])
        history = self.client.get(f"/conversation/{self.conversation_id}").get_json()
        self.assertEqual(history[-1]["widget"], payload["widget"])
        provider.assert_not_called()

    @patch("app.complete_text", side_effect=AssertionError("provider must not be called"))
    def test_timer_response_has_absolute_persisted_runtime_seed(self, provider):
        response = self.client.post("/ask", data={"message": "2 minute 30 second timer"})
        self.assertEqual(response.status_code, 200)
        widget = response.get_json()["widget"]
        self.assertEqual(widget["type"], "timer")
        self.assertEqual(widget["data"]["duration_ms"], 150000)
        self.assertEqual(widget["data"]["state"], "running")
        self.assertTrue(widget["data"]["auto_start"])
        self.assertEqual(
            widget["data"]["target_end_at_ms"] - widget["data"]["started_at_ms"],
            150000,
        )
        provider.assert_not_called()

    @patch("app.complete_text", side_effect=AssertionError("provider must not be called"))
    def test_owner_physical_commands_reach_real_route_widget_contract(self, provider):
        cases = (
            ("time batao", "clock"),
            ("timer lagao 3sec ka", "timer"),
            ("timer lagao 5 sec ka", "timer"),
            ("ek remainder lagao 3 sec ka", "reminder"),
            ("ek reminder lagao 3 sec ka", "reminder"),
        )
        responses = {}
        for command, widget_type in cases:
            with self.subTest(command=command):
                response = self.client.post("/ask", data={
                    "message": command,
                    "timezone": "Asia/Kolkata",
                })
                self.assertEqual(response.status_code, 200)
                payload = response.get_json()
                self.assertEqual(payload["widget"]["type"], widget_type)
                self.assertEqual(payload["utility"]["widget"], payload["widget"])
                responses[command] = payload

        for command, expected_ms in (
            ("timer lagao 3sec ka", 3000),
            ("timer lagao 5 sec ka", 5000),
        ):
            timer_data = responses[command]["widget"]["data"]
            self.assertEqual(timer_data["duration_ms"], expected_ms)
            self.assertEqual(timer_data["state"], "running")
            self.assertTrue(timer_data["auto_start"])
            self.assertGreater(timer_data["target_end_at_ms"], timer_data["started_at_ms"])
            self.assertEqual(
                timer_data["target_end_at_ms"] - timer_data["started_at_ms"],
                expected_ms,
            )
            remaining_ms = timer_data["target_end_at_ms"] - int(time.time() * 1000)
            self.assertGreater(remaining_ms, 0)
            self.assertLessEqual(remaining_ms, expected_ms)
        for command in ("ek remainder lagao 3 sec ka", "ek reminder lagao 3 sec ka"):
            payload = responses[command]
            self.assertEqual(payload["widget"]["data"]["reminder"]["status"], "scheduled")
            self.assertTrue(payload["widget"]["data"]["reminder"]["enabled"])

        records = load_message_records(self.conversation_id, self.user_id)
        self.assertEqual(len(records), len(cases) * 2)
        self.assertEqual(
            [record.get("widget", {}).get("type") for record in records if record["role"] == "assistant"],
            ["clock", "timer", "timer", "reminder", "reminder"],
        )
        history = self.client.get(f"/conversation/{self.conversation_id}").get_json()
        self.assertEqual(
            [message["widget"]["type"] for message in history if message["role"] == "assistant"],
            ["clock", "timer", "timer", "reminder", "reminder"],
        )
        provider.assert_not_called()

    def test_reminder_edit_toggle_delete_and_owner_isolation(self):
        created = self.client.post("/api/reminders", json={
            "title": "Medicine",
            "scheduled_for": "2099-09-11 18:30",
            "timezone": "Asia/Kolkata",
        })
        self.assertEqual(created.status_code, 201)
        created_reminder = created.get_json()["reminder"]
        reminder_id = created_reminder["id"]
        self.assertEqual(created_reminder["timezone"], "Asia/Kolkata")
        self.assertIn("T13:00:00Z", created_reminder["scheduled_for"])
        disabled = self.client.patch(f"/api/reminders/{reminder_id}", json={"enabled": False})
        self.assertFalse(disabled.get_json()["reminder"]["enabled"])
        edited = self.client.patch(f"/api/reminders/{reminder_id}", json={
            "title": "Evening medicine",
            "scheduled_for": "2099-09-11 19:00",
            "timezone": "Asia/Kolkata",
        })
        self.assertEqual(edited.get_json()["reminder"]["title"], "Evening medicine")

        suffix = uuid.uuid4().hex[:10]
        other_email = f"widget-other-{suffix}@example.com"
        create_user(other_email.split("@", 1)[0], other_email, "test-pass-123")
        other_id = get_user_by_email(other_email)["id"]
        other_conversation = create_conversation(other_id, "Other")
        try:
            with self.client.session_transaction() as session_data:
                session_data["user_id"] = other_id
                session_data["conversation_id"] = other_conversation
            self.assertEqual(self.client.get(f"/api/reminders/{reminder_id}").status_code, 404)
            self.assertEqual(self.client.patch(f"/api/reminders/{reminder_id}", json={"enabled": True}).status_code, 404)
        finally:
            delete_user(other_id)

        with self.client.session_transaction() as session_data:
            session_data["user_id"] = self.user_id
            session_data["conversation_id"] = self.conversation_id
        deleted = self.client.delete(f"/api/reminders/{reminder_id}")
        self.assertEqual(deleted.get_json()["reminder"]["status"], "cancelled")

    def test_past_reminders_are_rejected(self):
        response = self.client.post("/api/reminders", json={
            "title": "Too late",
            "scheduled_for": "2020-01-01 00:00",
            "timezone": "UTC",
        })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "past_schedule")

    def test_due_reminder_is_claimed_only_once(self):
        past = datetime.now(timezone.utc) - timedelta(minutes=1)
        reminder = create_reminder(self.user_id, "Due now", past, "UTC")
        first = get_due_owned_reminders(self.user_id)
        second = get_due_owned_reminders(self.user_id)
        self.assertEqual([item["id"] for item in first], [reminder["id"]])
        self.assertIsNotNone(first[0]["triggered_at"])
        self.assertEqual(second, [])

    def test_active_v2_template_and_widget_assets_read_back(self):
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        html = page.get_data(as_text=True)
        self.assertIn("utility_widgets.css?v=utility-widgets-v5", html)
        self.assertIn("utility_widgets.js?v=utility-widgets-v5", html)
        self.assertIn("script_v2.js?v=final-ui-v10&amp;widgets=v3", html)
        self.assertLess(html.index("utility_widgets.js"), html.index("script_v2.js"))
        for asset in ("/static/utility_widgets.css", "/static/utility_widgets.js", "/static/script_v2.js"):
            with self.subTest(asset=asset):
                response = self.client.get(asset)
                self.assertEqual(response.status_code, 200)
                self.assertGreater(len(response.data), 100)


class UtilityWidgetFrontendContractTests(unittest.TestCase):
    def test_v2_page_loads_isolated_widget_assets_and_user_scope(self):
        template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        widgets = (ROOT / "static" / "utility_widgets.js").read_text(encoding="utf-8")
        self.assertIn("utility_widgets.css", template)
        self.assertIn("utility_widgets.js", template)
        self.assertEqual(template.count("utility-widgets-v5"), 2)
        self.assertIn("script_v2.js', v='final-ui-v10', widgets='v3'", template)
        self.assertIn("data-utility-storage-scope", template)
        self.assertIn('widget: data.widget || null', script)
        self.assertIn('widget: msg.widget || null', script)
        self.assertIn("target_end_at_ms", widgets)
        self.assertIn("timer.target_end_at_ms - now", widgets)
        self.assertIn("payloadTargetEndAtMs || startedAtMs + durationMs", widgets)
        self.assertIn("paused_remaining_ms", widgets)
        self.assertIn("localStorage", widgets)
        self.assertIn("utility-clock-hour", widgets)
        self.assertIn("utility-clock-minute", widgets)
        self.assertIn("utility-clock-second", widgets)
        self.assertIn("const instant = new Date()", widgets)
        self.assertIn("utility-progress-ring", widgets)
        self.assertIn('changeTimer(timerId, "cancel")', widgets)
        self.assertIn('timer.state === "paused" ? "Resume"', widgets)
        self.assertIn('view.start.hidden = timer.state === "running"', widgets)
        self.assertIn('view.pause.hidden = timer.state !== "running"', widgets)
        self.assertIn("renderedReminders.forEach(view => updateReminderCountdown(view))", widgets)
        self.assertIn("/api/reminders/due", widgets)
        self.assertNotIn("setInterval(createReminder", widgets)
        self.assertIn('if (widget.type === "calendar") return renderCalendar(widget.data, context)', widgets)
        self.assertIn("calendarStorageKey", widgets)

    def test_active_renderer_contains_real_clock_timer_and_reminder_dom_paths(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        widgets = (ROOT / "static" / "utility_widgets.js").read_text(encoding="utf-8")
        add_message = script.split("function addMessage(sender, text, type, options = {})", 1)[1].split("const siteAnnouncement", 1)[0]
        self.assertIn("window.VeyroUtilityWidgets.render(options.widget", add_message)
        self.assertIn('element("span", "utility-clock-hand utility-clock-hour")', widgets)
        self.assertIn('element("span", "utility-clock-hand utility-clock-minute")', widgets)
        self.assertIn('element("span", "utility-clock-hand utility-clock-second")', widgets)
        self.assertIn('element("div", "utility-progress-ring")', widgets)
        self.assertIn('element("div", "utility-reminder-dial")', widgets)
        self.assertIn('if (widget.type === "reminder") return renderReminder(widget.data)', widgets)
        self.assertIn('element("section", "utility-widget veyro-calendar-widget")', widgets)

    def test_calendar_month_navigation_is_local_and_uses_native_date_math(self):
        widgets = (ROOT / "static" / "utility_widgets.js").read_text(encoding="utf-8")
        calendar = widgets.split("function utcCalendarDate", 1)[1].split("function render(widget", 1)[0]
        self.assertIn("value.setUTCFullYear(year, monthIndex, day)", calendar)
        self.assertIn("utcCalendarDate(shownYear, shownMonth, 0).getUTCDate()", calendar)
        self.assertIn("shownYear = moved.getUTCFullYear()", calendar)
        self.assertIn("shownMonth = moved.getUTCMonth() + 1", calendar)
        self.assertIn('previous.addEventListener("click", () => moveMonth(-1))', calendar)
        self.assertIn('next.addEventListener("click", () => moveMonth(1))', calendar)
        self.assertIn("writeCalendarView(messageId, shownYear, shownMonth)", calendar)
        self.assertNotIn("requestJson", calendar)

    def test_timer_live_state_machine_is_absolute_and_single_controller(self):
        widgets = (ROOT / "static" / "utility_widgets.js").read_text(encoding="utf-8")
        snapshot = widgets.split("function timerSnapshot", 1)[1].split("function updateTimer", 1)[0]
        update = widgets.split("function updateTimer", 1)[1].split("function changeTimer", 1)[0]
        change = widgets.split("function changeTimer", 1)[1].split("function renderTimer", 1)[0]
        render = widgets.split("function renderTimer", 1)[1].split("function clockFormat", 1)[0]
        self.assertIn("Math.max(0, timer.target_end_at_ms - now)", snapshot)
        self.assertIn("if (!timer.notified)", update)
        self.assertIn("timer.notified = true", update)
        self.assertIn("remaining / timer.duration_ms", update)
        self.assertIn('timer.state = "completed"', update)
        self.assertIn("timer.paused_remaining_ms = timerSnapshot(timer, now)", change)
        self.assertIn("timer.target_end_at_ms = now + remainingMs", change)
        self.assertIn("timer.paused_remaining_ms = timer.duration_ms", change)
        self.assertIn('timer.state = "cancelled"', change)
        self.assertIn("payloadTargetEndAtMs || startedAtMs + durationMs", render)
        self.assertIn("timers[timerId] = safeTimerState(timers[timerId], fallback)", render)
        self.assertIn("updateTimer(timerId, true)", render)
        self.assertIn("scheduleTimerController(timerId)", render)
        self.assertIn("stopTimerController(timerId)", widgets)
        self.assertIn("timerControllers.set(timerId, controller)", widgets)
        self.assertIn("window.requestAnimationFrame(paint)", widgets)
        self.assertEqual(widgets.count("window.setInterval(function ()"), 1)

    def test_clock_and_reminder_live_loops_share_real_timestamp_sources(self):
        widgets = (ROOT / "static" / "utility_widgets.js").read_text(encoding="utf-8")
        clock = widgets.split("function updateClock", 1)[1].split("function renderClock", 1)[0]
        reminder = widgets.split("function updateReminderCountdown", 1)[1].split("async function requestJson", 1)[0]
        self.assertIn("const instant = new Date()", clock)
        self.assertIn("clockParts(instant, view.timezone)", clock)
        self.assertIn("clockFormat(instant, view.timezone", clock)
        self.assertIn("allowDetached = false", clock)
        self.assertIn("dueAtMs - now", reminder)
        self.assertIn("remainingMs / totalMs", reminder)
        self.assertIn('view.countdown.textContent = remainingMs > 0', reminder)
        self.assertIn('document.addEventListener("visibilitychange"', widgets)
        self.assertNotIn(".forEach(updateTimer)", widgets)
        self.assertNotIn(".forEach(updateClock)", widgets)
        self.assertNotIn(".forEach(updateReminderCountdown)", widgets)
        self.assertIn("instant.getMilliseconds() / 1000", widgets)
        self.assertIn('window.addEventListener("pageshow", resyncLiveWidgets)', widgets)
        self.assertIn('window.addEventListener("focus", resyncLiveWidgets)', widgets)

    def test_pre_mount_render_does_not_unregister_live_widget_controllers(self):
        widgets = (ROOT / "static" / "utility_widgets.js").read_text(encoding="utf-8")
        timer_render = widgets.split("function renderTimer", 1)[1].split("function clockFormat", 1)[0]
        clock_render = widgets.split("function renderClock", 1)[1].split("function reminderState", 1)[0]
        reminder_render = widgets.split("function renderReminder", 1)[1].split("function render(widget", 1)[0]
        self.assertIn("updateTimer(timerId, true)", timer_render)
        self.assertIn("updateClock(view, true)", clock_render)
        self.assertIn("updateReminderView(view, reminder, true)", reminder_render)
        self.assertIn("window.setTimeout", timer_render)
        self.assertIn("window.setTimeout", clock_render)
        self.assertIn("window.setTimeout", reminder_render)

    def test_shared_premium_family_is_theme_and_viewport_safe(self):
        styles = (ROOT / "static" / "utility_widgets.css").read_text(encoding="utf-8")
        self.assertIn("width: min(100%, 330px)", styles)
        self.assertIn('html[data-theme="light"] .utility-widget', styles)
        self.assertIn('html[data-theme="dark"] .utility-widget', styles)
        self.assertIn('html[data-theme="glass"] .utility-widget', styles)
        self.assertIn(".utility-clock-face", styles)
        self.assertIn(".utility-progress-ring", styles)
        self.assertIn(".utility-reminder-dial", styles)
        self.assertIn(".veyro-calendar-widget", styles)
        self.assertIn(".calendar-day-selected", styles)
        self.assertIn("@media (max-width: 600px)", styles)
        self.assertIn("@media (min-width: 601px) and (max-width: 1024px)", styles)


if __name__ == "__main__":
    unittest.main()
