import argparse
import json
import os
from datetime import datetime, timezone
import httpx
from src.llm.config import ROOT, PROMPT_VERSION, settings
from src.llm.schema import TicketOutput

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://127.0.0.1:8000/triage')
    args = parser.parse_args()
    if os.getenv('LLM_STUB', '0') == '1' or os.getenv('LLM_ENABLED','true').lower() == 'false':
        parser.error('Set LLM_STUB=0 and LLM_ENABLED=true in .env, then restart the API before evaluation.')
    cases = json.loads((ROOT / 'evals/cases.json').read_text(encoding='utf-8'))
    matches, checks = 0, 0
    for i, case in enumerate(cases, 1):
        try:
            r = httpx.post(args.url, json={'text':case['text']}, timeout=300)
            r.raise_for_status()
            out = TicketOutput.model_validate(r.json())
            if out.reason == 'Stub mode: no model call made.':
                raise SystemExit('Server is in stub mode. Restart it before evaluating.')
            category_ok = out.category == case['category']
            uncertainty_ok = out.confidence < case.get('max_confidence_exclusive', 2)
            matches += category_ok
            checks += category_ok and uncertainty_ok
            print(f'{i}: {"PASS" if category_ok and uncertainty_ok else "FAIL"} expected={case["category"]} got={out.category} confidence={out.confidence}')
        except (httpx.HTTPError, ValueError) as error:
            print(f'{i}: FAIL {type(error).__name__}: {error}')
    print(f'Category accuracy: {matches}/{len(cases)} ({100*matches/len(cases):.1f}%)')
    print(f'All case checks: {checks}/{len(cases)}')
    print(f'Date: {datetime.now(timezone.utc).date()} | Prompt: {PROMPT_VERSION} | Configured model: {settings()["model"]}')

if __name__ == '__main__':
    main()
