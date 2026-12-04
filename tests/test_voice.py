from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from fastapi.testclient import TestClient

import main
from ui.pages.nova_ai import NOVA_AI_HTML
from ui.scripts import DASHBOARD_SCRIPT
from ui.styles import DASHBOARD_CSS


def _command_response(intent, data):
    response = Mock()
    response.success = True
    response.structured_data = {'intent': intent, 'data': data}
    response.error_code = None
    response.user_message = ''
    return response


def test_transcribe_posts_audio_to_openai(monkeypatch):
    from voice.transcribe import transcribe

    monkeypatch.setenv('OPENAI_API_KEY', 'test-key')
    monkeypatch.setenv('NOVA_STT_MODEL', 'whisper-test')
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {'text': '  What matters now?  '}

    with patch('voice.transcribe.requests.post', return_value=response) as post:
        assert transcribe(b'webm audio', 'question.webm', 'audio/webm') == 'What matters now?'

    args, kwargs = post.call_args
    assert args == ('https://api.openai.com/v1/audio/transcriptions',)
    assert kwargs['timeout'] == 30
    assert kwargs['data'] == {'model': 'whisper-test'}
    assert kwargs['files']['file'] == ('question.webm', b'webm audio', 'audio/webm')
    assert kwargs['headers']['Authorization'] == 'Bearer test-key'


def test_transcribe_defaults_to_whisper_one(monkeypatch):
    from voice.transcribe import transcribe

    monkeypatch.setenv('OPENAI_API_KEY', 'test-key')
    monkeypatch.delenv('NOVA_STT_MODEL', raising=False)
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {'text': 'hello'}
    with patch('voice.transcribe.requests.post', return_value=response) as post:
        transcribe(b'audio', 'voice.webm', 'audio/webm')
    assert post.call_args.kwargs['data'] == {'model': 'whisper-1'}


def test_transcribe_route_requires_server_key(monkeypatch):
    monkeypatch.delenv('OPENAI_API_KEY', raising=False)
    response = TestClient(main.app).post(
        '/assistant/transcribe', files={'audio': ('voice.webm', b'audio', 'audio/webm')}
    )
    assert response.status_code == 503
    assert response.json() == {'error': 'Voice needs OPENAI_API_KEY on the server'}


def test_transcribe_route_returns_transcript(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'test-key')
    with patch.object(main, 'transcribe', return_value='What matters now?'):
        response = TestClient(main.app).post(
            '/assistant/transcribe', files={'audio': ('voice.webm', b'audio', 'audio/webm')}
        )
    assert response.status_code == 200
    assert response.json() == {'text': 'What matters now?'}


def test_transcribe_route_rejects_missing_and_empty_audio(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'test-key')
    client = TestClient(main.app)

    missing = client.post('/assistant/transcribe')
    empty = client.post(
        '/assistant/transcribe', files={'audio': ('voice.webm', b'', 'audio/webm')}
    )

    assert missing.status_code == 400
    assert empty.status_code == 400


def test_transcribe_route_rejects_audio_over_ten_megabytes(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'test-key')
    response = TestClient(main.app).post(
        '/assistant/transcribe',
        files={'audio': ('voice.webm', b'x' * (10 * 1024 * 1024 + 1), 'audio/webm')},
    )
    assert response.status_code == 413


def test_transcribe_route_rejects_non_audio_upload(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'test-key')
    response = TestClient(main.app).post(
        '/assistant/transcribe', files={'audio': ('payload.txt', b'not audio', 'text/plain')}
    )
    assert response.status_code == 400


def test_transcribe_route_returns_sanitized_provider_error(monkeypatch):
    secret = 'test-secret-that-must-not-leak'
    monkeypatch.setenv('OPENAI_API_KEY', secret)
    with patch.object(main, 'transcribe', side_effect=RuntimeError(secret)):
        response = TestClient(main.app).post(
            '/assistant/transcribe', files={'audio': ('voice.webm', b'audio', 'audio/webm')}
        )

    assert response.status_code == 502
    assert response.json() == {'error': 'Voice transcription failed'}
    assert secret not in response.text


