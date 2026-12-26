import base64
import unittest
from unittest.mock import MagicMock, patch

import providers
from providers import TranscriptionError, transcribe


def fake_response(status=200, payload=None, text=""):
    response = MagicMock()
    response.status_code = status
    response.json.return_value = payload if payload is not None else {}
    response.text = text
    return response


WAN = b"RIFF$formattypefactedata"  # faux contenu, seul l'appel compte


class MistralTest(unittest.TestCase):
    @patch("providers.requests.post")
    def test_transcription_success(self, post):
        post.return_value = fake_response(payload={"text": "سلام دنیا"})
        text = transcribe("mistral", WAN, "cle-test", "fa")
        self.assertEqual(text, "سلام دنیا")
        args, kwargs = post.call_args
        self.assertEqual(args[0], "https://api.mistral.ai/v1/audio/transcriptions")
        self.assertEqual(
            kwargs["headers"]["Authorization"], "Bearer cle-test"
        )
        self.assertEqual(kwargs["data"]["model"], "voxtral-mini-latest")
        self.assertEqual(kwargs["data"]["language"], "fa")
        self.assertEqual(kwargs["files"]["file"][1], WAN)

    @patch("providers.requests.post")
    def test_auto_language_omitted(self, post):
        post.return_value = fake_response(payload={"text": "bonjour"})
        transcribe("mistral", WAN, "cle", "auto")
        self.assertNotIn("language", post.call_args.kwargs["data"])

    @patch("providers.requests.post")
    def test_http_error(self, post):
        post.return_value = fake_response(status=401, text="unauthorized")
        with self.assertRaises(TranscriptionError) as ctx:
            transcribe("mistral", WAN, "mauvaise-cle", "auto")
        self.assertIn("401", str(ctx.exception))

    @patch("providers.requests.post")
    def test_empty_transcript(self, post):
        post.return_value = fake_response(payload={"text": "   "})
        with self.assertRaises(TranscriptionError):
            transcribe("mistral", WAN, "cle", "auto")


class OpenAITest(unittest.TestCase):
    @patch("providers.requests.post")
    def test_transcription_success(self, post):
        post.return_value = fake_response(payload={"text": "hello"})
        text = transcribe("openai", WAN, "sk-test", "fr")
        self.assertEqual(text, "hello")
        args, kwargs = post.call_args
        self.assertEqual(args[0], "https://api.openai.com/v1/audio/transcriptions")
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer sk-test")
        self.assertEqual(kwargs["data"]["model"], "whisper-1")
        self.assertEqual(kwargs["data"]["language"], "fr")


class GeminiTest(unittest.TestCase):
    @patch("providers.requests.post")
    def test_transcription_success(self, post):
        post.return_value = fake_response(
            payload={
                "candidates": [
                    {"content": {"parts": [{"text": "محمد "}, {"text": "امینی"}]}}
                ]
            }
        )
        text = transcribe("gemini", WAN, "cle-gemini", "fa")
        self.assertEqual(text, "محمد امینی")
        args, kwargs = post.call_args
        self.assertIn("generateContent", args[0])
        self.assertEqual(kwargs["headers"]["x-goog-api-key"], "cle-gemini")
        parts = kwargs["json"]["contents"][0]["parts"]
        audio = parts[0]["inline_data"]
        self.assertEqual(audio["mime_type"], "audio/wav")
        self.assertEqual(base64.b64decode(audio["data"]), WAN)
        self.assertIn("فارسی", parts[1]["text"])

    @patch("providers.requests.post")
    def test_unexpected_payload(self, post):
        post.return_value = fake_response(payload={"error": "bad"})
        with self.assertRaises(TranscriptionError):
            transcribe("gemini", WAN, "cle", "auto")


class DispatchTest(unittest.TestCase):
    def test_unknown_provider(self):
        with self.assertRaises(TranscriptionError):
            transcribe("inconnu", WAN, "cle", "auto")

    def test_missing_key(self):
        with self.assertRaises(TranscriptionError):
            transcribe("mistral", WAN, "  ", "auto")

    def test_all_providers_registered(self):
        self.assertEqual(
            set(providers.TRANSCRIBERS), {"mistral", "openai", "gemini"}
        )


if __name__ == "__main__":
    unittest.main()
