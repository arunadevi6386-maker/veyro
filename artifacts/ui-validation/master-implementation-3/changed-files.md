# Batch 3 changed files

| Area | Files | Change |
| --- | --- | --- |
| Sidebar and composer | `templates/index_v2.html`, `static/premium_liquid_glass.css`, `static/composer_compact.css` | Separate brand and close placements within the existing sidebar header. One layout-aware Plus menu with a secondary Image/Video choice and existing actions. |
| Conversation frontend | `static/script_v2.js`, `static/style_v2.css` | Paper-plane animation on confirmed message acceptance. Option cards use native controls. Charts and visuals extend the existing Markdown renderer. |
| Conversation backend | `app.py`, `database.py`, `services/postgresql_schema.py`, `services/structured_responses.py`, `services/prompts.py` | Validate structured content and ground factual chart values. Resolve selected IDs against the owned assistant response and save the continuation and its selection atomically. Add an idempotent storage migration and keep the existing text provider routes. |
| Voice diagnostics | `static/voice_mode.js` | Retain the measured interruption latency when listening resumes within the same Voice session. |

| Test files | Coverage |
| --- | --- |
| `tests/test_master_implementation_3_browser.py`, `tests/test_structured_conversations.py` | Sidebar and Plus menu behavior, send acceptance and cancellation, option selection and persistence, chart validation, and concurrency. |
| `tests/test_composer_tools_menu.py`, `tests/test_premium_liquid_glass_edge.py` | Updated expectations for the layout-specific menu and distinct expanded and collapsed sidebar controls. |
| `tests/test_keyboard_shortcuts_browser.py`, `tests/test_smart_titles_browser.py` | Correct Playwright wait conditions for command-menu recovery and Smart Titles polling. |
| `tests/test_voice_mode.py`, `tests/test_voice_streaming.py`, `tests/test_voice_send_action.py` | Exercise the intended HTML audio path, use real-time sample timestamps for interruption, and wait for the compact gesture's observable state. |
| `tests/test_typewriter_visual_repair_edge.py` | Pause the real spotlight animation at the intended phase as it is created, retaining the existing pixel comparison. |
