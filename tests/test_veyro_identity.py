import unittest
import uuid

from database import create_conversation, create_user, delete_user, get_user_by_email
from app import SYSTEM_PROMPT, build_chat_messages


class VeyroIdentityTests(unittest.TestCase):

    def test_system_prompt_identity_is_veyro(self):
        content = SYSTEM_PROMPT["content"]
        self.assertEqual(SYSTEM_PROMPT["role"], "system")
        self.assertIn("You are Veyro, an advanced AI assistant.", content)
        self.assertIn("Your name is Veyro.", content)
        self.assertIn('If asked "Who are you?", reply: "I am Veyro."', content)
        self.assertIn("Always remain Veyro.", content)
        self.assertNotIn("VEeyro", content)
        self.assertNotIn("Immuuee", content)

    def test_build_chat_messages_uses_veyro_system_prompt(self):
        suffix = uuid.uuid4().hex[:10]
        email = f"veyro-{suffix}@example.com"
        create_user(f"veyro{suffix}", email, "test-pass-123")
        user = get_user_by_email(email)
        conv = create_conversation(user["id"], "Identity check")
        try:
            messages = build_chat_messages(conv)
            self.assertGreaterEqual(len(messages), 1)
            self.assertEqual(messages[0]["role"], "system")
            system = messages[0]["content"]
            self.assertIn("Your name is Veyro.", system)
            self.assertNotIn("VEeyro", system)
            self.assertNotIn("Immuuee", system)
            self.assertIs(messages[0]["content"], SYSTEM_PROMPT["content"])
        finally:
            delete_user(user["id"])


if __name__ == "__main__":
    unittest.main()