def test_check_env_reports_openai_stt_configuration(monkeypatch):
    client = TestClient(main.app)
    monkeypatch.delenv('OPENAI_API_KEY', raising=False)
    assert client.get('/check-env').json()['openai_stt_configured'] is False
    monkeypatch.setenv('OPENAI_API_KEY', 'test-key')
    assert client.get('/check-env').json()['openai_stt_configured'] is True


def test_global_voice_hud_replaces_page_scoped_packet_f_controls():
    from ui.html import DASHBOARD_HTML

    for marker in (
        'voiceMic', 'voiceHud', 'voiceWaveform', 'voiceElapsed', 'voiceState',
        'voiceTranscript', 'voiceReadAloud', 'voiceConfirm', 'voiceCancel',
    ):
        assert marker in DASHBOARD_HTML
    for removed in ('niMic', 'niAutoSend', 'niVoiceMeter'):
        assert removed not in NOVA_AI_HTML
    for marker in (
        'navigator.mediaDevices.getUserMedia', 'MediaRecorder',
        "fetch('/assistant/transcribe'", "fetch('/assistant/command'",
        'window.speechSynthesis', 'localStorage', 'prefers-reduced-motion',
        'fillRect', '60000', 'Ctrl+Shift+Space',
    ):
        assert marker in DASHBOARD_SCRIPT
    assert '.voice-hud' in DASHBOARD_CSS
    assert '.voice-waveform' in DASHBOARD_CSS
    assert '.voice-switch' in DASHBOARD_CSS


def test_command_route_requires_nonempty_text():
    client = TestClient(main.app)
    assert client.post('/assistant/command', json={}).status_code == 400
    assert client.post('/assistant/command', json={'text': '   '}).status_code == 400
    assert client.post(
        '/assistant/command', content=b'{', headers={'Content-Type': 'application/json'}
    ).status_code == 400


@pytest.mark.parametrize(
    ('intent', 'data'),
    [
        ('log_trade', {
            'instrument': 'NQ', 'direction': 'LONG', 'entry': 21500.0,
            'exit': 21540.0, 'size': 2.0, 'trade_date': '2026-11-30',
            'entry_time': '09:42', 'exit_time': '10:05',
            'realized_pnl': 400.0, 'outcome': 'WIN', 'setup': 'ORB',
            'notes': 'Held through the first pullback.',
        }),
        ('add_reflection', {
            'period': 'WEEKLY', 'date': '2026-11-30', 'rating': 8.0,
            'title': 'Weekly review', 'summary': 'Stayed selective.',
            'went_well': 'Waited for confirmation.', 'lessons': '',
            'improvement': 'Reduce early exits.',
        }),
        ('add_premarket_plan', {
            'date': '2026-12-01', 'bias': 'NEUTRAL', 'events': '10:00 ISM',
            'levels': 'PDH 21620', 'game_plan': 'Wait for acceptance.',
            'invalidation': 'Sustained trade below PDL.', 'risk_limit': '$200',
            'account': 'APEX 50K', 'book': 'LIVE',
        }),
        ('navigate', {'page': 'journal', 'journal_tab': 'reflections'}),
        ('journal_filter', {'book': 'PAPER', 'period': 'month'}),
        ('ask', {'message': 'What matters into the open?'}),
        ('refuse_order', {}),
    ],
)
def test_command_route_returns_each_validated_intent(intent, data):
    with patch('voice.command.request_intelligence', return_value=_command_response(intent, data)):
        response = TestClient(main.app).post('/assistant/command', json={'text': 'spoken request'})
    assert response.status_code == 200
    assert response.json() == {'intent': intent, 'data': data}


def test_command_route_rejects_model_output_outside_strict_schema():
    malformed = _command_response('navigate', {'page': 'broker', 'journal_tab': ''})
    with patch('voice.command.request_intelligence', return_value=malformed):
        response = TestClient(main.app).post('/assistant/command', json={'text': 'go to broker'})
    assert response.status_code == 502
    assert response.json() == {'error': 'NOVA could not understand that command'}


def test_command_route_reports_gateway_malformed_output_as_schema_error():
    malformed = Mock(success=False, structured_data=None, error_code='MALFORMED_OUTPUT', user_message='AI request failed.')
    with patch('voice.command.request_intelligence', return_value=malformed):
        response = TestClient(main.app).post('/assistant/command', json={'text': 'log it'})
    assert response.status_code == 502
    assert response.json() == {'error': 'NOVA could not understand that command'}


