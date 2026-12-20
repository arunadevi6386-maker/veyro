import pathlib


ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
STYLE = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")


def scope(start, end):
    return SCRIPT.split(start, 1)[1].split(end, 1)[0]


def test_fenced_source_code_uses_the_dom_built_code_viewer_once():
    renderer = scope("function renderAssistantMarkdown", "function appendAssistantGeneratedFiles")
    assert renderer.count("createCodeViewerBlock(codeLines, fence[1])") == 1
    assert "body.replaceChildren(root)" in renderer
    assert "innerHTML" not in renderer


def test_preferences_keep_only_the_essential_public_surface():
    defaults = scope("const DEFAULT_CODE_PREFERENCES", "const CODE_LANGUAGE_DETAILS")
    for contract in ('fontSize: "default"', 'fontFamily: "default"', "lineNumbers: false", "wordWrap: false", 'theme: "follow"'):
        assert contract in defaults
    for removed in ("density", "showHeader", "scrollbarSize", "scrollbarVisibility", "scrollbarStyle", "lineHeight"):
        assert removed not in defaults


def test_legacy_preferences_are_migrated_without_breaking_or_erasing_the_record():
    normalizer = scope("function normaliseCodePreferences", "function loadCodePreferences")
    loader = scope("function loadCodePreferences", "function saveCodePreferences")
    saver = scope("function saveCodePreferences", "function formatCodeLanguage")
    assert 'candidate.fontSize === "extra-large" ? "large"' in normalizer
    assert '["menlo", "monaco", "courier-new"]' in normalizer
    assert 'candidate.theme === "monochrome" ? "follow"' in normalizer
    assert "codePreferenceStorageRecord = stored" in loader
    assert "{ ...codePreferenceStorageRecord, ...codePreferences }" in saver


def test_each_viewer_has_separate_original_working_and_draft_code_state():
    builder = scope("function createCodeViewerBlock", "function isLikelySourceCode")
    assert 'const rawCode = codeLines.join("\\n")' in builder
    assert "originalCode: rawCode" in builder
    assert "workingCode: rawCode" in builder
    assert "draftCode: rawCode" in builder
    assert "edited: false" in builder
    assert "editing: false" in builder
    assert "instances: new Set()" in builder
    assert "wrapper.dataset.codeViewerId" in builder


def test_default_header_has_edit_copy_expand_and_more_but_no_download():
    header = scope("function renderCodeViewerHeader", "function closeCodeMoreMenu")
    assert 'createCodeToolButton("Edit code", "fa-pen", "edit"' in header
    assert 'createResponseCopyButton("Copy"' in header
    assert 'createCodeToolButton("Expand code", "fa-expand", "expand"' in header
    assert 'createCodeToolButton("More code actions", "fa-ellipsis", "more"' in header
    assert 'createCodeToolButton("Download code"' not in header
    assert '"fa-sliders", "preferences"' not in header


def test_more_menu_owns_secondary_actions_and_conditional_revert():
    menu = scope("function openCodeMoreMenu", "function closeCodePreferencesPopover")
    assert '"Download edited code" : "Download"' in menu
    assert 'createCodeMoreMenuItem("Appearance", "fa-sliders"' in menu
    assert 'createCodeMoreMenuItem("Reset view", "fa-rotate-left"' in menu
    assert 'createCodeMoreMenuItem("Revert to original", "fa-clock-rotate-left"' in menu
    assert "if (state?.edited)" in menu
    assert 'menu.setAttribute("role", "menu")' in menu


def test_edit_mode_uses_an_exact_value_textarea_with_native_editing_attributes():
    viewport = scope("function createCodeViewport", "function renderCodeViewerSurface")
    assert 'document.createElement("textarea")' in viewport
    assert "editor.value = state.draftCode" in viewport
    assert "editor.spellcheck = false" in viewport
    assert 'editor.autocomplete = "off"' in viewport
    assert 'editor.autocapitalize = "off"' in viewport
    assert 'editor.setAttribute("autocorrect", "off")' in viewport
    assert 'editor.setAttribute("wrap", codePreferences.wordWrap ? "soft" : "off")' in viewport


def test_edit_header_switches_to_cancel_and_save_copy():
    header = scope("function renderCodeViewerHeader", "function closeCodeMoreMenu")
    assert 'createCodeToolButton("Cancel editing", "fa-xmark", "cancel-edit"' in header
    assert '{ showLabel: true, label: "Cancel" }' in header
    assert 'createCodeToolButton("Save edited copy", "fa-check", "save-copy"' in header
    assert '{ showLabel: true, label: "Save copy" }' in header


def test_save_copy_preserves_original_and_commits_only_the_draft():
    save = scope("function saveCodeEditing", "function revertCodeToOriginal")
    assert "state.workingCode = state.draftCode" in save
    assert "state.editing = false" in save
    assert "state.originalCode" not in save


