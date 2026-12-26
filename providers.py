"""Transcription audio via les API Mistral, OpenAI et Gemini.

Chaque fournisseur expose la même fonction :
    transcribe(wav_bytes, api_key, language) -> str
`language` vaut "auto", "fa" (persan) ou "fr" (français).
"""

from __future__ import annotations

import base64

import requests

TIMEOUT_SECONDS = 120


class TranscriptionError(RuntimeError):
    pass


def _check_response(response: requests.Response, provider: str) -> dict:
    if response.status_code != 200:
        raise TranscriptionError(
            f"{provider} : erreur HTTP {response.status_code} : {response.text[:400]}"
        )
    try:
        return response.json()
    except ValueError as exc:
        raise TranscriptionError(f"{provider} : réponse JSON invalide") from exc


def transcribe_mistral(wav: bytes, api_key: str, language: str) -> str:
    data = {"model": "voxtral-mini-latest"}
    if language != "auto":
        data["language"] = language
    response = requests.post(
        "https://api.mistral.ai/v1/audio/transcriptions",
        headers={"Authorization": f"Bearer {api_key}"},
        files={"file": ("dictee.wav", wav, "audio/wav")},
        data=data,
        timeout=TIMEOUT_SECONDS,
    )
    payload = _check_response(response, "Mistral")
    text = payload.get("text", "")
    if not text.strip():
        raise TranscriptionError("Mistral : aucune parole détectée")
    return text.strip()


def transcribe_openai(wav: bytes, api_key: str, language: str) -> str:
    data = {"model": "whisper-1", "response_format": "json"}
    if language != "auto":
        data["language"] = language
    response = requests.post(
        "https://api.openai.com/v1/audio/transcriptions",
        headers={"Authorization": f"Bearer {api_key}"},
        files={"file": ("dictee.wav", wav, "audio/wav")},
        data=data,
        timeout=TIMEOUT_SECONDS,
    )
    payload = _check_response(response, "OpenAI")
    text = payload.get("text", "")
    if not text.strip():
        raise TranscriptionError("OpenAI : aucune parole détectée")
    return text.strip()


_GEMINI_PROMPTS = {
    "auto": (
        "Transcris cet audio dans sa langue d'origine, sans traduire. "
        "Retourne uniquement le texte transcrit, sans commentaire."
    ),
    "fa": (
        "این صدا به زبان فارسی است. آن را دقیقاً به فارسی بنویس و فقط متن "
        "نوشتاری را برگردان، بدون توضیح."
    ),
    "fr": (
        "Cet audio est en français. Transcris-le exactement en français et "
        "retourne uniquement le texte, sans commentaire."
    ),
}


def transcribe_gemini(wav: bytes, api_key: str, language: str) -> str:
    prompt = _GEMINI_PROMPTS.get(language, _GEMINI_PROMPTS["auto"])
    body = {
        "contents": [
            {
                "parts": [
                    {
                        "inline_data": {
                            "mime_type": "audio/wav",
                            "data": base64.b64encode(wav).decode("ascii"),
                        }
                    },
                    {"text": prompt},
                ]
            }
        ]
    }
    response = requests.post(
        "https://generativelanguage.googleapis.com/v1beta/models/"
        "gemini-2.0-flash:generateContent",
        headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
        json=body,
        timeout=TIMEOUT_SECONDS,
    )
    payload = _check_response(response, "Gemini")
    try:
        parts = payload["candidates"][0]["content"]["parts"]
        text = "".join(part.get("text", "") for part in parts)
    except (KeyError, IndexError, TypeError) as exc:
        raise TranscriptionError(f"Gemini : réponse inattendue : {payload}") from exc
    if not text.strip():
        raise TranscriptionError("Gemini : aucune parole détectée")
    return text.strip()


TRANSCRIBERS = {
    "mistral": transcribe_mistral,
    "openai": transcribe_openai,
    "gemini": transcribe_gemini,
}


def transcribe(provider: str, wav: bytes, api_key: str, language: str) -> str:
    try:
        transcriber = TRANSCRIBERS[provider]
    except KeyError as exc:
        raise TranscriptionError(f"Fournisseur inconnu : {provider}") from exc
    if not api_key.strip():
        raise TranscriptionError(f"Aucune clé API configurée pour {provider}")
    return transcriber(wav, api_key.strip(), language)
