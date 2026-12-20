# Remaining issues

| Area | Observed issue | Comparison with Batch 1 |
| --- | --- | --- |
| Keyboard command menu | `test_failed_command_preferences_api_never_traps_user` timed out waiting for the menu when the preferences request fails. | Same test and timeout. |
| Smart Titles | `test_smart_title_poll_updates_the_correct_sidebar_row` calls Playwright's `wait_for_function` with an argument in the positional slot the library rejects. The browser polling assertion was blocked by the test error. | Same test and invocation error. |
| Voice playback | `test_full_voice_turn_uses_one_ask_and_one_tts_request_with_real_playback_controls` timed out before reaching the Speaking state. | Same test and timeout. |
| Voice interruption | `test_browser_confident_speech_barges_in_and_stale_audio_cannot_restart` observed a missing interruption latency. | Same test and missing metric. |
| Compact Voice gesture | `test_recording_paused_cancel_media_and_exactly_once_compact_gesture` found the action rail closed at its fixed 340 ms check for a 300 ms hold. It passed the initial full run and three isolated reruns. | Passed in Batch 1. The gesture code and timer were outside the batch changes. |
| Compact Typewriter Warm Spotlight screenshot | `test_typewriter_visual_evidence[compact-1440]` passed in both full runs here and failed two focused reruns. Both measured equal zero pixel warmth at the compared points. The independent spotlight and native composer tests passed in the focused rerun. | Same pixel assertion as the previous batch. |
| OpenRouter | The configured credential returned HTTP 401. The Normal request recovered through Gemini. Subsequent reasoning requests used Gemini after the process quarantined OpenRouter. | Same authentication failure. |
| Physical feedback | Browser tests exercised Sound and Haptics event paths. Physical speaker output and vibration remain unverified. | Same hardware verification limitation. |

The first full run caught a new card overflow measurement caused by the size of the reflection layer. The layer now has its own clipping container. The revised code passed the six-viewport premium homepage test and the focused rerun. [Initial full run](full-regression.xml) · [First intermittent rerun](intermittent-rerun-1.xml) · [Second intermittent rerun](intermittent-rerun-2.xml)

The full-suite environment skipped two JavaScript helper tests because it did not have Node on its PATH. Both passed in a separate run using the Node executable bundled with Playwright. [Node-backed rerun](node-backed-skips.xml)

[Compact Voice gesture rerun 1](voice-gesture-rerun-1.xml) · [Rerun 2](voice-gesture-rerun-2.xml) · [Rerun 3](voice-gesture-rerun-3.xml)
