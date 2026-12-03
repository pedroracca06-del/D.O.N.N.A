"""xAI Responses adapter for Packet Q's display-only market scanner.

This is the only production file permitted to call ``https://api.x.ai``.
Request shape follows the official Responses, Web Search, and X Search docs:
https://docs.x.ai/developers/rest-api-reference/inference/responses
https://docs.x.ai/developers/tools/web-search
https://docs.x.ai/developers/tools/x-search
"""
from __future__ import annotations

import os

import requests

from ..errors import classify_provider_error
from ..prompts.market_scanner import WEB_DOMAINS, X_HANDLES
from .base import AdapterResult, ProviderAdapter, ProviderError

_ENDPOINT = 'https://api.x.ai/v1/responses'


def configured() -> bool:
    return bool((os.getenv('XAI_API_KEY') or '').strip())


def _provider_error(kind: str, cause: BaseException | None = None, *, http_status: int | None = None,
                    detail: str = '') -> ProviderError:
    classification = classify_provider_error(kind)
    error = ProviderError(classification.error_code, classification.retryable)
    # Diagnostics only: xAI's error message about the request (never the key or prompt).
    error.http_status = http_status
    error.detail = detail
    if cause is not None:
        error.__cause__ = cause
    return error


def _error_detail(response) -> str:
    try:
        body = response.json()
        message = body.get('error') if isinstance(body, dict) else ''
        if isinstance(message, dict):
            message = message.get('message') or ''
        message = message or (body.get('message') if isinstance(body, dict) else '') or ''
    except ValueError:
        message = response.text or ''
    return ' '.join(str(message).split())[:240]


class XAIAdapter(ProviderAdapter):
    """One Responses API attempt; retry/budget policy lives in the scanner."""

    def call(self, prompt: str, max_tokens: int, timeout: float) -> AdapterResult:
        key = (os.getenv('XAI_API_KEY') or '').strip()
        if not key:
            raise _provider_error('missing_config')

        # The prompt begins with SCAN_DATE_ET: YYYY-MM-DD. Keeping the date in
        # the trusted prompt makes this extraction deterministic and avoids a
        # second environment or clock dependency inside the provider boundary.
        first_line = prompt.splitlines()[0] if prompt else ''
        from_date = first_line.partition(':')[2].strip()
        payload = {
            'model': os.getenv('NOVA_SCANNER_MODEL', 'grok-4.20-0309-non-reasoning').strip(),
            'input': [{'role': 'user', 'content': prompt}],
            'max_output_tokens': max_tokens,
            'max_tool_calls': 4,
            'store': False,
            'tools': [
                {'type': 'web_search', 'filters': {'allowed_domains': list(WEB_DOMAINS)}},
                {'type': 'x_search', 'allowed_x_handles': list(X_HANDLES), 'from_date': from_date},
            ],
        }
        try:
            response = requests.post(
                _ENDPOINT,
                headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'},
                json=payload,
                timeout=timeout,
            )
        except requests.Timeout as exc:
            raise _provider_error('timeout', exc)
        except requests.RequestException as exc:
            raise _provider_error('connection_error', exc)

        status = response.status_code
        if status in (401, 403):
            raise _provider_error('authentication', http_status=status, detail=_error_detail(response))
        if status == 429:
            raise _provider_error('rate_limited', http_status=status, detail=_error_detail(response))
        if 500 <= status <= 599:
            raise _provider_error('status_error_retryable', http_status=status)
        if not response.ok:
            raise _provider_error('status_error_permanent', http_status=status, detail=_error_detail(response))

        try:
            data = response.json()
            output_text = ''.join(
                str(content.get('text') or '')
                for item in data.get('output', []) if isinstance(item, dict) and item.get('type') == 'message'
                for content in item.get('content', []) if isinstance(content, dict) and content.get('type') == 'output_text'
            )
            usage = data.get('usage') or {}
            details = usage.get('server_side_tool_usage_details') or {}
            if not output_text:
                raise ValueError('xAI returned no output text (status ' + str(data.get('status')) + ')')
            return AdapterResult(
                text=output_text,
                input_tokens=int(usage.get('input_tokens') or usage.get('prompt_tokens') or 0),
                output_tokens=int(usage.get('output_tokens') or usage.get('completion_tokens') or 0),
                model=str(data.get('model') or payload['model']),
                tool_usage={
                    'web_search_calls': int(details.get('web_search_calls') or 0),
                    'x_posts_fetched': int(details.get('x_posts_fetched') or 0),
                    'x_users_fetched': int(details.get('x_users_fetched') or 0),
                    'server_side_tools': int(usage.get('num_server_side_tools_used') or 0),
                },
            )
        except (TypeError, ValueError, KeyError) as exc:
            raise _provider_error('status_error_permanent', exc, http_status=response.status_code, detail=str(exc)[:240])
