"""Schlanker Client für das lokale LLM (Ollama, http://localhost:11434).

Nutzung als Modul:
    from local_llm import ask, ask_json
    ask_json("Extrahiere ...", text, schema={...})

Nutzung als CLI:
    python local_llm.py models
    python local_llm.py ask --prompt "..." --input datei.txt [--schema schema.json]

Konfiguration über Umgebungsvariablen:
    LOCAL_LLM_URL   (Standard http://localhost:11434)
    LOCAL_LLM_MODEL (Standard: erstes installiertes Modell)
    LOCAL_LLM_CTX   (Kontextfenster in Tokens, Standard 16384)
    LOCAL_LLM_THINK (1 = Denkmodus an, Standard aus: schneller bei Extraktion/Klassifikation)
"""
import argparse, json, os, sys, time
import requests

URL = os.environ.get("LOCAL_LLM_URL", "http://localhost:11434").rstrip("/")
CTX = int(os.environ.get("LOCAL_LLM_CTX", "16384"))
THINK = os.environ.get("LOCAL_LLM_THINK", "0") == "1"
NUM_PREDICT = int(os.environ.get("LOCAL_LLM_NUM_PREDICT", "0"))   # >0: maximale Antwortlaenge in Tokens (Schutz vor Endlosschleifen)
MAX_CHARS = CTX * 3  # grobe Zeichen-Grenze für den Eingabetext


def models():
    r = requests.get(f"{URL}/api/tags", timeout=10)
    r.raise_for_status()
    return [m["name"] for m in r.json().get("models", [])]


def default_model():
    m = os.environ.get("LOCAL_LLM_MODEL")
    if m:
        return m
    ms = models()
    if not ms:
        sys.exit("Kein Modell in Ollama installiert (ollama pull <modell>).")
    return ms[0]


def _chat(prompt, text="", schema=None, model=None, temperature=0.0, retries=2):
    model = model or default_model()
    content = prompt if not text else f"{prompt}\n\n---\n{text[:MAX_CHARS]}"
    body = {
        "model": model,
        "messages": [{"role": "user", "content": content}],
        "stream": False,
        "think": THINK,
        "options": {"temperature": temperature, "num_ctx": CTX, **({"num_predict": NUM_PREDICT} if NUM_PREDICT > 0 else {})},
    }
    if schema is not None:
        body["format"] = schema  # Ollama: JSON-Schema erzwingt strukturierte Ausgabe
    for attempt in range(retries + 1):
        try:
            r = requests.post(f"{URL}/api/chat", json=body, timeout=600)
            r.raise_for_status()
            return r.json()["message"]["content"]
        except Exception as e:
            if attempt == retries:
                raise
            time.sleep(3 * (attempt + 1))


def ask(prompt, text="", **kw):
    return _chat(prompt, text, schema=None, **kw)


def ask_json(prompt, text="", schema=None, **kw):
    out = _chat(prompt, text, schema=schema or "json", **kw)
    return json.loads(out)


def _cli():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("models")
    a = sub.add_parser("ask")
    a.add_argument("--prompt", required=True)
    a.add_argument("--input")
    a.add_argument("--schema")
    a.add_argument("--model")
    args = p.parse_args()
    if args.cmd == "models":
        print("\n".join(models()))
        return
    text = open(args.input, encoding="utf-8", errors="ignore").read() if args.input else ""
    if args.schema:
        schema = json.load(open(args.schema, encoding="utf-8"))
        print(json.dumps(ask_json(args.prompt, text, schema, model=args.model), ensure_ascii=False, indent=2))
    else:
        print(ask(args.prompt, text, model=args.model))


if __name__ == "__main__":
    _cli()