def test_command_parse_never_writes_journal_state():
    parsed = _command_response('log_trade', {
        'instrument': 'NQ', 'direction': 'LONG', 'entry': 21500.0,
        'exit': 21540.0, 'size': 2.0, 'trade_date': '2026-11-30',
        'entry_time': '', 'exit_time': '', 'realized_pnl': 400.0,
        'outcome': 'WIN', 'setup': 'ORB', 'notes': '',
    })
    with patch('voice.command.request_intelligence', return_value=parsed), \
         patch.object(main, 'save_journal', side_effect=AssertionError('parse wrote journal')), \
         patch.object(main, 'save_journal_workspace', side_effect=AssertionError('parse wrote workspace')):
        response = TestClient(main.app).post('/assistant/command', json={'text': 'log my NQ trade'})
    assert response.status_code == 200
    assert response.json()['intent'] == 'log_trade'


def test_transcribe_then_command_chain_is_mocked_end_to_end(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'test-key')
    parsed = _command_response('refuse_order', {})
    client = TestClient(main.app)
    with patch.object(main, 'transcribe', return_value='Buy two NQ contracts'), \
         patch('voice.command.request_intelligence', return_value=parsed):
        transcript = client.post(
            '/assistant/transcribe', files={'audio': ('voice.webm', b'audio', 'audio/webm')}
        )
        command = client.post('/assistant/command', json={'text': transcript.json()['text']})
    assert transcript.json() == {'text': 'Buy two NQ contracts'}
    assert command.json() == {'intent': 'refuse_order', 'data': {}}


def test_command_parser_has_no_broker_or_execution_dependency():
    import ast

    source = (Path(__file__).parents[1] / 'voice' / 'command.py').read_text(encoding='utf-8')
    tree = ast.parse(source)
    imports = {
        alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names
    } | {
        node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module
    }
    assert not any(
        name.startswith(('services.execution', 'services.broker', 'ibkr', 'broker'))
        for name in imports
    )


def test_understanding_stage_has_no_journal_write_fetch():
    start = DASHBOARD_SCRIPT.index('async function _voiceUnderstand')
    end = DASHBOARD_SCRIPT.index('async function _voiceTranscribeRecording', start)
    understanding = DASHBOARD_SCRIPT[start:end]
    assert '/journal/add' not in understanding
    assert '/journal/workspace/' not in understanding
    assert "fetch('/assistant/command'" in understanding
    assert "route = '/journal/add'" in DASHBOARD_SCRIPT
    assert "route = '/journal/workspace/reflections'" in DASHBOARD_SCRIPT
    assert "route = '/journal/workspace/plans'" in DASHBOARD_SCRIPT


def test_voice_trade_confirmation_marks_only_nonempty_date_explicit():
    start = DASHBOARD_SCRIPT.index('async function voiceConfirmAction()')
    end = DASHBOARD_SCRIPT.index('function voiceEditAction()', start)
    confirmation = DASHBOARD_SCRIPT[start:end]
    assert "if (d.trade_date) payload.trade_date_explicit = true;" in confirmation


# --- Spoken-form tolerance (live failure 2026-12-01: model returned "long"
# and "week", and the strict validator rejected the whole command). ---

def test_validator_maps_spoken_enums_and_loose_numbers():
    from voice.command import validate_command_intent
    result = validate_command_intent({'intent': 'log_trade', 'data': {
        'instrument': 'NQ', 'direction': 'long', 'entry': '21,500', 'exit': 21540,
        'size': '2', 'trade_date': '2026/12/1', 'entry_time': '9:42 am', 'exit_time': '2 pm',
        'realized_pnl': '$400', 'outcome': 'won', 'setup': 'ORB',
    }})
    assert result == {'intent': 'log_trade', 'data': {
        'instrument': 'NQ', 'direction': 'LONG', 'entry': 21500.0, 'exit': 21540,
        'size': 2.0, 'trade_date': '2026-12-01', 'entry_time': '09:42', 'exit_time': '14:00',
        'realized_pnl': 400.0, 'outcome': 'WIN', 'setup': 'ORB', 'notes': '',
    }}


