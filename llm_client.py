import requests

API_URL = "http://localhost:1234/v1/chat/completions"
MODEL = "deepseek-coder-6.7b-instruct"


def call_llm(system_prompt: str, user_prompt: str) -> str:
    response = requests.post(
        API_URL,
        json={
            "model": MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.3,
        },
        timeout=180,
    )
    response.raise_for_status()
    data = response.json()
    return data["choices"][0]["message"]["content"]