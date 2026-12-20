# Architecture summary

`app.py` owns request orchestration and durable conversation integration. `services/model_router.py` selects readiness-eligible providers with cooldown/quarantine state. `services/ai.py` handles typed text/vision streams and normalizes provider errors. `structured_responses.py` validates model output; `response_tools.py` evaluates bounded tools; `response_composition.py` resolves trusted media. `pdf_generation.py` produces validated PDFs. The frontend renders canonical blocks and performs local interaction without provider round trips.
