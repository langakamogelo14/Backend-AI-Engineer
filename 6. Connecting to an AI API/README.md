# AI Customer Support Classifier API

## Overview

This project is part of the FlyRank Backend AI Engineering Internship – Week 6 Assignment 1.

The application uses FastAPI and OpenRouter to classify customer support messages into categories and determine their urgency. It returns structured and validated JSON responses.

## Technologies Used

- Python
- FastAPI
- OpenRouter
- Pydantic
- Uvicorn
- Pytest

## Prerequisites

Ensure the following are installed:

- Python 3.10 or higher
- Git
- Visual Studio Code
- An OpenRouter API key

## 1. Create a Virtual Environment

Open a terminal in the project folder and run:

```powershell
python -m venv .venv
```

Activate the virtual environment on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

## 2. Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

## 3. Configure Environment Variables

Create a `.env` file in the project's root directory:

```powershell
Copy-Item .env.example .env
```

Update the `.env` file with the following configuration:

```env
LLM_BASE_URL=https://openrouter.ai/api/v1
LLM_API_KEY=your_openrouter_api_key
LLM_MODEL=openrouter/free
LLM_STUB=0
LLM_ENABLED=true
```

An API key can be obtained from https://openrouter.ai/settings/keys.

Do not commit the `.env` file or expose your API key.

## 4. Test the AI Connection

```powershell
python -m src.llm.hello
```

Expected output:

```text
ready
```

## 5. Run the Application

Start the FastAPI server:

```powershell
python -m uvicorn src.main:app --port 8000
```

The application will be available at:

- API: http://127.0.0.1:8000
- Swagger documentation: http://127.0.0.1:8000/docs

## 6. Test the API

Open the Swagger documentation in your browser.

1. Select `POST /triage`.
2. Click **Try it out**.
3. Enter the following JSON request.
4. Click **Execute**.

```json
{
  "text": "I was charged twice for my subscription."
}
```

Example response:

```json
{
  "category": "billing",
  "urgency": "normal",
  "confidence": 0.95,
  "reason": "The customer reports a duplicate charge."
}
```

Alternatively, run the following command in Git Bash:

```bash
curl -X POST http://127.0.0.1:8000/triage \
  -H "Content-Type: application/json" \
  -d '{"text":"I was charged twice."}'
```

## 7. Run Automated Tests

Open a second terminal, activate the virtual environment and run:

```powershell
python -m pytest -v
```

Verified test results:

```text
12 passed, 1 warning in 2.19s
```

## 8. Run the AI Evaluation

Ensure the API server is running and live AI mode is enabled.

```powershell
python -m evals.run
```

This evaluates the AI model against eight predefined customer support messages.

## 9. View Logs

To view AI token usage and response duration:

```powershell
Get-Content logs/cost.jsonl
```

To view rejected AI responses, if any:

```powershell
Get-Content logs/quarantine.jsonl
```

## Application Features

- AI-powered customer support classification
- Input and output validation
- Automatic retries
- JSON repair mechanism
- Request timeout handling
- Cost and token usage logging
- AI kill switch
- Automated testing

## Stop the Server

Press `Ctrl + C` in the terminal running the server.

