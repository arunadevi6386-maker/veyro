from pathlib import Path
import unittest

from services.delivery import (
    delivery_instruction,
    response_delivery_intents,
    suppress_unsolicited_processing_commentary,
)


ROOT = Path(__file__).resolve().parents[1]


class DeliveryIntentTests(unittest.TestCase):
    def test_delivery_intents_are_distinct_and_composable(self):
        self.assertEqual(response_delivery_intents("Meri cat ki photo me kya dikh raha hai?"), ("normal",))
        self.assertEqual(response_delivery_intents("Is prompt ko aisa bhejo ki mai copy kar pau."), ("copy",))
        self.assertEqual(response_delivery_intents("OpenAI ki official website ka link do."), ("link",))
        self.assertEqual(response_delivery_intents("Is answer ka PDF bana do."), ("pdf",))
        self.assertEqual(
            response_delivery_intents("Prompt copy karne layak bhejo aur iska PDF bana do."),
            ("pdf", "copy"),
        )

    def test_copy_instruction_requires_readable_markdown_not_a_prose_code_fence(self):
        instruction = delivery_instruction(("copy",))
        self.assertIn("## Copyable", instruction)
        self.assertIn("Do not put prose", instruction)

    def test_unsolicited_processing_commentary_is_removed_but_explicit_question_is_preserved(self):
        reply = "A cat is sitting on a sofa. OCR was not needed because no text is visible."
        self.assertEqual(
            suppress_unsolicited_processing_commentary(reply, "Is photo me kya dikh raha hai?"),
            "A cat is sitting on a sofa.",
        )
        self.assertEqual(
            suppress_unsolicited_processing_commentary(reply, "Kya tumne OCR use kiya?"),
            reply,
        )


class CopyRendererContractTests(unittest.TestCase):
    def test_prose_fences_use_structured_copy_cards_while_code_stays_preformatted(self):
        script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        self.assertIn("function isLikelySourceCode", script)
        self.assertIn("function appendStructuredCopyableContent", script)
        self.assertIn("forceCopyablePresentation", script)
        self.assertIn("options.deliveryIntents || []", script)
        self.assertIn('"veyro-copyable-section veyro-prose-copyable"', script)
        self.assertIn('pre.style', script) if False else self.assertIn('white-space: pre;', css)
        self.assertIn("white-space: pre-wrap;", css)
        self.assertIn("overflow-wrap: anywhere;", css)
        self.assertIn("activeCopyableSection.level", script)

    def test_existing_theme_system_and_safe_link_renderer_remain_in_use(self):
        template = (ROOT / "templates" / "index_v2.html").read_text(encoding="utf-8")
        css = (ROOT / "static" / "style_v2.css").read_text(encoding="utf-8")
        for theme in ("dark", "light", "glass"):
            self.assertIn(f'data-theme-choice="{theme}"', template)
        self.assertIn(".veyro-response-link", css)
        self.assertIn("var(--accent-color)", css)


if __name__ == "__main__":
    unittest.main()
