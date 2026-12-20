"""Regression coverage for adaptive assistant-response presentation."""

from pathlib import Path

from services import prompts


ROOT = Path(__file__).resolve().parents[1]


def _scope(source, start, end):
    return source.split(start, 1)[1].split(end, 1)[0]


def test_presentation_policy_is_compact_canonical_and_adaptive():
    composed = prompts.compose_system_prompt()
    normalized = " ".join(composed.split())

    assert composed.count("VEYRO RESPONSE PRESENTATION") == 1
    assert prompts.VEYRO_RESPONSE_PRESENTATION.strip() in composed
    assert "very short answers usually need no heading" in normalized
    assert "Use bullets for features, options, pros and cons" in normalized
    assert "Use numbered lists for instructions, processes, and ordered steps" in normalized
    assert "Reserve fenced blocks for actual multiline code or configuration" in normalized
    assert "Use tables only for genuinely structured comparisons" in normalized
    assert "Do not force an Introduction, Overview" in normalized


def test_existing_renderer_supports_structured_markdown_with_safe_dom_nodes():
    script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
    renderer = _scope(script, "function renderAssistantMarkdown", "function appendAssistantGeneratedFiles")

    assert "readMarkdownTable(lines, index)" in renderer
    assert "createMarkdownTable(tableData)" in renderer
    assert 'document.createElement("hr")' in renderer
    assert 'document.createElement("blockquote")' in renderer
    assert "readMarkdownList(lines, index)" in renderer
    assert 'previousLine.endsWith("  ")' in renderer
    assert "body.replaceChildren(root)" in renderer
    assert "innerHTML" not in renderer


def test_response_presentation_css_is_scoped_and_overflow_safe():
    css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")

    assert ".veyro-response-table-scroll" in css
    assert "overflow-x: auto" in css
    assert ".veyro-response-table :is(th, td)" in css
    assert ".veyro-markdown blockquote" in css
    assert ".veyro-markdown hr" in css


def test_enhanced_response_components_use_allowlists_and_safe_dom_fallbacks():
    script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
    enhanced = _scope(script, "function createResponseIcon", "function safeExternalUrl")

    assert "RESPONSE_ICON_REGISTRY" in script
    assert "RICH_RESPONSE_SCHEMA_VERSION" in script
    assert "CALLOUT_TYPES" in script
    assert "CHART_TYPES" in script
    assert "createStructuredResponseComponent" in enhanced
    assert "normaliseChartData" in enhanced
    assert "Number.isFinite" in enhanced
    assert "textContent" in enhanced
    assert "innerHTML" not in enhanced
    assert 'createCodeViewerBlock(codeLines, "json")' in script


def test_enhanced_markdown_supports_callouts_math_diagrams_charts_and_details():
    script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
    renderer = _scope(script, "function renderAssistantMarkdown", "function appendAssistantGeneratedFiles")

    assert "readMarkdownCallout(lines, index)" in renderer
    assert "MATH_FENCE_LABELS.has(fenceLabel)" in renderer
    assert "DIAGRAM_FENCE_LABELS.has(fenceLabel)" in renderer
    assert "CHART_FENCE_LABELS.has(fenceLabel)" in renderer
    assert "DETAILS_FENCE_LABELS.has(fenceLabel)" in renderer
    assert "createStructuredResponseComponent" in renderer


def test_math_renderer_builds_allowlisted_mathml_without_html_injection():
    script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
    math = _scope(script, "const MATHML_NAMESPACE", "function diagramNodeLabel")

    assert '"http://www.w3.org/1998/Math/MathML"' in math
    assert 'createMathMlElement("mfrac")' in math
    assert 'createMathMlElement("msqrt")' in math
    assert 'createMathMlElement("msubsup")' in math
    assert 'createMathMlElement("mtable")' in math
    assert "document.createElementNS" in math
    assert "innerHTML" not in math


def test_inline_semantics_and_nested_task_lists_are_supported_without_raw_html():
    script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
    inline = _scope(script, "function appendInlineMarkdown", "function appendAssistantImageMarkdown")
    lists = _scope(script, "function readMarkdownList", "function safeExternalUrl")

    for element in ('"del"', '"u"', '"mark"', '"sup"', '"sub"'):
        assert f"document.createElement({element})" in inline
    assert "createResponseMath" in inline
    assert "RESPONSE_ICON_REGISTRY[iconName]" in inline
    assert 'checkbox.type = "checkbox"' in lists
    assert "checkbox.disabled = true" in lists
    assert "innerHTML" not in inline + lists


def test_rich_response_styles_cover_accessibility_mobile_and_monochrome():
    css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
    monochrome = (ROOT / "static" / "monochrome_theme.css").read_text(encoding="utf-8")

    for selector in (
        ".veyro-callout", ".veyro-math-block", ".veyro-diagram",
        ".veyro-chart", ".veyro-response-details", ".veyro-sr-only",
    ):
        assert selector in css
        if selector != ".veyro-sr-only":
            assert selector in monochrome
    assert "overflow-x: auto" in css
    assert "@media (max-width: 768px)" in css


def test_prompt_teaches_models_when_to_use_supported_rich_formats():
    presentation = prompts.VEYRO_RESPONSE_PRESENTATION

    assert "> [!WARNING]" in presentation
    assert "fenced `math` block" in presentation
    assert "fenced `diagram` block" in presentation
    assert "fenced `chart` block" in presentation
    assert ":icon[name]:" in presentation
    assert "never invent" in presentation
