import json
import random
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import openai
from openai import OpenAI
from src.llm.config import ROOT, PROMPT_VERSION, settings

class ProviderFailure(Exception):
    def __init__(self, status_code, message):
        self.status_code, self.message = status_code, message
        super().__init__(message)

def log_line(filename, data):
    path = ROOT / 'logs' / filename
    path.parent.mkdir(exist_ok=True)
    with path.open('a', encoding='utf-8') as file:
        file.write(json.dumps({'timestamp': datetime.now(timezone.utc).isoformat(), **data}, ensure_ascii=False) + '\n')

def retry_delay(error, attempt):
    if isinstance(error, openai.APIStatusError) and error.status_code == 429:
        value = error.response.headers.get('Retry-After')
        if value:
            try:
                return max(0, float(value))
            except ValueError:
                try:
                    return max(0, (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds())
                except (ValueError, TypeError, OverflowError):
                    pass
    return 2 ** attempt + random.uniform(0, 0.25)

def complete(messages, repair_count=0):
    cfg = settings()
    # One original attempt + at most three transport retries. No SDK retries.
    with OpenAI(base_url=cfg['base_url'], api_key=cfg['api_key'], timeout=30.0, max_retries=0) as client:
        for attempt in range(4):
            started = time.monotonic()
            status, usage, actual_model = 'ok', None, cfg['model']
            try:
                response = client.chat.completions.create(model=cfg['model'], messages=messages, temperature=0.0, max_tokens=350)
                usage = response.usage
                actual_model = response.model or cfg['model']
                return (response.choices[0].message.content or '') if response.choices else ''
            except openai.APITimeoutError as exc:
                status = 'timeout'
                error = exc
                failure = ProviderFailure(504, 'AI provider timed out.')
                retryable = True
            except openai.APIStatusError as exc:
                status = exc.status_code
                error = exc
                failure = ProviderFailure(503 if status == 429 else 502, 'AI provider rejected the request or is unavailable.')
                retryable = status == 429 or 500 <= status <= 599
            except openai.APIError as exc:
                status = type(exc).__name__
                error = exc
                failure = ProviderFailure(502, 'AI provider connection or response failed.')
                retryable = False
            finally:
                log_line('cost.jsonl', {'prompt_version': PROMPT_VERSION, 'model': actual_model,
                    'input_tokens': usage.prompt_tokens if usage else None,
                    'output_tokens': usage.completion_tokens if usage else None,
                    'duration_ms': round((time.monotonic()-started)*1000), 'repair_count': repair_count,
                    'transport_attempt': attempt+1, 'status': status})
            if not retryable or attempt == 3:
                raise failure from error
            delay = retry_delay(error, attempt)
            # Do not retry earlier than Retry-After; fail instead of blocking for an excessive delay.
            if delay > 30:
                raise failure from error
            time.sleep(delay)
