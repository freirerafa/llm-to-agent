"""Check what lesson 2 needs on this machine. Changes nothing, installs nothing.

Usage: python3 tools/setup_check.py
Exit code 0 when everything required for parts 1-4 (except the Docker steps), the challenge and the quiz is ready.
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


def busy(port, udp=False):
    """True when something already listens on 127.0.0.1:port (the lab needs it free)."""
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM if udp else socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", port))
        return False
    except OSError:
        return True
    finally:
        s.close()


print("\nLesson 2 · setup check\n")
print("Required (parts 1-4, challenge, quiz):")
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
line(bool(shutil.which("dig")), "dig", "Debian/Ubuntu: sudo apt install dnsutils · Fedora: sudo dnf install bind-utils")
line(bool(shutil.which("nslookup")), "nslookup", "comes with dig (dnsutils / bind-utils)")
line(not busy(5300, udp=True), "port 5300/udp free for the lab DNS", "something else uses 5300/udp: stop it, or run `make down` if it is this lab")

print("\nDocker (the proxy in part 1, the neighbor in part 4):")
docker = bool(shutil.which("docker"))
running = docker and subprocess.run(["docker", "info"], capture_output=True).returncode == 0
line(docker, "docker", "install Docker Desktop or Docker Engine", required=False)
line(running, "Docker daemon running", "start Docker Desktop (or the Docker service)", required=False)
line(docker and subprocess.run(["docker", "compose", "version"], capture_output=True).returncode == 0,
     "docker compose", "Docker Compose v2 (comes with Docker Desktop)", required=False)
for p in (8081, 8082, 8770):
    line(not busy(p), f"port {p}/tcp free", f"something else uses {p}: stop it, or run `make down` if it is this lab", required=False)

print()
if missing:
    print(f"{missing} required item(s) missing. Fix them and run `make setup-check` again.")
    sys.exit(1)
print("Ready. Next: make up (lab DNS and proxy), then make help.")
