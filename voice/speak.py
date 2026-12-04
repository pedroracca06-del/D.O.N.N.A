"""NOVA's spoken voice: text-to-speech through Gemini.

Chosen 2026-12-02 (Pedro: "make it more human like"). The browser's built-in
speech sounds robotic, and OpenAI's /v1/audio/speech models retire on
2027-01-06, so NOVA reads its replies with Gemini's TTS model instead.

Read-only and side-effect free: text in, WAV bytes out. Nothing is stored.
Spend is bounded by a per-day character cap (America/New_York date) that is
separate from the text-AI budget in intelligence/budget.py. The key comes
from GEMINI_API_KEY and is never logged or returned.
"""
from __future__ import annotations

import base64
import io
import os
import re
import threading
import wave
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

_NY = ZoneInfo('America/New_York')
_API = 'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
DEFAULT_MODEL = 'gemini-3.8-flash-tts'
DEFAULT_VOICE = 'Charon'  # picked by Pedro 2026-12-02 from the sample set
MAX_CHARS = 1200
# How NOVA should sound. Gemini TTS reads any direction in the prompt partly or
# wholly out loud: a long one came back as 19.7 s of NOVA reciting its own
# instructions, and even a 7-word one added ~3-4 s of spoken direction to every
# reply (live probes, 2026-12-04). So the default is NO direction: the Charon
# voice speaks the text and nothing else. Opt in with NOVA_TTS_STYLE (a short
# direction ending in a colon); if the audio then runs far longer than the text
# can explain, the reply is regenerated once without it.
STYLE = ''
# Natural speech runs about 0.4 s per word. Audio far longer than the text can
# explain means the direction was spoken, so the reply is regenerated without it.
SECONDS_BASE, SECONDS_PER_WORD = 1.5, 0.45


class SpeechUnavailable(RuntimeError):
    """Gemini could not produce speech. ``code`` names the failure class only."""

    def __init__(self, message: str, code: str):
        super().__init__(message)
        self.code = code


_lock = threading.Lock()
_usage = {'date': '', 'chars': 0}


def is_configured() -> bool:
    return bool(os.getenv('GEMINI_API_KEY', ''))


def _daily_limit() -> int:
    try:
        return max(0, int(os.getenv('NOVA_TTS_DAILY_CHAR_LIMIT', '20000')))
    except ValueError:
        return 20000


def _reserve(chars: int) -> None:
    today = datetime.now(_NY).strftime('%Y-%m-%d')
    with _lock:
        if _usage['date'] != today:
            _usage['date'], _usage['chars'] = today, 0
        if _usage['chars'] + chars > _daily_limit():
            raise SpeechUnavailable("Today's voice limit has been reached.", 'BUDGET_EXCEEDED')
        _usage['chars'] += chars


def clean_for_speech(text: str) -> str:
    """Turn a chat reply into something that sounds right read aloud."""
    text = re.sub(r'https?://\S+', '', str(text or ''))
    text = re.sub(r'`+', '', text)
    text = re.sub(r'(?m)^\s*(#{1,6}|[-*•]|\d+[.)])\s+', '', text)
    text = text.replace('**', '').replace('__', '').replace('*', '')
    text = re.sub(r'\s+', ' ', text).strip()
    if len(text) <= MAX_CHARS:
        return text
    cut = text[:MAX_CHARS]
    end = max(cut.rfind('. '), cut.rfind('! '), cut.rfind('? '))
    return (cut[:end + 1] if end > MAX_CHARS // 2 else cut).strip()


def _as_wav(data: bytes, mime: str) -> bytes:
    """The API returns either a finished WAV or raw 16-bit PCM (audio/L16)."""
    if data[:4] == b'RIFF':
        return data
    match = re.search(r'rate=(\d+)', mime or '')
    rate = int(match.group(1)) if match else 24000
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(data)
    return buf.getvalue()


def synthesize(text: str) -> bytes:
    """Return WAV bytes for ``text`` in NOVA's voice, or raise SpeechUnavailable."""
    # Strip: a pasted key with a trailing space/newline makes an invalid HTTP header.
    key = os.getenv('GEMINI_API_KEY', '').strip()
    if not key:
        raise SpeechUnavailable('Voice replies need GEMINI_API_KEY on the server', 'PROVIDER_NOT_CONFIGURED')
    spoken = clean_for_speech(text)
    if not spoken:
        raise SpeechUnavailable('Nothing to say', 'EMPTY')
    _reserve(len(spoken))
    wav = _request_audio(key, _style() + spoken)
    if _style() and _spoke_the_direction(wav, spoken):
        print('[voice] the style direction was spoken aloud; retrying without it', flush=True)
        wav = _request_audio(key, spoken)
    return wav


def _style() -> str:
    raw = os.getenv('NOVA_TTS_STYLE')
    if raw is None:
        return STYLE
    raw = raw.strip()
    return raw + ' ' if raw else ''


def _audio_seconds(wav: bytes) -> float:
    try:
        with wave.open(io.BytesIO(wav), 'rb') as clip:
            return clip.getnframes() / float(clip.getframerate())
    except (wave.Error, EOFError, ZeroDivisionError):
        return 0.0


def _spoke_the_direction(wav: bytes, spoken: str) -> bool:
    return _audio_seconds(wav) > SECONDS_BASE + SECONDS_PER_WORD * len(spoken.split())


def _request_audio(key: str, prompt: str) -> bytes:
    model = os.getenv('NOVA_TTS_MODEL', DEFAULT_MODEL)
    voice = os.getenv('NOVA_TTS_VOICE', DEFAULT_VOICE)
    body = {
        'contents': [{'parts': [{'text': prompt}]}],
        'generationConfig': {
            'responseModalities': ['AUDIO'],
            'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': voice}}},
        },
    }
    try:
        response = requests.post(
            _API.format(model=model),
            headers={'x-goog-api-key': key, 'Content-Type': 'application/json'},
            json=body,
            timeout=30,
        )
    except requests.Timeout:
        raise SpeechUnavailable('Voice took too long', 'TIMEOUT') from None
    except requests.exceptions.InvalidHeader:
        print('[voice] tts request rejected locally: InvalidHeader (check GEMINI_API_KEY formatting)')
        raise SpeechUnavailable('Voice key is malformed on the server', 'CONFIG') from None
    except requests.RequestException as exc:
        print(f'[voice] tts request failed: {type(exc).__name__}')
        raise SpeechUnavailable('Voice service unreachable', 'NETWORK') from None

    if response.status_code != 200:
        code = {401: 'AUTH_FAILED', 403: 'AUTH_FAILED', 404: 'MODEL_NOT_FOUND',
                429: 'RATE_LIMITED'}.get(response.status_code, 'PROVIDER_ERROR')
        print(f'[voice] tts error status={response.status_code} code={code} model={model}', flush=True)
        raise SpeechUnavailable('Voice reply failed', code)
    try:
        part = response.json()['candidates'][0]['content']['parts'][0]['inlineData']
        audio = base64.b64decode(part['data'])
    except (KeyError, IndexError, TypeError, ValueError):
        print(f'[voice] tts malformed response model={model}', flush=True)
        raise SpeechUnavailable('Voice reply failed', 'MALFORMED_OUTPUT') from None
    if not audio:
        raise SpeechUnavailable('Voice reply failed', 'MALFORMED_OUTPUT')
    return _as_wav(audio, part.get('mimeType', ''))
