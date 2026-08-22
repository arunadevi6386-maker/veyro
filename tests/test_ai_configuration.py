import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from services import ai


ROOT = Path(__file__).resolve().parents[1]


def image_attachment(position, name):
    return SimpleNamespace(
        position=position,
        kind="image",
        display_name=name,
        image_base64=f"image-{position}",
        image_mime_type="image/jpeg",
    )


class AIConfigurationIsolationTests(unittest.TestCase):
    def test_model_ids_and_provider_selection_come_from_environment(self):
        environment = os.environ.copy()
        environment.update({
            "TEXT_PRIMARY_PROVIDER": "cloudflare",
            "TEXT_MODEL": "tenant/text-v9",
            "VISION_PRIMARY_PROVIDER": "cloudflare",
            "VISION_PRIMARY_MODEL": "tenant/vision-v11",
            "VISION_FALLBACK_PROVIDER": "nvidia",
            "VISION_FALLBACK_MODEL": "@cf/tenant/vision-fallback",
        })
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "import json; from services.ai import get_active_ai_config; "
                    "print(json.dumps(get_active_ai_config()))"
                ),
            ],
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
            check=True,
        )
        config = json.loads(result.stdout)
        self.assertEqual(config["text_model"], "tenant/text-v9")
        self.assertEqual(config["vision_primary_model"], "tenant/vision-v11")
        self.assertEqual(config["vision_fallback_model"], "@cf/tenant/vision-fallback")
        self.assertEqual(config["text_provider"], "cloudflare")
        self.assertEqual(config["vision_primary_provider"], "cloudflare")
        self.assertEqual(config["vision_fallback_provider"], "nvidia")

    def test_multi_image_batching_uses_declared_capabilities_not_model_name(self):
        attachments = [image_attachment(0, "one.jpg"), image_attachment(1, "two.jpg")]
        with patch.object(ai, "VISION_PRIMARY_CAPABILITIES", frozenset({"vision", "multi_image"})):
            with patch.object(ai, "VISION_FALLBACK_CAPABILITIES", frozenset({"vision", "multi_image"})):
                with patch("services.ai.complete_vision_batch", return_value="both images") as batch:
                    descriptions = ai.describe_images("compare", attachments)

        batch.assert_called_once()
        prompt, images = batch.call_args.args
        self.assertEqual(prompt, "compare")
        self.assertEqual([image["image_base64"] for image in images], ["image-0", "image-1"])
        self.assertEqual(descriptions, [{
            "positions": (0, 1),
            "display_name": "one.jpg, two.jpg",
            "text": "both images",
        }])

    def test_without_declared_multi_image_support_each_image_remains_ordered(self):
        attachments = [image_attachment(2, "two.jpg"), image_attachment(3, "three.jpg")]
        with patch.object(ai, "VISION_PRIMARY_CAPABILITIES", frozenset({"vision"})):
            with patch.object(ai, "VISION_FALLBACK_CAPABILITIES", frozenset({"vision"})):
                with patch(
                    "services.ai.complete_vision",
                    side_effect=["first final", "second final"],
                ) as single:
                    descriptions = ai.describe_images("compare", attachments)

        self.assertEqual(single.call_count, 2)
        self.assertEqual([item["positions"] for item in descriptions], [(2,), (3,)])
        self.assertEqual([item["text"] for item in descriptions], ["first final", "second final"])

    def test_routes_do_not_contain_provider_payloads_or_model_ids(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8").lower()
        self.assertNotIn("openrouter", source)
        self.assertNotIn("nvidia", source)
        self.assertNotIn("cloudflare", source)
        self.assertNotIn('"image_url"', source)
        self.assertIn("describe_images", source)
        self.assertIn("build_attachment_context", source)


if __name__ == "__main__":
    unittest.main()
