# Before/after examples

These are prompt-policy examples, not fabricated provider responses.

## Roman Hindi troubleshooting

Before: static rules said to detect language, but supplied no per-turn signal.

After: the policy marks `Roman Hindi/Hinglish`, intent `troubleshooting or
execution`, and requests a short useful fix without imitating spelling errors.

## Explicit brevity

Before: the model had general proportional-length guidance only.

After: “Answer briefly: what is caching?” yields a `brief, complete, and direct`
policy and plain text as the default surface.

## Follow-up

Before: recent history was sent, but no presentation hint distinguished a
reference such as “What about the earlier option?” from a new question.

After: the policy says to resolve the reference against recent conversation and
not ask the user to repeat information already available.

## Visual restraint

Before: visual schemas were available but generic guidance applied.

After: “Text only, no images” explicitly suppresses optional visuals, while a
grounded comparison may consider a table or chart. The policy never creates a
component or invents data.
