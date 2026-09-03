# Veyro external release gates

These are checklists, not evidence of completion.

| Gate | Status | Required evidence |
|---|---|---|
| REAL_GOOGLE_OAUTH | `EXTERNAL_VERIFICATION_REQUIRED` | Real Google account consent, callback, session creation, repeat login, denial/error path, and logout on the intended HTTPS host. |
| REAL_IPHONE_SAFARI | `EXTERNAL_VERIFICATION_REQUIRED` | Login, composer/send, keyboard, sidebar, settings, attachment viewer, history, and logout on a physical iPhone Safari. |
| REAL_ANDROID_CHROME | `EXTERNAL_VERIFICATION_REQUIRED` | Same core flow on a physical Android Chrome device. |
| REAL_DESKTOP_BROWSER | `EXTERNAL_VERIFICATION_REQUIRED` | Chrome/Edge/Firefox normal chat, history, settings, attachments, media UI, and responsive breakpoints. |
| PRODUCTION_SMOKE | `USER_APPROVAL_REQUIRED` | Approved deployment, HTTPS health, auth, one normal chat, fallback behavior, owner-scoped attachments, admin authorization, and sanitized logs. |
| PRIVATE_ALPHA | `READY_AFTER_MANUAL_DEVICE_QA_AND_APPROVAL` | Priority-A local load/security evidence is complete; complete the consolidated real-device evidence, production smoke after an approved deploy, and explicit rollout approval. |

`GOOGLE_OAUTH_REAL_E2E = EXTERNAL_VERIFICATION_REQUIRED`
`REAL_DEVICE_QA = EXTERNAL_VERIFICATION_REQUIRED`
`PRODUCTION_ROLLOUT = USER_APPROVAL_REQUIRED`
