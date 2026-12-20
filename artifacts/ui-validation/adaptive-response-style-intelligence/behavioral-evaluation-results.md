# Behavioral evaluation results

The application-side evaluation contains 100 distinct paraphrased scenarios
covering casual conversation, factual questions, education, professional work,
Roman Hindi/Hinglish, Devanagari Hindi, technical troubleshooting, visual/data
requests, explicit length/format constraints, sensitive conversation, follow-up
references, corrections, and disagreements.

Result: 100/100 scenarios produced bounded profiles and safe advisory blocks;
the complete adaptive test file finished 105 passed. The focused test run was
green. Rubric checks cover intent, language/script,
length, structure, visual restraint, context guidance, explicit constraints,
bounded size, no user-text echo, no executable markup, and no forced component
selector.

This is a deterministic application-side evaluation. It does not claim that
mocked or heuristic profiles establish live provider conversational quality.
Live quality claims are limited to the provider evidence documented separately.
