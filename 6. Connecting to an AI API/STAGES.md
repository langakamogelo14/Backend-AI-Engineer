# Six-stage learning guide

This is an AI-generated reference implementation, not proof that you built the assignment independently. Use it to understand and implement the feature in your existing API. The brief asks for six genuine commits and live evidence. Do not create fake history or report invented scores. For a separate practice project, start a fresh folder; use the completed reference files for comparison, and only copy or write the relevant files as you reach each stage. Python commands below use the Windows virtual environment interpreter (`.venv\Scripts\python.exe`); macOS/Linux use `.venv/bin/python`. Git Bash can use `.venv/Scripts/python.exe` on Windows.

## Stage 0 — Job card and provider

1. Install Python, Git and Ollama. Open your existing API repo (or a clean practice folder) in VS Code.
2. Create the virtual environment, install dependencies using requirements.txt, and copy `.env.example` to `.env`. Keep the existing API dependencies and ignore rules if integrating.
3. Write your job card using JOB-CARD.md as a guide. Create `src/__init__.py`, `src/llm/__init__.py`, `src/llm/config.py` and `src/llm/hello.py`. Python package marker files are empty.
4. Run `ollama pull gemma3:1b`, then `python -m src.llm.hello` with the environment interpreter. You should see ready. If Ollama is not running, start its app or `ollama serve` in a separate terminal.
5. `git check-ignore .env` should print `.env`. `git status --short` must not show the secret file; if it was tracked earlier, remove it from tracking and rotate any leaked key.
6. Commit the actual work: `git add .` then `git commit -m "Stage 0: job card and provider setup"`.

## Stage 1 — Endpoint contract and stub

Write `src/llm/schema.py`, add `src/routes/__init__.py`, and start with this temporary `src/routes/triage.py`:

```python
from fastapi import APIRouter, HTTPException
from src.llm.schema import TicketInput, TicketOutput
import os

router = APIRouter()

@router.post('/triage', response_model=TicketOutput)
def triage(ticket: TicketInput):
    if os.getenv('LLM_STUB', '0') == '1':
        return TicketOutput(category='other', urgency='normal', confidence=0.0,
                            reason='Stub mode: no model call made.')
    raise HTTPException(503, 'Live model not wired yet.')
```

Use the `src/main.py` reference for the FastAPI app and the 400 request validation handler. In an existing API add the router and adapt the existing validation handler instead of replacing your app. To load `.env` at this stage, add `from src.llm import config` near the top of `src/main.py` (the final code loads it via the LLM modules).

Set LLM_STUB=1. Start `python -m uvicorn src.main:app --port 8000`. Open `/docs`, send a valid request and then `{}` and verify 200 and 400. Add both curl commands to your README. Commit: `Stage 1: endpoint, validation, schema and stub`.

## Stage 2 — Versioned prompt

Write `prompts/triage-v1.md`. The system instructions and user message are separate. Before wiring the final service, a temporary direct call in a local script can show raw responses for inspection:

```python
import json
from openai import OpenAI
from src.llm.config import ROOT, PROMPT_VERSION, settings

cfg = settings()
with OpenAI(base_url=cfg['base_url'], api_key=cfg['api_key'], timeout=30, max_retries=0) as client:
    prompt = (ROOT / 'prompts' / f'{PROMPT_VERSION}.md').read_text(encoding='utf-8')
    for text in ['I was charged twice.', 'The app crashes.', 'Add dark mode please.']:
        response = client.chat.completions.create(
            model=cfg['model'], temperature=0,
            messages=[{'role': 'system', 'content': prompt},
                      {'role': 'user', 'content': json.dumps({'text': text})}])
        print(response.choices[0].message.content)
```

Save as `src/llm/probe.py`, run `python -m src.llm.probe`, and record observations in README. For the assignment's intermediate endpoint checkpoint, wire the same call into the non-stub path temporarily (remove the response_model argument if returning raw text); test three fictional inputs in Swagger, then remove this raw-response path in Stage 3. The completed reference never exposes raw model text. Commit: `Stage 2: versioned prompt and model integration`.

## Stage 3 — Parse, validate, repair and quarantine

Implement `src/llm/service.py` using the reference. For this stage you can use the final `src/llm/client.py`, or a minimal single-call implementation of `complete(messages, repair_count=0)` and `log_line(filename, data)` and add retry/cost behavior in Stage 4. Replace the temporary route with the final `src/routes/triage.py` (or defer its kill switch until Stage 4). Set LLM_STUB=0 and restart. Verify valid output. Temporarily change the prompt to demand an invalid category, call again, look for HTTP 422 and `logs/quarantine.jsonl`, then restore the original prompt. Models may ignore the deliberate bad instruction; the automated test `test_quarantine` deterministically checks this failure path. Commit: `Stage 3: parse, validate, repair and quarantine`.

## Stage 4 — Production safeguards

Finish `src/llm/client.py` and `src/routes/triage.py` using the final reference. Read the policy and the cost log. Add tests/test_api.py. Run `python -m pytest -q`. Set LLM_ENABLED=false in `.env`, restart, send valid request, verify 503 and no new cost log lines. Restore true and restart. Ollama ignores API keys, so test the 401 path with `python -m pytest -q tests/test_api.py -k no_retry`; for a hosted provider the brief's wrong-key test also works. Test timeout with `python -m pytest -q tests/test_api.py -k timeout`. Commit: `Stage 4: timeout, retries, cost logging and kill switch`.

## Stage 5 — Evaluate and publish

Create `evals/cases.json` and `evals/run.py`. Write your own additional/alternative cases if needed. Set LLM_ENABLED=true and LLM_STUB=0, restart the API, then run `python -m evals.run` in a second terminal. Record the actual category accuracy, failures, date, prompt version, real curl response and real cost log in README. Verify `git ls-files .env` prints nothing; inspect staged files and history for secrets. Commit: `Stage 5: evaluation results and README`.

If this is a fresh repo, run `git init` at Stage 0. If prompted, configure `git config user.name "Your Name"` and `git config user.email "your GitHub email"`. For a new empty public GitHub repo, run `git branch -M main`, `git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git`, and `git push -u origin main`. For your existing repo, use its existing remote and branch (`git remote -v`, `git branch --show-current`), not a new remote. Check `git log --oneline` and submit the public link in FlyRank. The optional AI rematch and stretch goals are not needed for the required submission.
