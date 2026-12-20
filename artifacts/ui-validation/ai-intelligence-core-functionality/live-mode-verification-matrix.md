# Live mode matrix

| Mode/path | Result | Evidence |
|---|---|---|
| Fast | PASS — streamed text and contextual follow-up | `live-verification.json` |
| Normal | BLOCKED by provider readiness/quota | `live-verification.json`, `provider-diagnosis.md` |
| Smart | BLOCKED by provider readiness/quota | same |
| Think | BLOCKED by provider readiness/quota | same |
| Deep Research | BLOCKED by text provider; research intent/source plumbing remains implemented | same |
| Vision upload/follow-up | PASS | controlled ORCHID 742 result in `live-verification.json` |
| PDF | PASS — real PDF URL/file | `live-verification.json`, `pdf-samples/verification.json` |
| Calculator | PASS — HTTP 200 structured tool | `live-components-verification.json` |
| Reference images | PASS — direct live Tavily retrieval; malformed model blocks safely rejected | `live-reference-fetch.json`, `live-components-verification.json` |
