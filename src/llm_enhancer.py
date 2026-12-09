import json
import os
import urllib.request
import urllib.error


def enhance_with_llm(prompt: str, fallback_text: str) -> str:
    """
    Optionally enriches analysis using an OpenAI-compatible LLM API when
    QA_COPILOT_MODE=llm and LLM_API_KEY is configured.
    Falls back cleanly to deterministic output in offline mode.
    """
    mode = os.getenv("QA_COPILOT_MODE", "offline").lower()
    api_key = os.getenv("LLM_API_KEY", "").strip()
    api_url = os.getenv("LLM_API_URL", "https://api.openai.com/v1/chat/completions")
    model = os.getenv("LLM_MODEL", "gpt-4o-mini")

    if mode != "llm" or not api_key or api_key == "your_api_key_here":
        return fallback_text

    payload = json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a concise Senior QA Engineer specializing in D365 CRM and API testing."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }).encode("utf-8")

    req = urllib.request.Request(
        api_url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"].strip()
    except (urllib.error.URLError, KeyError, IndexError, TimeoutError):
        return fallback_text
