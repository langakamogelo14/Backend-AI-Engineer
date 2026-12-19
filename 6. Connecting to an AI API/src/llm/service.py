import json
from pydantic import ValidationError
from src.llm.client import complete, log_line
from src.llm.config import ROOT, PROMPT_VERSION
from src.llm.schema import TicketOutput

class OutputRejected(Exception):
    pass

def parse_output(raw):
    # Prefer an entire object; then tolerate a surrounding code fence or preamble.
    text = raw.strip()
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        start = text.find('{')
        if start == -1:
            raise ValueError('No JSON object found') from None
        obj, _ = json.JSONDecoder().raw_decode(text[start:])
    result = TicketOutput.model_validate(obj)
    return result

def classify(text):
    prompt = (ROOT / 'prompts' / f'{PROMPT_VERSION}.md').read_text(encoding='utf-8')
    messages = [{'role': 'system', 'content': prompt}, {'role': 'user', 'content': json.dumps({'text': text}, ensure_ascii=False)}]
    raw = complete(messages)
    try:
        return parse_output(raw)
    except (ValueError, ValidationError) as first_error:
        repair = messages + [{'role': 'assistant', 'content': raw}, {'role': 'user', 'content': 'Your previous answer was rejected for this reason. Return only corrected JSON matching the schema. Validation error: ' + str(first_error)}]
        second = complete(repair, repair_count=1)
        try:
            return parse_output(second)
        except (ValueError, ValidationError) as second_error:
            log_line('quarantine.jsonl', {'prompt_version': PROMPT_VERSION, 'input': text, 'first_output': raw, 'raw_output': second, 'error': str(second_error)})
            raise OutputRejected('AI output failed validation after one repair.') from None
