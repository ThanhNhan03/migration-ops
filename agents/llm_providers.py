"""Provider-agnostic LLM call layer.

The hackathon rules explicitly allow any of these providers - the Conversion
Agent shouldn't be hard-wired to one vendor. Each provider function returns
(text, error): text is None on failure, error is a short human-readable
reason (missing key, package not installed, network/API failure) that the
UI surfaces directly instead of silently swallowing.
"""
import json
import os
import urllib.request
import urllib.error

PROVIDERS = {
    "anthropic": {
        "label": "Anthropic (Claude)",
        "default_model": "claude-sonnet-5",
        "requires_key": True,
        "key_env": "ANTHROPIC_API_KEY",
    },
    "openai": {
        "label": "OpenAI (GPT)",
        "default_model": "gpt-4.1",
        "requires_key": True,
        "key_env": "OPENAI_API_KEY",
    },
    "gemini": {
        "label": "Google (Gemini)",
        "default_model": "gemini-2.5-flash",
        "requires_key": True,
        "key_env": "GEMINI_API_KEY",
    },
    "ollama": {
        "label": "Ollama (local)",
        "default_model": "llama3",
        "requires_key": False,
        "key_env": None,
    },
}


def provider_status():
    """List every provider with whether it looks usable right now."""
    statuses = []
    for pid, meta in PROVIDERS.items():
        if pid == "ollama":
            available, detail = _ollama_reachable()
        else:
            key_present = bool(os.environ.get(meta["key_env"]))
            available = key_present
            detail = "API key set" if key_present else "%s not set" % meta["key_env"]
        statuses.append(
            {
                "id": pid,
                "label": meta["label"],
                "default_model": meta["default_model"],
                "requires_key": meta["requires_key"],
                "available": available,
                "detail": detail,
            }
        )
    return statuses


def _ollama_reachable():
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    try:
        req = urllib.request.Request(host + "/api/tags")
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            resp.read(1)
        return True, "reachable at %s" % host
    except Exception as exc:  # noqa: BLE001
        return False, "unreachable at %s (%s)" % (host, exc)


def generate(prompt, provider="anthropic", model=None):
    """Dispatch to the requested provider. Returns (text, error)."""
    if provider not in PROVIDERS:
        return None, "unknown provider '%s'" % provider
    model = model or PROVIDERS[provider]["default_model"]
    handler = {
        "anthropic": _call_anthropic,
        "openai": _call_openai,
        "gemini": _call_gemini,
        "ollama": _call_ollama,
    }[provider]
    return handler(prompt, model)


def _call_anthropic(prompt, model):
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None, "ANTHROPIC_API_KEY not set"
    try:
        import anthropic
    except ImportError:
        return None, "anthropic package not installed"
    try:
        client = anthropic.Anthropic(api_key=api_key)
        resp = client.messages.create(
            model=model,
            max_tokens=4000,
            messages=[{"role": "user", "content": prompt}],
        )
        text = "".join(b.text for b in resp.content if getattr(b, "type", None) == "text")
        return text, None
    except Exception as exc:  # noqa: BLE001
        return None, "Anthropic call failed: %s" % exc


def _call_openai(prompt, model):
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None, "OPENAI_API_KEY not set"
    try:
        from openai import OpenAI
    except ImportError:
        return None, "openai package not installed"
    try:
        client = OpenAI(api_key=api_key)
        resp = client.chat.completions.create(
            model=model,
            max_tokens=4000,
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.choices[0].message.content, None
    except Exception as exc:  # noqa: BLE001
        return None, "OpenAI call failed: %s" % exc


def _call_gemini(prompt, model):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return None, "GEMINI_API_KEY not set"
    try:
        import google.generativeai as genai
    except ImportError:
        return None, "google-generativeai package not installed"
    try:
        genai.configure(api_key=api_key)
        gen_model = genai.GenerativeModel(model)
        resp = gen_model.generate_content(prompt)
        return resp.text, None
    except Exception as exc:  # noqa: BLE001
        return None, "Gemini call failed: %s" % exc


def _call_ollama(prompt, model):
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    payload = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode("utf-8")
    req = urllib.request.Request(
        host + "/api/generate", data=payload, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return body.get("response"), None
    except urllib.error.URLError as exc:
        return None, "Ollama unreachable at %s (%s) - is `ollama serve` running?" % (host, exc)
    except Exception as exc:  # noqa: BLE001
        return None, "Ollama call failed: %s" % exc
