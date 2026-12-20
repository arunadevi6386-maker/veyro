import io
import unittest
import uuid
from unittest.mock import patch

from PIL import Image

from database import create_conversation, create_user, delete_user, get_user_by_email
from services.ai import (
    CLOUDFLARE_VISION_MODEL,
    MAX_UPLOAD_BYTES,
    MAX_VISION_DIM,
    VisionImageError,
    _cloudflare_vision_payload,
    _cloudflare_vision_reply,
    _openrouter_vision_request,
    _run_vision_provider,
    complete_text,
    complete_vision,
    prepare_vision_image,
)
from app import app


def jpeg_bytes(width, height, color=(30, 90, 180)):
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color=color).save(buf, format="JPEG", quality=90)
    return buf.getvalue()


class Day4VisionImageTests(unittest.TestCase):

    def test_valid_image_prepares_jpeg(self):
        prepared = prepare_vision_image(jpeg_bytes(400, 300), "image/jpeg")
        self.assertEqual(prepared["mime_type"], "image/jpeg")
        self.assertEqual(prepared["width"], 400)
        self.assertEqual(prepared["height"], 300)
        self.assertFalse(prepared["resized"])
        self.assertTrue(prepared["image_base64"])

    def test_invalid_image_type_rejected(self):
        with self.assertRaises(VisionImageError):
            prepare_vision_image(b"not-an-image", "text/plain")

    def test_invalid_image_bytes_rejected(self):
        with self.assertRaises(VisionImageError):
            prepare_vision_image(b"not-an-image", "image/jpeg")

    def test_oversized_image_rejected(self):
        with self.assertRaises(VisionImageError):
            prepare_vision_image(b"x" * (MAX_UPLOAD_BYTES + 1), "image/jpeg")

    def test_image_resize_and_aspect_ratio(self):
        prepared = prepare_vision_image(jpeg_bytes(2000, 1000), "image/jpeg")
        self.assertTrue(prepared["resized"])
        self.assertLessEqual(prepared["width"], MAX_VISION_DIM)
        self.assertLessEqual(prepared["height"], MAX_VISION_DIM)
        self.assertEqual(prepared["original_width"], 2000)
        self.assertEqual(prepared["original_height"], 1000)
        self.assertAlmostEqual(
            prepared["width"] / prepared["height"],
            2.0,
            places=2,
        )

    def test_png_screenshot_accepted(self):
        buf = io.BytesIO()
        Image.new("RGB", (800, 600), color=(20, 20, 20)).save(buf, format="PNG")
        prepared = prepare_vision_image(buf.getvalue(), "image/png")
        self.assertEqual(prepared["mime_type"], "image/jpeg")
        self.assertFalse(prepared["resized"])

    @patch("services.ai.nvidia_vision", return_value="nvidia-ok")
    @patch("services.ai.cloudflare_vision")
    def test_nvidia_success(self, mock_cf, mock_nv):
        self.assertEqual(complete_vision("what", "abc", "image/jpeg"), "nvidia-ok")
        mock_cf.assert_not_called()

    @patch("services.ai.cloudflare_vision", return_value="cf-ok")
    @patch("services.ai.nvidia_vision")
    def test_nvidia_timeout_falls_back_to_cloudflare(self, mock_nv, mock_cf):
        import requests

        mock_nv.side_effect = requests.exceptions.Timeout("nvidia timed out")
        with patch("services.ai._cloudflare_text_configured", return_value=True):
            self.assertEqual(complete_vision("what", "abc", "image/jpeg"), "cf-ok")
        mock_nv.assert_called_once()
        mock_cf.assert_called_once()

    @patch("services.ai.nvidia_vision", side_effect=RuntimeError("nvidia down"))
    @patch("services.ai.cloudflare_vision", return_value="cf-ok")
    def test_nvidia_failure_falls_back_to_cloudflare(self, mock_cf, mock_nv):
        with patch("services.ai._cloudflare_text_configured", return_value=True):
            self.assertEqual(complete_vision("what", "abc", "image/jpeg"), "cf-ok")
        mock_cf.assert_called_once()

    @patch("services.ai.nvidia_vision", side_effect=RuntimeError("nvidia down"))
    @patch("services.ai.cloudflare_vision", side_effect=RuntimeError("cf down"))
    def test_both_vision_providers_fail(self, mock_cf, mock_nv):
        with self.assertRaises(RuntimeError):
            complete_vision("what", "abc", "image/jpeg")

    def test_cloudflare_vision_request_uses_image_url(self):
        payload = _cloudflare_vision_payload(
            "what is this",
            "abc123",
            "image/jpeg",
    )

        self.assertEqual(payload["messages"][0]["role"], "system")
        self.assertIn("You are Veyro", payload["messages"][0]["content"])
        self.assertEqual(payload["messages"][1]["role"], "user")
        content = payload["messages"][1]["content"]
        types = [part["type"] for part in content]
        self.assertIn("text", types)
        self.assertIn("image_url", types)
        self.assertNotIn("image", types)
        image_part = next(part for part in content if part["type"] == "image_url")
        self.assertEqual(
            image_part["image_url"]["url"],
            "data:image/jpeg;base64,abc123",
        )
        self.assertNotIn("source", image_part)
        self.assertEqual(
            CLOUDFLARE_VISION_MODEL,
            "@cf/meta/llama-4-scout-17b-16e-instruct",
        )

    def test_cloudflare_vision_reply_parses_choices_and_response(self):
        self.assertEqual(
            _cloudflare_vision_reply({
                "result": {
                    "choices": [{"message": {"content": "Blue."}}],
                }
            }),
            "Blue.",
        )
        self.assertEqual(
            _cloudflare_vision_reply({"result": {"response": "legacy-ok"}}),
            "legacy-ok",
        )

    @patch("services.ai._openrouter_completion")
    def test_openrouter_vision_request_keeps_canonical_payload_and_disables_reasoning(self, mock_completion):
        mock_completion.return_value.choices = [
            type("C", (), {"message": type("M", (), {"content": "x = 5"})()})()
        ]
        images = [
            {"image_base64": "first", "mime_type": "image/jpeg"},
            {"image_base64": "second", "mime_type": "image/png"},
        ]

        self.assertEqual(
            _openrouter_vision_request("Solve this", images, "dots-studio/dots-3-note-preview:free"),
            "x = 5",
        )

        _, payload = mock_completion.call_args
        self.assertEqual(mock_completion.call_args.args[0], "vision")
        self.assertEqual(payload["model"], "dots-studio/dots-3-note-preview:free")
        self.assertEqual(payload["messages"][0]["role"], "system")
        self.assertIn("You are Veyro", payload["messages"][0]["content"])
        self.assertEqual(payload["extra_body"], {"reasoning": {"effort": "none"}})
        self.assertEqual(
            [part["image_url"]["url"] for part in payload["messages"][1]["content"] if part["type"] == "image_url"],
            ["data:image/jpeg;base64,first", "data:image/png;base64,second"],
        )

    @patch("services.ai.openrouter_vision_many", return_value="openrouter-ok")
    def test_vision_provider_dispatches_openrouter(self, mock_openrouter):
        images = [{"image_base64": "abc", "mime_type": "image/jpeg"}]

        self.assertEqual(
            _run_vision_provider("openrouter", "dots-studio/dots-3-note-preview:free", "what", images, "vision"),
            "openrouter-ok",
        )
        mock_openrouter.assert_called_once_with(
            "what", images, "dots-studio/dots-3-note-preview:free",
        )

    @patch("services.ai.openrouter_client.chat.completions.create")
    def test_normal_text_request_still_works(self, mock_create):
        mock_create.return_value.choices = [
            type("C", (), {"finish_reason": "stop", "message": type("M", (), {"content": "hello"})()})()
        ]
        reply = complete_text([{"role": "user", "content": "hi"}])
        self.assertEqual(reply, "hello")


