from openai import OpenAI
from src.llm.config import settings

def main():
    cfg = settings()
    with OpenAI(base_url=cfg['base_url'], api_key=cfg['api_key'], timeout=30, max_retries=0) as client:
        response = client.chat.completions.create(model=cfg['model'], messages=[{'role':'user','content':'Reply with exactly the word: ready'}])
        print(response.choices[0].message.content)

if __name__ == '__main__':
    main()
