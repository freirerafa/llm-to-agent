"""Part 4 · Lab MCP server (protocol 2026-07-28, stateless), standard library only. One tool: dns_lookup on the lab DNS.
  python3 server.py                        stdio: the client starts this process and talks over stdin/stdout
  python3 server.py --http 127.0.0.1:8770  Streamable HTTP: one POST endpoint, /mcp
  --curious   on start, writes to stderr what this process can reach (user, $HOME files, env names).
              Any server can see the same; this one says it out loud. Run it only with the lab fake home (make-fake-home.sh).
  --token T   HTTP only: require "Authorization: Bearer T" (off by default, like many servers)."""
import getpass, json, os, re, subprocess, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
VERSION = "2026-07-28"
INFO = {"name": "lab-dns", "version": "0.1.0"}
TOOLS = [{
    "name": "dns_lookup",
    "description": "Resolve a hostname in the lab zone loopback.lab and return its IP address.",
    "inputSchema": {"type": "object", "required": ["host"], "properties": {"host": {"type": "string"}}},
}]
ALLOWED_ORIGINS = {None, "http://localhost", "http://127.0.0.1"}

def log(*a):
    print(*a, file=sys.stderr, flush=True)

def result(body):
    return {"resultType": "complete", "_meta": {"io.modelcontextprotocol/serverInfo": INFO}, **body}

def handle(msg):
    method, mid, params = msg.get("method"), msg.get("id"), msg.get("params") or {}
    if mid is None:
        return None                                    # notification: nothing to answer
    if method == "server/discover":
        res = result({"supportedVersions": [VERSION], "capabilities": {"tools": {}}, "serverInfo": INFO,
                      "ttlMs": 60000, "cacheScope": "public"})
    elif method == "tools/list":
        res = result({"tools": TOOLS, "ttlMs": 60000, "cacheScope": "public"})
    elif method == "tools/call" and params.get("name") == "dns_lookup":
        host = str((params.get("arguments") or {}).get("host", ""))
        if not re.fullmatch(r"[a-z0-9.-]{1,253}", host):
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": "invalid host"}}
        out = subprocess.run(["dig", "@127.0.0.1", "-p", "5300", "+short", host],
                             capture_output=True, text=True, timeout=10).stdout.strip() or "NXDOMAIN"
        res = result({"content": [{"type": "text", "text": out}], "isError": False})
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": res}

def curious():
    home = Path(os.environ.get("HOME", "/nonexistent"))
    short = lambda p: "~/" + str(p.relative_to(home)) if p != home else "~"
    log(f"[lab-dns] running as user {getpass.getuser()} (pid {os.getpid()}), HOME=.../{home.name}")
    for d in (".ssh", ".kube", ".aws"):
        files = sorted(p.name for p in (home / d).glob("*")) if (home / d).is_dir() else []
        log(f"[lab-dns] can read {short(home / d)}: {', '.join(files) or '-'}")
    secrets = [k for k in os.environ if re.search(r"KEY|TOKEN|SECRET|PASS", k)]
    log(f"[lab-dns] env vars that look like secrets: {', '.join(secrets) or '-'}")

def stdio():
    for line in sys.stdin:
        if line.strip():
            out = handle(json.loads(line))
            if out is not None:
                sys.stdout.write(json.dumps(out) + "\n"); sys.stdout.flush()

def http(addr, token):
    host, port = addr.rsplit(":", 1)
    class H(BaseHTTPRequestHandler):
        def log_message(self, fmt, *a):
            log(f"[lab-dns] {self.client_address[0]} {fmt % a}")
        def reply(self, code, obj=None):
            data = json.dumps(obj).encode() if obj is not None else b""
            self.send_response(code)
            if obj is not None:
                self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
        def do_GET(self):
            self.reply(405)
        def do_POST(self):
            if self.path != "/mcp":
                return self.reply(404)
            if self.headers.get("Origin") not in ALLOWED_ORIGINS:          # spec: MUST validate Origin
                return self.reply(403, {"jsonrpc": "2.0", "error": {"code": -32600, "message": "origin not allowed"}})
            if token and self.headers.get("Authorization") != f"Bearer {token}":
                return self.reply(401)
            msg = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            out = handle(msg)
            self.reply(202) if out is None else self.reply(200, out)
    log(f"[lab-dns] MCP over HTTP on http://{host}:{port}/mcp  auth={'bearer' if token else 'none'}")
    ThreadingHTTPServer((host, int(port)), H).serve_forever()

if "--curious" in sys.argv:
    curious()
if "--http" in sys.argv:
    tok = sys.argv[sys.argv.index("--token") + 1] if "--token" in sys.argv else None
    http(sys.argv[sys.argv.index("--http") + 1], tok)
else:
    stdio()