def test_revert_restores_the_immutable_original():
    revert = scope("function revertCodeToOriginal", "function resetCodeView")
    assert "state.workingCode = state.originalCode" in revert
    assert "state.draftCode = state.originalCode" in revert
    assert "state.editing = false" in revert


def test_copy_and_download_use_the_current_saved_copy():
    current = scope("function currentCodeForBlock", "function triggerCodeDownload")
    download = scope("function triggerCodeDownload", "function resizeCodeEditor")
    header = scope("function renderCodeViewerHeader", "function closeCodeMoreMenu")
    assert "state.workingCode" in current
    assert "currentCodeForBlock(block)" in download
    assert "new Blob([rawCode]" in download
    assert "currentCodeForBlock(block)" in header


def test_unsaved_cancel_uses_a_veyro_confirmation_not_browser_alert():
    confirmation = scope("function openCodeDiscardConfirmation", "function cancelCodeEditing")
    cancel = scope("function cancelCodeEditing", "function saveCodeEditing")
    assert 'title.textContent = "Discard your changes?"' in confirmation
    assert 'createResponseDialogShell(null, "veyro-code-confirm-dialog"' in confirmation
    assert "alert(" not in confirmation
    assert "state.draftCode !== state.workingCode" in cancel
    assert "openCodeDiscardConfirmation(block, discard)" in cancel


def test_tab_and_shift_tab_editing_preserve_plain_text_indentation():
    handler = scope("function handleCodeEditorTab", "function createCodeViewport")
    assert 'if (event.key !== "Tab") return' in handler
    assert '" ".repeat(codePreferences.tabSize' in handler
    assert "event.shiftKey" in handler
    assert "editor.setRangeText" in handler
    assert 'editor.dispatchEvent(new Event("input"' in handler


def test_line_numbers_are_visual_only_and_do_not_touch_copy_payloads():
    renderer = scope("function renderCodeLineNumbers", "function applyCodePreferencesToBlock")
    assert 'number.setAttribute("aria-hidden", "true")' in renderer
    assert "number.textContent = String(index + 1)" in renderer
    assert "state.workingCode" in renderer
    number_style = STYLE.split(".veyro-code-line-number {", 1)[1].split("}", 1)[0]
    assert "user-select: none" in number_style


def test_lightweight_syntax_highlighting_is_dom_only_and_preserves_source_text():
    highlighter = scope("function appendCodeSyntaxToken", "function applyCodePreferencesToBlock")
    for token in ("keyword", "string", "number", "comment", "function", "type", "property"):
        assert f'"{token}"' in highlighter
        assert f".veyro-code-token-{token}" in STYLE
    assert "document.createTextNode" in highlighter
    assert "token.textContent = value" in highlighter
    assert "innerHTML" not in highlighter


def test_short_code_is_natural_height_and_long_code_scrolls_internally():
    premium = STYLE.split("/* Premium code workspace", 1)[1].split("/* Ask Veyro", 1)[0]
    pre = premium.split(".veyro-code-block pre {", 1)[1].split("}", 1)[0]
    assert "height: auto" in pre
    assert "max-height: min(460px, 62dvh)" in pre
    assert "overflow: auto" in pre
    assert "height: 100%" not in pre


def test_code_typography_uses_a_modern_windows_friendly_monospace_stack():
    premium = STYLE.split("/* Premium code workspace", 1)[1]
    typography = premium.split(".veyro-code-block pre,", 1)[1].split("}", 1)[0]
    for font in ("ui-monospace", "Cascadia Code", "Segoe UI Mono", "Roboto Mono", "Consolas"):
        assert font in typography
    assert "font-size: 14px" in typography
    assert "font-weight: 400" in typography
    assert "line-height: 1.6" in typography
    assert "letter-spacing: 0" in typography


def test_scrollbars_are_fixed_to_the_minimal_theme_following_design():
    premium = STYLE.split("/* Premium code workspace", 1)[1].split("/* Ask Veyro", 1)[0]
    assert "--veyro-code-scrollbar-size: 6px" in premium
    assert "--veyro-code-scrollbar-track: transparent" in premium
    assert "width: 6px" in premium
    assert "height: 6px" in premium
    appearance = scope("function openCodePreferencesPopover", "function closeCodeFullscreen")
    for removed in ("Scrollbar size", "Visibility", "Scrollbar appearance"):
        assert removed not in appearance


def test_appearance_popover_contains_only_three_selects_and_two_toggles():
    appearance = scope("function openCodePreferencesPopover", "function closeCodeFullscreen")
    assert appearance.count("createCodePreferenceSelect(") == 3
    assert appearance.count("createCodePreferenceToggle(") == 2
    for label in ("Font size", "Font", "Theme", "Line numbers", "Wrap long lines"):
        assert f'"{label}"' in appearance
    for removed in ("Line height", "Block density", "Tab width", "Show language bar", "Scrollbar size", "Monochrome"):
        assert removed not in appearance
    assert 'resetLabel.textContent = "Reset appearance"' in appearance


