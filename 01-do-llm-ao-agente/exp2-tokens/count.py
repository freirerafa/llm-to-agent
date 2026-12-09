"""Experiment 2: count the tokens in each sample.

- local: token count from the local model's own tokenizer, read from Ollama's
  `prompt_eval_count` in raw mode (Ollama has no tokenize endpoint).
- tiktoken (optional, `pip install tiktoken`): a different tokenizer (o200k_base),
  used only to SHOW the pieces. It cuts a bit differently, but in the same order.

Usage: python3 count.py [model]
"""
import json
import pathlib
import sys
import urllib.error
import urllib.request

MODEL = sys.argv[1] if len(sys.argv) > 1 else "qwen3.5:4b-q4_K_M"
URL = "http://localhost:11434/api/generate"
SAMPLES = pathlib.Path(__file__).parent / "samples"

try:
    import tiktoken
    enc = tiktoken.get_encoding("o200k_base")
except Exception:  # not installed, or no cached vocabulary offline
    enc = None


def local_count(text):
    body = json.dumps({"model": MODEL, "prompt": text, "raw": True, "stream": False,
                       "options": {"num_predict": 1}}).encode()
    req = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req))["prompt_eval_count"]
    except urllib.error.URLError as e:
        sys.exit(f"Could not reach Ollama at {URL} ({e}). Start it with `ollama serve` (or open the Ollama app).")


base = local_count("a") - 1  # extra tokens raw mode adds around any prompt

for f in sorted(SAMPLES.glob("*.txt")):
    t = f.read_text()
    n = local_count(t) - base
    line = f"{f.stem:12} chars={len(t):4} local={n:3} chars/token(local)={len(t) / n:.2f}"
    if enc:
        pieces = [enc.decode([x]) for x in enc.encode(t)]
        print(line + f"  tiktoken={len(pieces):3}")
        print("   " + " | ".join(pieces))
    else:
        print(line)

if not enc:
    print("\n(tip: `pip install tiktoken` to also see where the text is cut into pieces)")
