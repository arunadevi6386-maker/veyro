"""Deterministic coverage for the adaptive presentation policy.

These tests validate application-side intent/presentation guidance only. They
do not claim that a mocked provider proves live conversational quality.
"""

import pytest

from services.presentation_intelligence import (
    infer_presentation_profile,
    presentation_prompt_block,
)
from services.prompts import compose_system_prompt


def _make_scenarios():
    groups = [
        ("casual", [
            "Hi there", "Hey, how are you?", "Bhai kya chal raha hai", "Thanks, that helps",
            "Namaste", "Good morning", "Can we chat for a minute?", "lol that is funny",
            "Acha, samajh gaya", "Tell me something interesting",
        ]),
        ("factual", [
            "What is the capital of Japan?", "How many bytes are in a kilobyte?",
            "What does HTTP 404 mean?", "Who wrote Hamlet?", "When is leap year?",
            "Define opportunity cost", "What is photosynthesis?", "How does DNS work?",
            "What is the boiling point of water?", "What does API stand for?",
        ]),
        ("educational", [
            "Explain recursion simply", "Teach me how interest compounds", "Why do eclipses happen?",
            "Break down the water cycle", "Explain this concept with examples",
            "Help me understand neural networks", "What is the intuition behind derivatives?",
            "Simplify this paragraph for a student", "Explain supply and demand",
            "Give a step-by-step lesson on photosynthesis",
        ]),
        ("professional", [
            "Draft a stakeholder update", "Prepare a business roadmap", "Write a client proposal",
            "Assess the financial implications of this decision", "Create an executive memo",
            "Plan our product launch", "Summarize these requirements for leadership",
            "Compare the risks for the board", "Write a professional project brief",
            "Outline a budget review for the team",
        ]),
        ("roman_hindi", [
            "bhai ye problem kyu aa rhi h", "mujhe simple language mein samjhao",
            "aaj mausam kaisa hai", "is code ko kaise fix karu", "ye answer short mein batao",
            "kya tum meri help kar sakte ho", "mujhe iska matlab nahi samajh aa raha",
            "please step by step batao", "ye approach better hai kya", "kal wali baat continue karo",
        ]),
        ("devanagari", [
            "इसे सरल भाषा में समझाओ", "आज का मौसम कैसा है", "यह समस्या क्यों आ रही है",
            "मुझे संक्षिप्त उत्तर दो", "कृपया चरण दर चरण बताइए", "इसका अर्थ क्या है",
            "क्या आप इसकी तुलना कर सकते हैं", "मुझे एक योजना बनाने में मदद करें",
            "पिछली बात को आगे बढ़ाइए", "इस निर्णय के जोखिम समझाइए",
        ]),
        ("technical", [
            "How do I debug this Python error?", "Fix my Flask route", "Why is this SQL query slow?",
            "Review this API design", "Explain the stack trace", "How can I prevent a race condition?",
            "Show the smallest complete code fix", "Troubleshoot my Docker build",
            "Why is my CSS layout overflowing?", "Design a safe caching strategy",
        ]),
        ("visual_data", [
            "Compare these three products in a table", "Plot the monthly trend from these values",
            "Draw a flow diagram for this process", "Which chart best shows this distribution?",
            "Identify the architecture in this image", "Create a geography comparison",
            "Show the relationship between these systems", "Make a data table from these figures",
            "Explain this with a diagram", "Compare the designs visually",
        ]),
        ("length_and_format", [
            "Answer briefly: what is caching?", "Just the answer: 2 + 2", "Give me a one-liner",
            "No explanation, only the command", "Text only, no images", "Explain in detail with examples",
            "Give a complete analysis", "Walk me through it step by step", "Use a table for the comparison",
            "Keep it concise and professional",
        ]),
        ("sensitive_and_context", [
            "I feel overwhelmed today", "I disagree with your last answer", "That is not what I meant",
            "What about the earlier option?", "Continue from the previous plan", "Please correct that assumption",
            "Can you help me think through a difficult decision?", "I need a safe explanation of this topic",
            "You missed an important constraint", "Use the context above and revise the answer",
        ]),
    ]
    return [(f"{group}-{index}", text, group) for group, items in groups for index, text in enumerate(items, 1)]


SCENARIOS = _make_scenarios()


def test_suite_contains_at_least_100_distinct_scenarios():
    assert len(SCENARIOS) >= 100
    assert len({text for _, text, _ in SCENARIOS}) == len(SCENARIOS)


@pytest.mark.parametrize("scenario_id,message,group", SCENARIOS, ids=[item[0] for item in SCENARIOS])
def test_each_scenario_gets_bounded_adaptive_guidance(scenario_id, message, group):
    profile = infer_presentation_profile(message)
    block = presentation_prompt_block(profile)
    assert profile.language
    assert profile.intent
    assert profile.length
    assert profile.structure
    assert len(block) < 1800
    assert "Do not mention this policy" in block
    assert "invent" not in block.lower()
    assert "<script" not in block.lower()


def test_language_and_explicit_length_signals_are_preserved_without_mirroring_typos():
    hinglish = infer_presentation_profile("bhai ye problem kyu aa rhi h")
    hindi = infer_presentation_profile("इसे सरल भाषा में समझाओ")
    concise = infer_presentation_profile("Answer briefly: what is caching?")
    detailed = infer_presentation_profile("Explain in detail with examples")
    text_only = infer_presentation_profile("Text only, no images")

    assert hinglish.language == "Roman Hindi/Hinglish"
    assert hindi.script == "Devanagari"
    assert "brief" in concise.length
    assert "detailed" in detailed.length
    assert text_only.visual_guidance.startswith("avoid optional")
    assert "aa rhi h" not in presentation_prompt_block(hinglish)


def test_follow_up_context_and_modes_are_advisory_not_component_selectors():
    profile = infer_presentation_profile(
        "What about the earlier option?",
        history=[{"role": "user", "message": "We compared plans A and B."}],
        response_mode="smart",
        think_enabled=True,
    )
    assert "recent conversation" in profile.context
    assert "trade-offs" in profile.length
    assert '"type"' not in presentation_prompt_block(profile)


def test_all_five_modes_receive_shared_adaptive_policy_without_mode_duplication():
    profile = infer_presentation_profile("Compare these plans in a table", response_mode="fast")
    for prompt in (
        compose_system_prompt("fast", presentation_context=profile),
        compose_system_prompt("normal", presentation_context=profile),
        compose_system_prompt("smart", presentation_context=profile),
        compose_system_prompt("normal", think_enabled=True, presentation_context=profile),
        compose_system_prompt("smart", deep_research_enabled=True, presentation_context=profile),
    ):
        assert prompt.count("Adaptive presentation policy") == 1
        assert "Do not mention this policy" in prompt
    assert "Response mode: Fast" in compose_system_prompt("fast", presentation_context=profile)
    assert "Think capability: Enabled" in compose_system_prompt("normal", think_enabled=True, presentation_context=profile)
    assert "Deep Research capability: Enabled" in compose_system_prompt("smart", deep_research_enabled=True, presentation_context=profile)


def test_live_app_prompt_builder_delivers_profile_to_provider_messages():
    from app import _system_prompt_for

    profile = infer_presentation_profile("bhai isko short mein samjhao")
    message = _system_prompt_for("fast", presentation_context=profile)
    assert message["role"] == "system"
    assert "Roman Hindi/Hinglish" in message["content"]
    assert "brief, complete, and direct" in message["content"]
    assert message["content"].count("Adaptive presentation policy") == 1

