"""Tiny client for the free Gemini API (key from GEMINI_API_KEY)."""
import json
import os
import re
import time

import requests

BASE = "https://generativelanguage.googleapis.com/v1beta"
_model_cache = None


def _key():
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise SystemExit("GEMINI_API_KEY secret is missing")
    return key


def pick_model():
    """Use GEMINI_MODEL if set, else the newest stable 'flash' text model."""
    global _model_cache
    if os.getenv("GEMINI_MODEL"):
        return os.getenv("GEMINI_MODEL")
    if _model_cache:
        return _model_cache
    r = requests.get(f"{BASE}/models", headers={"x-goog-api-key": _key()}, params={"pageSize": 200}, timeout=60)
    r.raise_for_status()
    names = [
        m["name"].split("/", 1)[1]
        for m in r.json().get("models", [])
        if "generateContent" in m.get("supportedGenerationMethods", [])
    ]
    bad = ("lite", "image", "tts", "audio", "live", "embedding", "exp", "preview", "thinking", "8b")
    flash = [n for n in names if "flash" in n and not any(b in n for b in bad)]
    if not flash:
        flash = [n for n in names if "flash" in n] or names
    flash.sort(key=lambda n: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", n)], reverse=True)
    _model_cache = flash[0]
    print(f"[gemini] using model {_model_cache}")
    return _model_cache


def generate(prompt, system=None, as_json=True, temperature=0.8, max_tokens=16000, retries=4):
    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
    }
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    if as_json:
        body["generationConfig"]["responseMimeType"] = "application/json"
    url = f"{BASE}/models/{pick_model()}:generateContent"
    last = None
    for attempt in range(retries):
        r = requests.post(url, headers={"x-goog-api-key": _key()}, json=body, timeout=300)
        if r.status_code == 200:
            data = r.json()
            try:
                text = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
            except (KeyError, IndexError):
                last = f"empty response: {json.dumps(data)[:500]}"
                time.sleep(10)
                continue
            if not as_json:
                return text
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                m = re.search(r"\{.*\}", text, re.S)
                if m:
                    try:
                        return json.loads(m.group(0))
                    except json.JSONDecodeError:
                        pass
                last = "bad JSON from model"
                continue
        last = f"HTTP {r.status_code}: {r.text[:300]}"
        time.sleep(20 * (attempt + 1))
    raise RuntimeError(f"Gemini failed: {last}")