def test_validator_fills_missing_drops_extra_and_blanks_unmappable_form_values():
    from voice.command import validate_command_intent
    result = validate_command_intent({'intent': 'add_reflection', 'confidence': 0.9, 'data': {
        'period': 'week', 'title': 'Selectivity', 'mood': 'calm', 'rating': 'eight', 'date': 'next tuesday',
    }})
    assert result['data'] == {
        'period': 'WEEKLY', 'date': '', 'rating': None, 'title': 'Selectivity',
        'summary': '', 'went_well': '', 'lessons': '', 'improvement': '',
    }
    weird = validate_command_intent({'intent': 'log_trade', 'data': {'direction': 'sideways', 'outcome': 'meh'}})
    assert weird['data']['direction'] == '' and weird['data']['outcome'] == ''


def test_validator_still_rejects_unknown_intents_and_navigation_targets():
    from voice.command import CommandValidationError, validate_command_intent
    for bad in (
        {'intent': 'place_order', 'data': {}},
        {'data': {}},
        {'intent': 'navigate', 'data': {'page': 'broker', 'journal_tab': ''}},
        {'intent': 'navigate', 'data': {'page': 'news', 'journal_tab': 'trades'}},
        {'intent': 'journal_filter', 'data': {'book': '', 'period': 'forever'}},
    ):
        with pytest.raises(CommandValidationError):
            validate_command_intent(bad)


def test_parse_response_routes_fenced_command_with_extra_keys_to_validator():
    from intelligence.prompts.assistant import parse_response
    text = '```json\n{"intent":"add_reflection","data":{"period":"weekly","title":"Selectivity"},"note":"x"}\n```'
    result = parse_response(text)
    assert result['intent'] == 'add_reflection'
    assert result['data']['period'] == 'WEEKLY'


# --- NOVA's spoken voice (Gemini TTS, 2026-12-02) ---

def _fake_wav():
    import io, wave
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as out:
        out.setnchannels(1); out.setsampwidth(2); out.setframerate(24000); out.writeframes(b'\x00\x00' * 2400)
    return buf.getvalue()


def test_speak_route_returns_wav_and_stores_nothing():
    with patch.object(main, 'speak_text', return_value=_fake_wav()):
        response = TestClient(main.app).post('/assistant/speak', json={'text': 'Nasdaq is up half a percent.'})
    assert response.status_code == 200
    assert response.headers['content-type'] == 'audio/wav'
    assert response.headers['cache-control'] == 'no-store'
    assert response.content[:4] == b'RIFF'


def test_speak_route_rejects_empty_text_and_reports_unavailable_with_code(monkeypatch):
    client = TestClient(main.app)
    assert client.post('/assistant/speak', json={'text': '  '}).status_code == 400
    monkeypatch.delenv('GEMINI_API_KEY', raising=False)
    response = client.post('/assistant/speak', json={'text': 'hello'})
    assert response.status_code == 503
    assert response.json()['code'] == 'PROVIDER_NOT_CONFIGURED'
    assert client.get('/check-env').json()['gemini_tts_configured'] is False


def test_speak_daily_character_cap(monkeypatch):
    import voice.speak as speak
    monkeypatch.setenv('GEMINI_API_KEY', 'test-key')
    monkeypatch.setenv('NOVA_TTS_DAILY_CHAR_LIMIT', '10')
    monkeypatch.setattr(speak, '_usage', {'date': '', 'chars': 0})
    with patch('voice.speak.requests.post', side_effect=AssertionError('must not call the provider')):
        with pytest.raises(speak.SpeechUnavailable) as exc:
            speak.synthesize('This sentence is longer than ten characters.')
    assert exc.value.code == 'BUDGET_EXCEEDED'


def test_speak_wraps_raw_pcm_and_passes_wav_through(monkeypatch):
    import base64
    import voice.speak as speak
    monkeypatch.setenv('GEMINI_API_KEY', 'test-key')
    monkeypatch.setattr(speak, '_usage', {'date': '', 'chars': 0})
    for data, mime in ((b'\x01\x00' * 100, 'audio/L16;codec=pcm;rate=24000'), (_fake_wav(), 'audio/wav')):
        reply = Mock(status_code=200)
        reply.json.return_value = {'candidates': [{'content': {'parts': [
            {'inlineData': {'mimeType': mime, 'data': base64.b64encode(data).decode()}}]}}]}
        with patch('voice.speak.requests.post', return_value=reply) as post:
            wav = speak.synthesize('Hello **Pedro**, see https://example.com now.')
        assert wav[:4] == b'RIFF'
        sent = post.call_args.kwargs['json']['contents'][0]['parts'][0]['text']
        assert 'https://' not in sent and '**' not in sent and sent.endswith('Hello Pedro, see now.')
        assert 'test-key' not in str(post.call_args.kwargs['json'])


