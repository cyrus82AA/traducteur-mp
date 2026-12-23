import base64
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

import traducteur_mp3 as app


class FakeResponse:
    def __init__(self, data):
        self.data = data

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return json.dumps(self.data).encode("utf-8")


def api_response(text):
    return {"choices": [{"message": {"content": text}}]}


class TraducteurMp3Tests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.audio_path = Path(self.temp_dir.name) / "exemple.mp3"
        self.audio_path.write_bytes(b"audio-test")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_payload_contient_audio_et_instruction_sans_transcription(self):
        payload = app.build_payload("YXVkaW8=", "anglais", "français")
        content = payload["messages"][0]["content"]
        self.assertEqual(
            content[0],
            {"type": "input_audio", "input_audio": "YXVkaW8="},
        )
        self.assertIn("anglais", content[1]["text"])
        self.assertIn("français", content[1]["text"])
        self.assertIn("sans transcription originale", content[1]["text"])

    def test_extract_translation_depuis_chaine(self):
        self.assertEqual(
            app.extract_translation(api_response("  Bonjour le monde  ")),
            "Bonjour le monde",
        )

    def test_extract_translation_depuis_parties(self):
        response = {
            "choices": [
                {
                    "message": {
                        "content": [
                            {"type": "text", "text": "Bonjour"},
                            {"type": "text", "text": "le monde"},
                        ]
                    }
                }
            ]
        }
        self.assertEqual(app.extract_translation(response), "Bonjour\nle monde")

    def test_translate_audio_file_envoie_la_requete_correcte(self):
        response = FakeResponse(api_response("Bonjour le monde"))
        with patch.object(app, "urlopen", return_value=response) as mocked_urlopen:
            result = app.translate_audio_file(
                self.audio_path,
                "cle-test",
                "anglais",
            )
        self.assertEqual(result, "Bonjour le monde")
        request = mocked_urlopen.call_args.args[0]
        self.assertEqual(request.full_url, app.API_URL)
        self.assertEqual(request.get_header("Authorization"), "Bearer cle-test")
        payload = json.loads(request.data.decode("utf-8"))
        audio_part = payload["messages"][0]["content"][0]
        self.assertEqual(
            audio_part["input_audio"],
            base64.b64encode(b"audio-test").decode("ascii"),
        )

    def test_cle_api_obligatoire(self):
        with self.assertRaises(app.TranslationError):
            app.translate_audio_file(self.audio_path, "")

    def test_seul_mp3_est_accepte(self):
        wav_path = Path(self.temp_dir.name) / "exemple.wav"
        wav_path.write_bytes(b"audio")
        with self.assertRaises(app.TranslationError):
            app.translate_audio_file(wav_path, "cle-test")

    def test_erreur_http_est_lisible(self):
        error = HTTPError(
            app.API_URL,
            401,
            "Unauthorized",
            None,
            io.BytesIO('{"detail":"Clé invalide"}'.encode("utf-8")),
        )
        with patch.object(app, "urlopen", side_effect=error):
            with self.assertRaises(app.TranslationError) as context:
                app.translate_audio_file(self.audio_path, "mauvaise-cle")
        self.assertIn("Clé invalide", str(context.exception))

    def test_enregistrement_utf8(self):
        output_path = Path(self.temp_dir.name) / "traduction.txt"
        app.save_translation("Bonjour à tous", output_path)
        self.assertEqual(
            output_path.read_text(encoding="utf-8"),
            "Bonjour à tous",
        )


if __name__ == "__main__":
    unittest.main()
