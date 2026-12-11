"""Part 1 · Streams one answer from an OpenAI-compatible endpoint and prints each SSE chunk with its arrival time.
Usage: python3 stream.py [base_url]
  python3 stream.py                          straight to Ollama (http://localhost:11434)
  python3 stream.py http://localhost:8081    through the lab proxy that holds the response (make up)
  python3 stream.py http://localhost:8082    through the lab proxy that passes each chunk (make up)"""
import json
import sys
import time
import urllib.error
import urllib.request
import zlib

base = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:11434"
body = {"model": "qwen3.5:4b-q4_K_M", "stream": True, "reasoning_effort": "none", "temperature": 0, "seed": 7,
        "messages": [{"role": "user", "content":
            "In 5 short bullet points: what should a network engineer check when DNS resolution fails?"}]}
req = urllib.request.Request(base + "/v1/chat/completions", json.dumps(body).encode(),
                             {"Content-Type": "application/json", "Authorization": "Bearer lab-no-secret",
                              "Accept-Encoding": "gzip"})
print(f"POST {base}/v1/chat/completions  stream=true")
t0 = time.time(); first = None; chunks = 0


def lines(r):
    """Yields SSE lines as they arrive, un-gzipping when the proxy compressed the stream."""
    gz = zlib.decompressobj(16 + zlib.MAX_WBITS) if r.headers.get("Content-Encoding") == "gzip" else None
    buf = ""
    while chunk := r.read1(65536):
        buf += (gz.decompress(chunk) if gz else chunk).decode()
        *done, buf = buf.split("\n")
        yield from done


try:
    r = urllib.request.urlopen(req)
except (urllib.error.URLError, ConnectionError) as e:
    hint = ("Is Ollama running? Open the app or run `ollama serve`." if ":11434" in base
            else "Is the lab proxy up? Run `make up` (needs Docker).")
    sys.exit(f"cannot reach {base}: {getattr(e, 'reason', e)}\n{hint}")

with r:
    for line in lines(r):
        line = line.strip()
        if not line.startswith("data:"):
            continue
        t = time.time() - t0
        if line == "data: [DONE]":
            print(f"+{t:5.2f}s  data: [DONE]"); break
        delta = json.loads(line[5:])["choices"][0]["delta"].get("content", "")
        if delta:
            chunks += 1
            first = first if first is not None else t
            print(f"+{t:5.2f}s  data: {json.dumps(delta)}", flush=True)
total = time.time() - t0
print(f"\nfirst word: {first:.2f}s   last word: {total:.2f}s   chunks: {chunks}")
