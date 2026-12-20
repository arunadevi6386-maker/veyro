# Response-style audit

## Findings before refinement

The canonical prompt already covered natural conversation, language/script
adaptation, proportional length, Markdown choices, visual honesty, structured
schemas, safety, and provider/tool honesty. The renderer already used DOM
construction and allowlists. The gap was composition-time awareness: every
non-neutral request received the same static guidance, with no compact signal
for the current language, intent, explicit short/detailed constraint, follow-up
context, or whether visuals should even be considered.

## Refinement

The new profile is deliberately advisory. It classifies broad intent and
presentation constraints, adds recent-context guidance only for follow-ups, and
keeps evidence requirements in the shared prompt. It does not perform
keyword-only component selection and does not insert model-generated content.
All five modes retain their existing Fast, Normal, Smart, Think, and Deep
Research blocks, with the same identity, safety, accuracy, and source rules.

## Second-pass audit

Reviewed prompt composition, `/ask`, typed streaming finalization, image context,
regeneration, structured validation, and browser render paths after the change.
The adaptive block is bounded, contains no user text, contains no executable
markup, and is absent for neutral requests. Existing renderer and optical
selector surfaces remain unchanged.