def _pcm_reply(seconds, rate=24000):
    import base64
    data = b'\x01\x00' * int(rate * seconds)
    reply = Mock(status_code=200)
    reply.json.return_value = {'candidates': [{'content': {'parts': [
        {'inlineData': {'mimeType': f'audio/L16;codec=pcm;rate={rate}', 'data': base64.b64encode(data).decode()}}]}}]}
    return reply


def _sent_text(call):
    return call.kwargs['json']['contents'][0]['parts'][0]['text']


def test_speak_style_direction_is_short_so_it_is_not_read_aloud(monkeypatch):
    import voice.speak as speak
    assert len(speak.STYLE.split()) <= 10 and speak.STYLE.rstrip().endswith(':')
    monkeypatch.setenv('GEMINI_API_KEY', 'test-key')
    monkeypatch.delenv('NOVA_TTS_STYLE', raising=False)
    monkeypatch.setattr(speak, '_usage', {'date': '', 'chars': 0})
    with patch('voice.speak.requests.post', return_value=_pcm_reply(2)) as post:
        speak.synthesize('Hello.')
    assert post.call_count == 1
    assert _sent_text(post.call_args) == speak.STYLE + 'Hello.'


def test_speak_retries_without_direction_when_the_direction_was_spoken(monkeypatch):
    import voice.speak as speak
    monkeypatch.setenv('GEMINI_API_KEY', 'test-key')
    monkeypatch.delenv('NOVA_TTS_STYLE', raising=False)
    monkeypatch.setattr(speak, '_usage', {'date': '', 'chars': 0})
    replies = [_pcm_reply(19.7), _pcm_reply(1.1)]  # "Hello." came back as 19.7 s once
    with patch('voice.speak.requests.post', side_effect=replies) as post:
        wav = speak.synthesize('Hello.')
    assert post.call_count == 2
    assert _sent_text(post.call_args_list[1]) == 'Hello.'
    assert round(speak._audio_seconds(wav), 1) == 1.1
    assert speak._usage['chars'] == len('Hello.')  # one reservation, not two


def test_speak_style_can_be_overridden_or_removed(monkeypatch):
    import voice.speak as speak
    monkeypatch.setenv('GEMINI_API_KEY', 'test-key')
    monkeypatch.setattr(speak, '_usage', {'date': '', 'chars': 0})
    monkeypatch.setenv('NOVA_TTS_STYLE', '')
    with patch('voice.speak.requests.post', return_value=_pcm_reply(1)) as post:
        speak.synthesize('Hello.')
    assert _sent_text(post.call_args) == 'Hello.'
    monkeypatch.setenv('NOVA_TTS_STYLE', 'Say warmly:')
    with patch('voice.speak.requests.post', return_value=_pcm_reply(1)) as post:
        speak.synthesize('Hello.')
    assert _sent_text(post.call_args) == 'Say warmly: Hello.'


def test_speak_maps_provider_errors_to_codes(monkeypatch):
    import voice.speak as speak
    monkeypatch.setenv('GEMINI_API_KEY', 'test-key')
    monkeypatch.setattr(speak, '_usage', {'date': '', 'chars': 0})
    for status, code in ((403, 'AUTH_FAILED'), (429, 'RATE_LIMITED'), (500, 'PROVIDER_ERROR')):
        with patch('voice.speak.requests.post', return_value=Mock(status_code=status)):
            with pytest.raises(speak.SpeechUnavailable) as exc:
                speak.synthesize('hello')
        assert exc.value.code == code


def test_frontend_speaks_through_server_voice_with_browser_fallback():
    for marker in ("fetch('/assistant/speak'", 'gemini_tts_configured', '_voiceBrowserSpeak', '_voiceStopSpeech',
                   "if (speakAnswer) voiceSpeak('I cannot answer right now. '"):
        assert marker in DASHBOARD_SCRIPT
