"""LLM summary with pluggable backends and a templated fallback.

Backend order:
1. OpenAI-compatible API, if LLM_API_KEY is set (see .env.example).
2. Local Ollama (default http://localhost:11434, model qwen3.5:4b).
3. Templated fallback built from the structured data.

The summarizer never raises: if every LLM path fails, the brief still
ships with the fallback summary.
"""

from __future__ import annotations

import os

PROMPT_TEMPLATE = """You are writing a short pre-market brief for a personal watchlist.
Use only the data below. Flag what changed and what needs attention.
Do not give investment advice or price predictions. Keep it under 200 words.
Use plain language and short bullet points grouped by ticker.

DATA:
{data}
"""


def summarize(structured_data: str, fallback_lines: list[str]) -> str:
    """Return an LLM summary, or the templated fallback if unavailable."""
    prompt = PROMPT_TEMPLATE.format(data=structured_data)

    if os.getenv("LLM_API_KEY"):
        result = _summarize_via_api(prompt)
        if result:
            return result

    result = _summarize_via_ollama(prompt)
    if result:
        return result

    return _templated_fallback(fallback_lines)


def _summarize_via_api(prompt: str) -> str | None:
    base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
    model = os.getenv("LLM_MODEL", "gpt-4o-mini")
    try:
        import requests

        response = requests.post(
            f"{base_url.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {os.environ['LLM_API_KEY']}"},
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.2,
            },
            timeout=60,
        )
        response.raise_for_status()
        text = response.json()["choices"][0]["message"]["content"]
        return text.strip() or None
    except Exception:
        return None


def _summarize_via_ollama(prompt: str) -> str | None:
    host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    model = os.getenv("OLLAMA_MODEL", "qwen3.5:4b")
    try:
        import requests

        response = requests.post(
            f"{host.rstrip('/')}/api/generate",
            json={"model": model, "prompt": prompt, "stream": False, "think": False},
            timeout=120,
        )
        response.raise_for_status()
        text = response.json().get("response", "")
        return text.strip() or None
    except Exception:
        return None


def _templated_fallback(lines: list[str]) -> str:
    """Deterministic summary used when no LLM is reachable."""
    if not lines:
        return "No data available for today's brief."
    return "\n".join(f"- {line}" for line in lines)
