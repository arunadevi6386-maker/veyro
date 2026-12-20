def test_smart_title_poll_updates_the_correct_sidebar_row(ui, browser_owner):
    from database import create_conversation, save_message, update_conversation_title

    page, _client, errors = ui
    conversation_id = create_conversation(browser_owner)
    save_message(conversation_id, "user", "Plan a secure Flask login")
    save_message(conversation_id, "assistant", "Use secure sessions and CSRF tokens.")
    page.reload(wait_until="domcontentloaded")
    row = page.locator(f'.recent-chat[data-chat-id="{conversation_id}"]')
    row.wait_for(state="visible")
    assert row.locator(".recent-chat-title").inner_text() == "New Chat"

    update_conversation_title(conversation_id, "Secure Flask Authentication", browser_owner)
    assert page.evaluate(
        "([id]) => window.VeyroSmartTitles.track(id, true)", [conversation_id]
    ) is True
    page.wait_for_function(
        "([id]) => document.querySelector(`.recent-chat[data-chat-id=\"${id}\"] .recent-chat-title`)?.textContent === 'Secure Flask Authentication'",
        arg=[conversation_id],
    )
    assert not errors