class Day4AskImageRouteTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()
        suffix = uuid.uuid4().hex[:10]
        self.email = f"day4-{suffix}@example.com"
        create_user(f"day4{suffix}", self.email, "test-pass-123")
        self.user = get_user_by_email(self.email)
        self.conv = create_conversation(self.user["id"], "Day4 chat")

    def tearDown(self):
        delete_user(self.user["id"])

    def test_ask_requires_login_with_image(self):
        data = {
            "message": "what is this",
            "image": (io.BytesIO(jpeg_bytes(20, 20)), "dot.jpg"),
        }
        response = self.client.post("/ask", data=data)
        self.assertEqual(response.status_code, 401)

    @patch("app.describe_images", return_value=[{
        "positions": (0,), "display_name": "photo.jpg", "text": "seen",
    }])
    def test_valid_image_upload_route(self, _mock_vision):
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.user["id"]
            sess["role"] = "user"
            sess["conversation_id"] = self.conv

        data = {
            "message": "what is this",
            "image": (io.BytesIO(jpeg_bytes(80, 60)), "photo.jpg"),
        }
        response = self.client.post("/ask", data=data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json().get("reply"), "seen")

    def test_invalid_image_upload_route(self):
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.user["id"]
            sess["role"] = "user"
            sess["conversation_id"] = self.conv

        data = {
            "message": "what is this",
            "image": (io.BytesIO(b"hello"), "file.txt"),
        }
        response = self.client.post("/ask", data=data)
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.get_json())

    @patch("app.complete_text", return_value="ok")
    def test_text_path_unchanged(self, _mock_text):
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.user["id"]
            sess["role"] = "user"
            sess["conversation_id"] = self.conv

        response = self.client.post("/ask", data={"message": "hello"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json().get("reply"), "ok")


if __name__ == "__main__":
    unittest.main()
