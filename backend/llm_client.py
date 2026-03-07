import json
import time

import requests

API_URL = "http://localhost:1234/v1/chat/completions"
MODEL = "qwen2.5-14b-instruct-1m"


def call_llm(system_prompt: str, user_prompt: str) -> str:
    print(f"    ⏳ Sending request to LLM ({MODEL})...")
    start = time.time()

    try:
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
            timeout=300,
        )
        elapsed = time.time() - start
        print(f"    ✅ LLM responded in {elapsed:.1f}s (HTTP {response.status_code})")
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]
    except requests.exceptions.ReadTimeout:
        elapsed = time.time() - start
        print(f"    ❌ LLM timed out after {elapsed:.1f}s")
        raise
    except requests.exceptions.ConnectionError as exc:
        print(f"    ❌ Cannot connect to LLM at {API_URL}: {exc}")
        raise
    except Exception as exc:
        elapsed = time.time() - start
        print(
            f"    ❌ LLM call failed after {elapsed:.1f}s: {type(exc).__name__}: {exc}"
        )
        raise


def call_llm_stream(system_prompt: str, user_prompt: str):
    """
    Stream tokens from the LLM using OpenAI-compatible SSE (`stream=true`).

    Yields small text chunks (strings) as they arrive.
    """
    print(f"    ⏳ Streaming from LLM ({MODEL})...")
    start = time.time()

    try:
        response = requests.post(
            API_URL,
            json={
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.3,
                "stream": True,
            },
            stream=True,
            timeout=300,
        )
        response.raise_for_status()

        for raw_line in response.iter_lines(decode_unicode=True):
            if not raw_line:
                continue

            line = raw_line.strip()

            if line.startswith("data:"):
                line = line[len("data:") :].strip()

            if not line or line == "[DONE]":
                continue

            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                print(f"    ⚠️ Failed to decode stream chunk: {line[:200]}")
                continue

            if "choices" not in payload or not payload["choices"]:
                continue

            choice = payload["choices"][0]
            delta = choice.get("delta") or {}

            piece = delta.get("content") or delta.get("text")
            if not piece:
                continue

            yield str(piece)

        elapsed = time.time() - start
        print(f"    ✅ LLM stream finished in {elapsed:.1f}s")

    except requests.exceptions.ReadTimeout:
        elapsed = time.time() - start
        print(f"    ❌ LLM stream timed out after {elapsed:.1f}s")
        raise
    except requests.exceptions.ConnectionError as exc:
        print(f"    ❌ Cannot connect to LLM at {API_URL}: {exc}")
        raise
    except Exception as exc:
        elapsed = time.time() - start
        print(
            f"    ❌ LLM stream failed after {elapsed:.1f}s: {type(exc).__name__}: {exc}"
        )
        raise
