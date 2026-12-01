"""In-memory OpenAI speech-to-text client."""

from __future__ import annotations

import os

import requests


def transcribe(audio_bytes: bytes, filename: str, mime: str) -> str:
    """Return a Whisper transcript without persisting the recording."""
    key = os.getenv('OPENAI_API_KEY', '')
    if not key:
        raise RuntimeError('OPENAI_API_KEY is not configured')

    response = requests.post(
        'https://api.openai.com/v1/audio/transcriptions',
        headers={'Authorization': f'Bearer {key}'},
        data={'model': os.getenv('NOVA_STT_MODEL', 'whisper-1')},
        files={'file': (filename, audio_bytes, mime)},
        timeout=30,
    )
    response.raise_for_status()
    text = response.json().get('text')
    if not isinstance(text, str):
        raise RuntimeError('Transcription provider returned no text')
    return text.strip()

