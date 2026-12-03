import requests
from backend.config import OLLAMA_BASE_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT

def ollama_status():
    try:
        r = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=4)
        r.raise_for_status()
        models = [m.get("name") for m in r.json().get("models", [])]
        return {"available": True, "model": OLLAMA_MODEL, "installed_models": models}
    except Exception as e:
        return {"available": False, "model": OLLAMA_MODEL, "error": str(e),
                "hint": "Start Ollama and run: ollama pull " + OLLAMA_MODEL}

def generate(prompt, system=None, temperature=0.2):
    payload = {"model": OLLAMA_MODEL, "prompt": prompt, "stream": False,
               "options": {"temperature": temperature}}
    if system: payload["system"] = system
    r = requests.post(f"{OLLAMA_BASE_URL}/api/generate", json=payload, timeout=OLLAMA_TIMEOUT)
    r.raise_for_status()
    return r.json().get("response", "").strip()