def test_appearance_uses_the_existing_accessible_custom_listbox():
    select_factory = scope("function createCodePreferenceSelect", "function createCodePreferenceGroup")
    listbox = scope("function openCodePreferenceListbox", "function createCodePreferenceSelect")
    assert 'document.createElement("select")' not in select_factory
    assert 'button.setAttribute("role", "combobox")' in select_factory
    assert 'listbox.setAttribute("role", "listbox")' in listbox
    assert 'row.setAttribute("role", "option")' in listbox
    for key in ("ArrowDown", "ArrowUp", "Home", "End", "Enter", "Escape", "Tab"):
        assert f'event.key === "{key}"' in listbox


def test_rewrite_is_preview_first_and_has_no_invented_fetch_path():
    rewrite = scope("function openCodeRewriteDialog", "function openCodeMoreMenu")
    assert 'new CustomEvent("veyro:code-rewrite-request"' in rewrite
    assert 'label.textContent = "Preview"' in rewrite
    assert 'replace.textContent = "Replace edited copy"' in rewrite
    assert "state.draftCode = rewritten" in rewrite
    assert "state.originalCode" in rewrite
    assert "fetch(" not in rewrite
    assert "AI rewrite is not connected in this local build" in rewrite


def test_fullscreen_reuses_the_same_edit_state_and_current_code():
    fullscreen = scope("function openCodeFullscreen", "function createCodeViewerBlock")
    assert "fullscreenBlock._veyroCodeState = codeState" in fullscreen
    assert "codeState.instances.add(fullscreenBlock)" in fullscreen
    assert "beginCodeEditing(fullscreenBlock)" in fullscreen
    assert "currentCodeForBlock(fullscreenBlock)" in fullscreen
    assert "triggerCodeDownload(fullscreenBlock)" in fullscreen
    assert "cancelCodeEditing(fullscreenBlock, performClose)" in fullscreen
    assert "window.scrollTo(scrollX, scrollY)" in fullscreen


def test_mobile_header_keeps_only_copy_and_more_visible():
    premium_mobile = STYLE.split("/* Premium code workspace", 1)[1].split("/* Ask Veyro", 1)[0].split("@media (max-width: 560px)", 1)[1]
    assert ".veyro-code-edit-button" in premium_mobile
    assert ".veyro-code-expand-button" in premium_mobile
    assert "display: none" in premium_mobile
    assert ".veyro-code-more-button" in premium_mobile
    assert "width: 40px" in premium_mobile
    menu = scope("function openCodeMoreMenu", "function closeCodePreferencesPopover")
    assert 'createCodeMoreMenuItem("Edit"' in menu
    assert 'createCodeMoreMenuItem("Expand"' in menu


def test_code_viewer_stays_inside_the_response_width():
    viewport = STYLE.split(".veyro-code-viewport {", 1)[1].split("}", 1)[0]
    block = STYLE.split(".veyro-code-block,", 1)[1].split("}", 1)[0]
    assert "min-width: 0" in viewport
    assert "max-width: 100%" in viewport
    assert "overflow: hidden" in viewport
    assert "min-width: 0" in block
    assert "overflow: hidden" in block


def test_download_extensions_and_safe_names_are_preserved():
    languages = scope("const CODE_LANGUAGE_DETAILS", "const CODE_LANGUAGE_ALIASES")
    for extension in ("py", "js", "ts", "html", "css", "json", "sh", "java", "cpp", "c", "cs", "php", "sql", "md", "yaml", "xml", "txt"):
        assert f'extension: "{extension}"' in languages
    builder = scope("function createCodeViewerBlock", "function isLikelySourceCode")
    assert "veyro-code${codeBlockSequence > 1" in builder
    assert "languageInfo.extension" in builder


def test_response_actions_remain_untouched_and_wired():
    for contract in (
        "copyMessageText(rawText, copyButton)",
        'submitAssistantFeedback(message, "good")',
        'submitAssistantFeedback(message, "bad")',
        "regenerateAssistantMessage(message)",
        "openSourcesDialog(message)",
        "openReportResponseDialog(message)",
    ):
        assert contract in SCRIPT


def test_show_more_and_native_selects_do_not_return():
    viewer = scope("const CODE_PREFERENCES_STORAGE_KEY", "function isLikelySourceCode")
    for removed in ("Show more", "Show less", "is-code-collapsed", "veyro-code-collapse-toggle", 'document.createElement("select")'):
        assert removed not in viewer


def test_code_viewer_has_no_execution_path():
    viewer = scope("const CODE_PREFERENCES_STORAGE_KEY", "function isLikelySourceCode")
    for forbidden in ("eval(", "new Function", "child_process", "subprocess", "shell=True"):
        assert forbidden not in viewer
