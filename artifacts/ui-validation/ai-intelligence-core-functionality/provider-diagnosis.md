# Live provider diagnosis

The live checks were executed against the configured providers and recorded without masking failures.

- Fast text completed live and streamed successfully.
- Vision completed live on the controlled image (`ORCHID 742`, blue square) and a follow-up used stored image history.
- PDF generation completed live and returned a real owner-scoped generated-file URL.
- Structured responses and calculator completed live. Direct Tavily retrieval completed live with three normalized images and HTTPS source attribution (`live-reference-fetch.json`); when a provider emitted a malformed media-search block, the validator safely rejected it rather than claiming images existed.
- Normal, Smart, Think, and Deep Research text requests were unavailable in the preserved live run after provider exhaustion. Evidence records Gemini HTTP 429 daily quota (`retry_after` was bounded) and the earlier Edge baseline recorded OpenRouter HTTP 401. NVIDIA text is registered/live-verified in the local readiness catalog but is not user-routing eligible, so the router correctly does not bypass that policy. The vision NVIDIA model also returned HTTP 410 in the baseline and is quarantined.

Owner action required for those modes: repair/rotate the OpenRouter credential or wait/increase Gemini daily quota, and explicitly enable a verified NVIDIA text model for user routing after operational approval. No application-side bypass was added.
