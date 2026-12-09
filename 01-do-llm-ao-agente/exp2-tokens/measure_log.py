"""Measure tokens per byte and per line of a log with the local model's tokenizer, and project it to 2 GB.

Usage: python3 gen_log.py 400 > fw.log && python3 measure_log.py fw.log
Note: 400 lines take a few minutes on a laptop (the model reads ~46K tokens).
"""
import json
import sys
import urllib.error
import urllib.request

MODEL = "qwen3.5:4b-q4_K_M"
URL = "http://localhost:11434/api/generate"
WINDOW = 262144  # context window of this model (256K tokens)

t = open(sys.argv[1]).read()
lines = t.count("\n")
b = len(t.encode())
body = {"model": MODEL, "prompt": t, "raw": True, "stream": False,
        "options": {"num_predict": 1, "num_ctx": 65536}}
req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
try:
    n = json.load(urllib.request.urlopen(req))["prompt_eval_count"]
except urllib.error.URLError as e:
    sys.exit(f"Could not reach Ollama at {URL} ({e}). Start it with `ollama serve` (or open the Ollama app).")

total = n / b * 2 * 1024**3
print(f"bytes={b}  lines={lines}  tokens={n}")
print(f"tokens/byte={n / b:.3f}  tokens/line={n / lines:.0f}")
print(f"2 GB of this log ≈ {total / 1e9:.2f} B tokens ≈ {total / WINDOW:,.0f} windows of 256K")
