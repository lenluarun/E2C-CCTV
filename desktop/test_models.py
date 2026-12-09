import os
import unittest
from unittest.mock import patch

from models import describe, pull_model


class ModelTests(unittest.TestCase):
    @patch("models.post")
    def test_local_diagnostics(self, post):
        post.return_value = {"response": "Preview healthy"}
        self.assertEqual(describe("Ollama", "llama3.2:1b", {"preview_fps": 25}), "Preview healthy")
        self.assertIn("preview_fps", post.call_args.args[1]["prompt"])
        post.return_value = {"status": "success"}
        self.assertEqual(pull_model("gemma3:1b"), "success")

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test"})
    @patch("models.post")
    def test_cloud_diagnostics(self, post):
        post.return_value = {"choices": [{"message": {"content": "Decoder is idle"}}]}
        self.assertEqual(describe("OpenAI", "gpt-4o-mini", {"queue_depth": 0}), "Decoder is idle")
        self.assertEqual(post.call_args.args[1]["model"], "gpt-4o-mini")
