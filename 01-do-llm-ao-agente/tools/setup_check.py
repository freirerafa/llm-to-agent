"""Check what the lesson needs on this machine. Changes nothing, installs nothing.

Usage: python3 tools/setup_check.py
Exit code 0 when everything required for experiments 1-3 and the challenge is ready.
"""
import json
import shutil
import subprocess
import sys
import urllib.error
import urllib.request

MODEL = "qwen3.5:4b-q4_K_M"
TAGS = "http://localhost:11434/api/tags"
missing = 0


def line(ok, what, hint="", required=True):
    global missing
    mark = "ok  " if ok else ("MISS" if required else "opt ")
    print(f"  [{mark}] {what}" + ("" if ok or not hint else f"\n          -> {hint}"))
    if not ok and required:
        missing += 1


def version(cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        return (out.stdout or out.stderr).strip().splitlines()[0]
    except Exception:
        return ""


print("\nLesson 1 · setup check\n")
print("Required (experiments 1-3, challenge, quiz):")
line(sys.version_info >= (3, 8), f"Python {sys.version.split()[0]}", "Python 3.8 or newer: https://www.python.org/downloads/")
line(bool(shutil.which("ollama")), "Ollama: " + (version(["ollama", "--version"]) if shutil.which("ollama") else "not found"),
     "install Ollama: https://ollama.com/download")

server = False
models = []
try:
    models = [m["name"] for m in json.load(urllib.request.urlopen(TAGS, timeout=5)).get("models", [])]
    server = True
except (urllib.error.URLError, ConnectionError, TimeoutError, ValueError):
    pass
line(server, "Ollama server answering on localhost:11434", "open the Ollama app, or run `ollama serve` in another terminal")
line(MODEL in models, f"model {MODEL}", f"ollama pull {MODEL}   (about 3.3 GB)" if server else "start Ollama first")
line(bool(shutil.which("curl")), "curl", "install curl with your package manager")
line(bool(shutil.which("jq")), "jq " + (version(["jq", "--version"]) if shutil.which("jq") else ""),
     "macOS: brew install jq · Debian/Ubuntu: sudo apt install jq")

print("\nExperiment 4 (TLS lab host):")
line(bool(shutil.which("openssl")), "openssl " + (version(["openssl", "version"]) if shutil.which("openssl") else ""),
     "install OpenSSL (or LibreSSL, which ships with macOS)")
docker = bool(shutil.which("docker"))
running = docker and subprocess.run(["docker", "info"], capture_output=True).returncode == 0
line(docker, "docker", "install Docker Desktop or Docker Engine (only for experiment 4)", required=False)
line(running, "Docker daemon running", "start Docker Desktop (only for experiment 4)", required=False)
line(docker and subprocess.run(["docker", "compose", "version"], capture_output=True).returncode == 0,
     "docker compose", "Docker Compose v2 (comes with Docker Desktop)", required=False)

print("\nOptional:")
try:
    import tiktoken  # noqa: F401
    has_tk = True
except ImportError:
    has_tk = False
line(has_tk, "tiktoken (shows where text is cut into tokens, experiment 2)", "pip install tiktoken", required=False)

print()
if missing:
    print(f"{missing} required item(s) missing. Fix them and run `make setup-check` again.")
    sys.exit(1)
print("Ready for experiments 1-3, the challenge and the quiz.")
