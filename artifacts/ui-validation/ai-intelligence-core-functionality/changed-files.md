# Changed implementation areas

- Backend: `app.py`, `database.py`, `services/ai.py`, `services/model_router.py`, `services/provider_errors.py`, `services/pdf_generation.py`, `services/structured_responses.py`, `services/response_tools.py`, `services/reference_media.py`, `services/response_composition.py`, `services/attachment_history.py`, `services/message_attachment_storage.py`, and `services/request_deduplication.py`.
- Frontend: `templates/index_v2.html`, `static/script_v2.js`, `static/response_tools.js`, and `static/response_tools.css`.
- Verification: `tests/test_ai_intelligence_core.py`, `tests/test_ai_intelligence_browser.py`, live/PDF/baseline scripts, and artifacts in this directory.

Other pre-existing worktree changes were preserved and not reverted.
