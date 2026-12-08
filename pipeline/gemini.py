"""Tiny client for the free Gemini API (key from GEMINI_API_KEY).

Picks free-tier text models in order of quality and moves to the next one
automatically if a model has no free quota (HTTP 429 with limit 0).
"""
import json
import os
import re
import time

import requests

BASE = "https://generativelanguage.googleapis.com/v1beta"
_candidates = None

# Words that mark models that are not plain text writers
_BAD = ("tts", "image", "audio", "live", "embedding", "omni", "robotics", "transcribe", "nano", "lyria",
        "genie", "decision", "antigravity", "veo", "imagen", "aqa", "learnlm", "exp", "native")
# Preferred order (first match wins); free tier on this account: 4 Hydrogen, 3.8 Flash, Flash Lite
_PREFER = ("hydrogen", "flash", "lite")


def _key():
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise SystemExit("GEMINI_API_KEY secret is missing")
    return key


def _version(name):
    return [int(x) if x.isdigit() else 0 for x in re.findall(r"\d+", name)]


def candidates():
    global _candidates
    if _candidates is not None:
        return _candidates
    if os.getenv("GEMINI_MODEL"):
        _candidates = [m.strip() for m in os.getenv("GEMINI_MODEL").split(",") if m.strip()]
        return _candidates
    r = requests.get(f"{BASE}/models", headers={"x-goog-api-key": _key()}, params={"pageSize": 300}, timeout=60)
    r.raise_for_status()
    names = [m["name"].split("/", 1)[1] for m in r.json().get("models", [])
             if "generateContent" in m.get("supportedGenerationMethods", [])]
    names = [n for n in names if not any(b in n.lower() for b in _BAD)]

    def rank(n):
        low = n.lower()
        group = len(_PREFER)
        if "hydrogen" in low:
            group = 0
        elif "flash" in low and "lite" not in low:
            group = 1
        elif "lite" in low:
            group = 2
        preview = 1 if "preview" in low else 0
        return (group, preview, [-v for v in _version(n)])

    _candidates = sorted(names, key=rank)
    print(f"[gemini] model order: {_candidates[:6]}")
    return _candidates


def generate(prompt, system=None, as_json=True, temperature=0.8, max_tokens=16000, retries=4):
    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
    }
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    if as_json:
        body["generationConfig"]["responseMimeType"] = "application/json"
    models = list(candidates())
    last = None
    while models:
        model = models[0]
        url = f"{BASE}/models/{model}:generateContent"
        for attempt in range(retries):
            r = requests.post(url, headers={"x-goog-api-key": _key()}, json=body, timeout=600)
            if r.status_code == 200:
                data = r.json()
                try:
                    text = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
                except (KeyError, IndexError):
                    last = f"{model}: empty response"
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
                    last = f"{model}: bad JSON"
                    continue
            last = f"{model}: HTTP {r.status_code}: {r.text[:200]}"
            no_quota = r.status_code == 429 and ("limit: 0" in r.text or "PerDay" in r.text)
            if r.status_code in (400, 403, 404) or no_quota:
                print(f"[gemini] {model} unavailable ({r.status_code}), trying next model")
                break
            time.sleep(15 * (attempt + 1))  # per-minute limit: wait and retry
        models.pop(0)
        # remember for later calls in this run
        if model in _candidates and last and model in last:
            _candidates.remove(model)
    raise RuntimeError(f"Gemini failed on every model: {last}")
