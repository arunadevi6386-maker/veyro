# Known issues and blockers

| Severity | Area | Finding | Evidence |
| --- | --- | --- | --- |
| High for live mode verification | OpenRouter authentication | The configured credential is present. An authenticated credential check returned HTTP 401, and the application recorded an authentication failure before recovery. Owner action is required to replace or restore the credential. | [Live API log](live-api.log) · [Credential status](live-api.json) |
| High for live mode verification | Gemini recovery quota | Gemini 3 Flash Preview returned HTTP 429 on both the initial reasoning request and a later Normal request. The router then cooled that model down. Fast remained available through Gemini Flash-Lite. The four recovery modes were tested with deterministic app fixtures, while their current live verification remains blocked. | [Repeated live requests](live-modes-final.json) · [Provider log](live-modes-final.log) |
| Verification limitation | Physical Sound and Haptics | Edge tests exercised software event handling, browser capability checks, and preference persistence. Physical sound and vibration were outside the available setup. | [Combined browser results](combined-focused.xml) |

## Previously recorded defects and test instability

| Check | Cause and correction |
| --- | --- |
| `test_failed_command_preferences_api_never_traps_user` | The browser test waited for an intentionally hidden dialog to become visible before asserting it was hidden. It now waits for attachment, then verifies the dialog remains hidden and can still open and close. |
| `test_smart_title_poll_updates_the_correct_sidebar_row` | The browser test passed a Playwright keyword-only argument positionally. Correcting the call allowed the test to verify the updated title appears on the correct sidebar row. |
| `test_full_voice_turn_uses_one_ask_and_one_tts_request_with_real_playback_controls` | The test asserted the HTML audio path and dispatched an HTML audio-ended event while the browser could select scheduled Web Audio. The fixture now explicitly exercises the HTML audio path. |
| `test_browser_confident_speech_barges_in_and_stale_audio_cannot_restart` | Going back to Listening reset the measured latency immediately after an interruption. Voice diagnostics retain the last measured interruption within the open session. The test samples against the browser clock instead of assigning future timestamps. |
| `test_recording_paused_cancel_media_and_exactly_once_compact_gesture` | The test sampled a 300 ms hold at a fixed 340 ms wall-clock delay. It now waits for the observable action-rail state and still checks gesture cancellation and exactly-once sending. |
| `test_typewriter_visual_evidence[compact-1440]` | The test attempted to pause the Spotlight pulse after several rendering frames, and under load could sample after the pulse had ended. It now pauses the actual animation as it is created and retains both original pixel comparisons. |

The cached sidebar test, compact Voice gesture, and compact Spotlight screenshot each passed both repeat runs. [Repeat run 1](stability-check-1.xml) · [Repeat run 2](stability-check-2.xml)

The four previously reproduced failures and both intermittent checks passed in the complete suite. [Final full suite](full-final.xml)
