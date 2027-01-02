import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from modules import ai_engine


class SuggestionTests(unittest.TestCase):
    def setUp(self):
        self.client = Mock()
        self.create = self.client.chat.completions.create
        client = patch.object(ai_engine, "_create_client", return_value=(self.client, "test"))
        self.create_client = client.start()
        self.addCleanup(client.stop)

    def suggest(self, text="Example message"):
        return ai_engine.generate_suggestion(text, "teams", {})

    def respond(self, content):
        message = SimpleNamespace(content=content, reasoning_content="not a final answer")
        self.create.return_value = SimpleNamespace(choices=[SimpleNamespace(message=message)])

    def test_only_final_text_is_returned(self):
        self.respond("Thanks for the update.")
        self.assertEqual(self.suggest(), "Thanks for the update.")

    def test_no_final_text_is_an_error_even_with_reasoning(self):
        for content in (None, "", "   "):
            with self.subTest(content=content):
                self.respond(content)
                with self.assertRaisesRegex(ai_engine.SuggestionError, "empty response"):
                    self.suggest()

    def test_missing_choices_is_an_error(self):
        self.create.return_value = SimpleNamespace(choices=[])
        with self.assertRaisesRegex(ai_engine.SuggestionError, "empty response"):
            self.suggest()

    def test_empty_context_skips_client_creation(self):
        with self.assertRaisesRegex(ai_engine.SuggestionError, "No context"):
            self.suggest("   ")
        self.create_client.assert_not_called()

    def test_configuration_failure_is_not_a_suggestion(self):
        self.create_client.side_effect = ai_engine.SuggestionError("Missing configuration")
        with self.assertRaisesRegex(ai_engine.SuggestionError, "Missing configuration"):
            self.suggest()

    def test_provider_error_details_stay_out_of_the_panel(self):
        self.create.side_effect = RuntimeError("private provider details")
        with self.assertRaisesRegex(ai_engine.SuggestionError, "AI call failed") as raised:
            self.suggest()
        self.assertNotIn("private provider details", str(raised.exception))

    def test_rate_limit_is_not_a_suggestion(self):
        self.create.side_effect = Exception("HTTP 429")
        with self.assertRaisesRegex(ai_engine.SuggestionError, "Rate limit"):
            self.suggest()


if __name__ == "__main__":
    unittest.main()
