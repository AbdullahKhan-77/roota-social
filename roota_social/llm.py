"""Free LLM access. Tries Gemini (free tier) first, then any OpenAI-compatible
endpoint (Groq, OpenRouter free models, a local Ollama...). Returns parsed JSON."""
from __future__ import annotations

import json
import os
import re
import time

import requests


class LLMError(RuntimeError):
    pass


def _extract_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.S)
        if not m:
            raise
        return json.loads(m.group(0))


def _gemini(system: str, prompt: str) -> str:
    key = os.environ["GEMINI_API_KEY"]
    # Model names change often; "gemini-3.1-flash-lite" tracks the newest free Flash model.
    model = (os.getenv("GEMINI_MODEL") or "gemini-3.1-flash-lite")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.9, "responseMimeType": "application/json"},
    }
    r = requests.post(url, params={"key": key}, json=body, timeout=120)
    if r.status_code != 200:
        raise LLMError(f"Gemini {r.status_code}: {r.text[:400]}")
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]


def _openai_compatible(system: str, prompt: str) -> str:
    if os.getenv("GROQ_API_KEY"):
        base, key = "https://api.groq.com/openai/v1", os.environ["GROQ_API_KEY"]
        model = (os.getenv("LLM_MODEL") or "llama-3.3-70b-versatile")
    else:
        base, key = os.environ["LLM_BASE_URL"].rstrip("/"), (os.getenv("LLM_API_KEY") or "none")
        model = os.environ["LLM_MODEL"]
    r = requests.post(
        f"{base}/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={"model": model, "temperature": 0.9, "response_format": {"type": "json_object"},
              "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]},
        timeout=120,
    )
    if r.status_code != 200:
        raise LLMError(f"{base} {r.status_code}: {r.text[:400]}")
    return r.json()["choices"][0]["message"]["content"]


def complete_json(system: str, prompt: str, retries: int = 3) -> dict:
    providers = []
    if os.getenv("GEMINI_API_KEY"):
        providers.append(_gemini)
    if os.getenv("GROQ_API_KEY") or os.getenv("LLM_BASE_URL"):
        providers.append(_openai_compatible)
    if not providers:
        raise LLMError("Set GEMINI_API_KEY (free at aistudio.google.com) or GROQ_API_KEY / LLM_BASE_URL.")
    errors = []
    for attempt in range(retries):
        for fn in providers:
            try:
                return _extract_json(fn(system, prompt))
            except Exception as e:  # rate limit, bad JSON, outage -> try next provider
                errors.append(f"{fn.__name__}: {e}")
        time.sleep(5 * (attempt + 1))
    raise LLMError("All LLM providers failed:\n" + "\n".join(errors[-6:]))