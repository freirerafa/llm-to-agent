"""Experiment 2, the real error: ask the local model to count the letter 'a' in a SHA-256 hash.

Runs N times with the default temperature, so the answers change from run to run.
The model sees pieces such as 'acf' and 'eda', not single letters.

Usage: python3 count_a.py [runs]
"""
import json
import pathlib
import sys
import urllib.error
import urllib.request

MODEL = "qwen3.5:4b-q4_K_M"
URL = "http://localhost:11434/api/chat"

h = (pathlib.Path(__file__).parent / "samples" / "4-sha256.txt").read_text().strip()
q = f"How many times does the letter 'a' appear in this string? Answer only the number.\n{h}"
n = int(sys.argv[1]) if len(sys.argv) > 1 else 5

print(f"you> {q}\n")
for i in range(1, n + 1):
    body = {"model": MODEL, "stream": False, "think": False, "messages": [{"role": "user", "content": q}]}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        r = json.load(urllib.request.urlopen(req))
    except urllib.error.URLError as e:
        sys.exit(f"Could not reach Ollama at {URL} ({e}). Start it with `ollama serve` (or open the Ollama app).")
    print(f"run {i}: {r['message']['content'].strip()}")

print(f"\ncorrect: {h.count('a')}")
