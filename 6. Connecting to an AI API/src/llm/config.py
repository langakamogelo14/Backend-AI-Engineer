import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / '.env')
PROMPT_VERSION = 'triage-v1'

def settings():
    return dict(base_url=os.getenv('LLM_BASE_URL', 'http://localhost:11434/v1/'),
                api_key=os.getenv('LLM_API_KEY', 'ollama'),
                model=os.getenv('LLM_MODEL', 'gemma3:1b'))
