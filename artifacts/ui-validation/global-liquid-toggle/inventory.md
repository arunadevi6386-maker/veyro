# Pre-implementation switch inventory

The audit covered the Flask templates, dynamically generated controls in the workspace and admin console, Automation, authentication and consent pages, and the legacy templates and static assets.

| Surface | Existing switch | State source |
| --- | --- | --- |
| General Settings | Send with Enter | Account preference `send_with_enter` |
| General Settings | Confirm before deleting chats | Account preference `confirm_chat_delete` |
| General Settings | Auto-scroll to latest response | Account preference `auto_scroll_latest` |
| Typewriter Settings | Typewriter | Device-local preference |
| Typewriter Settings | Warm Spotlight | Device-local preference |
| Typewriter Settings | Sound | Device-local preference |
| Typewriter Settings | Haptics | Device-local preference and vibration capability |
| Keyboard Shortcuts Settings | Keyboard Shortcuts | Existing account keyboard-shortcuts preference |
| Code Appearance dialog | Line numbers | Device-local code appearance preference |
| Code Appearance dialog | Wrap long lines | Device-local code appearance preference |
| Response controls | Think | Account preference `think_enabled` |
| Response controls | Deep Research | Account preference `deep_research_enabled` |

**12 eligible switch definitions.** The Code Appearance definitions are shared by all entry points to that dialog.

Reviewed controls outside the inventory include the Fast/Normal/Smart range, theme and appearance selectors, Visible/Hidden and Normal/Compact layout controls, voice profile and fallback selectors, and other segmented choices. Terms and consent inputs, row selection, interactive response choices, Markdown checklists, the narration script checkbox, and boolean fields staged behind the admin Save setting action are ordinary checkboxes. Reminder Enable/Disable, admin model routing, voice mute, theme, password visibility, and sidebar controls are existing action buttons.
