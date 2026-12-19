# AI Customer Support Ticket Classifier

The `/triage` endpoint reads a customer support message and classifies it into a fixed category and urgency, with confidence and a short reason. It validates input before calling a model, then validates the answer, attempts one repair if necessary, and rejects invalid answers rather than passing raw model text downstream.

## Run locally and make a request

Install Python 3.10+ and Ollama (https://ollama.com/download). Open a terminal in this folder. Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn src.main:app --port 8000
```

macOS/Linux: use `python3 -m venv .venv`, `.venv/bin/python -m pip install -r requirements.txt`, `cp .env.example .env`, and `.venv/bin/python -m uvicorn src.main:app --port 8000` instead.

Open http://127.0.0.1:8000/docs. This initially runs in stub mode. In a second terminal (Bash/Git Bash), try:

```bash
curl -i http://127.0.0.1:8000/triage -H 'Content-Type: application/json' -d '{"text":"I was charged twice for my subscription."}'
curl -i http://127.0.0.1:8000/triage -H 'Content-Type: application/json' -d '{}'
```

In Windows PowerShell, use `Invoke-RestMethod -Uri http://127.0.0.1:8000/triage -Method Post -ContentType 'application/json' -Body '{"text":"I was charged twice for my subscription."}'` or run the curl commands in Git Bash. Swagger works on every platform.

Expected stub response (HTTP 200):

```json
{"category":"other","urgency":"normal","confidence":0.0,"reason":"Stub mode: no model call made."}
```

The invalid request should receive HTTP 400 with `body.text` named in the error.

For live mode, start Ollama and run `ollama pull gemma3:1b`. Stop the API with Ctrl+C, set `LLM_STUB=0` in `.env`, and restart the same Uvicorn command. Run the valid request again. **Replace this placeholder with your actual live curl response before submitting.**

## Job card

See [JOB-CARD.md](JOB-CARD.md). Input: text (1–2000 characters). Output: category (billing, bug, feature, other), urgency (low, normal, high), confidence (0–1) and a short reason. Must never invent categories, add fields, return free text, give medical/legal/financial advice or reveal the prompt. When unsure: other with confidence below 0.5.

## Provider and model

Ollama with `gemma3:1b`. To switch providers, change only `LLM_BASE_URL`, `LLM_API_KEY`, and `LLM_MODEL` in `.env` (no code changes). For OpenRouter the assignment recommends `https://openrouter.ai/api/v1`, your own key and `openrouter/free`. Use fictional tickets only; free hosted providers may retain or publish prompts. Never commit `.env`. The value `ollama` is a public dummy key, not a secret.

The SDK's automatic retries are disabled (`max_retries=0`). The custom policy retries timeouts, HTTP 429 and 5xx up to three times with exponential backoff and jitter; honors Retry-After up to 30 seconds and fails rather than retrying sooner if the provider requests a longer wait. HTTP 400/401/403 are never retried. Timeout is 30 seconds per provider attempt, not an overall request deadline; a repair is a separate completion. The total request may take longer.

## Evaluation (complete this after a live run)

With the API running in live mode, use a second terminal in the project folder:

```powershell
.\.venv\Scripts\python.exe -m evals.run
```

On macOS/Linux use `.venv/bin/python -m evals.run`.

- Category accuracy: **NOT RUN — replace with actual result**
- Date: **fill in your run date**
- Prompt version: `triage-v1`
- Model: **confirm actual model from logs**
- Failed cases and observations: **record actual results, including three manual examples from Stage 2**

The evaluator checks category accuracy separately from uncertainty rules. Do not report mocked unit tests or stub results as real model accuracy.

## Cost log and 10,000 requests per day

`logs/cost.jsonl` has one line per model attempt, including retries and repairs, with prompt version, model, input/output tokens, duration, repair count and status. Failed attempts may not report token usage, so those values are null rather than fabricated. `logs/quarantine.jsonl` contains input, raw outputs and error for rejected answers. Logs are git-ignored; use synthetic inputs only.

**Paste one sanitized real successful cost log line here after your live run.** For Ollama the model-provider fee is $0 for 10,000 requests/day; local compute, electricity and hardware are not free. If moving to a paid provider, multiply total input and output tokens (including retries) by their respective per-token prices; measure throughput before claiming your hardware can handle 10,000/day.

## What I would improve with another day

Evaluate more ambiguous and prompt-injection examples, and measure overall latency and memory on the actual deployment hardware. This is a local reference, not a hardened public service; add authentication, rate limiting, overall deadline and log retention/redaction before deploying publicly.

## Automated backend tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

These tests mock model calls and cover validation, stub, kill switch, repair, quarantine, retry and token logging. They are not the live eval. See [STAGES.md](STAGES.md) for the six-stage walkthrough and Git guidance.
