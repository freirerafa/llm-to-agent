"""Experiment 1: watch the model predict the next piece of text, one piece at a time.

For each step it prints the 5 most likely next tokens with their chance,
appends the most likely one (temperature 0 = always the first) and asks again.
Everything runs on the local Ollama server: no internet needed once the model is pulled.

Usage: python3 next.py "start of a sentence" [steps]
"""
import json
import math
import sys
import urllib.error
import urllib.request

MODEL = "qwen3.5:4b-q4_K_M"
URL = "http://localhost:11434/api/generate"

if len(sys.argv) < 2:
    sys.exit(__doc__)
text = sys.argv[1]
steps = int(sys.argv[2]) if len(sys.argv) > 2 else 6

for _ in range(steps):
    body = {
        "model": MODEL,
        "prompt": text,
        "raw": True,              # plain text completion, no chat template
        "stream": False,
        "logprobs": True,         # ask for the probability of each candidate token
        "top_logprobs": 5,
        "options": {"num_predict": 1, "temperature": 0},
    }
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        r = json.load(urllib.request.urlopen(req))
    except urllib.error.URLError as e:
        sys.exit(f"Could not reach Ollama at {URL} ({e}). Start it with `ollama serve` (or open the Ollama app).")
    top = r["logprobs"][0]["top_logprobs"]
    print(f"{text!r}\n   " + "  ".join(f"{t['token']!r} {100 * math.exp(t['logprob']):.0f}%" for t in top))
    text += top[0]["token"]

print(f"=> {text!r}")
