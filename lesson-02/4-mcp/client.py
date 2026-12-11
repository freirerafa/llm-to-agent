"""Part 4 · Lab MCP client (protocol 2026-07-28), standard library only. Prints every JSON-RPC message on the wire.
  python3 client.py mcp.json [--call HOST]                   stdio: starts the server listed in mcp.json
  python3 client.py http://127.0.0.1:8770/mcp [--call HOST]  Streamable HTTP (start the server with --http first)
  --quiet  hide the wire, print only the tool list (used by the agent)"""
import json, os, subprocess, sys, urllib.request
VERSION = "2026-07-28"
META = {"io.modelcontextprotocol/protocolVersion": VERSION,
        "io.modelcontextprotocol/clientInfo": {"name": "lab-client", "version": "0.1.0"},
        "io.modelcontextprotocol/clientCapabilities": {}}
QUIET = "--quiet" in sys.argv

def show(arrow, msg):
    if not QUIET:
        print(arrow, json.dumps(msg)[:150] + ("…" if len(json.dumps(msg)) > 150 else ""), flush=True)

class Stdio:
    def __init__(self, config):
        name, srv = next(iter(json.load(open(config))["mcpServers"].items()))
        here = os.path.dirname(os.path.abspath(config))
        # This client passes only PATH plus the "env" block of the config. Other clients pass more.
        env = {"PATH": os.environ["PATH"], **{k: v.replace("${LAB}", here) for k, v in srv.get("env", {}).items()}}
        if "HOME" in env and not os.path.isdir(env["HOME"]):
            print(f"note: {env['HOME']} does not exist yet. Create the fake home with `make fake-home`.", file=sys.stderr)
        if not QUIET:
            print(f"starting MCP server '{name}': {srv['command']} {' '.join(srv['args'])}", flush=True)
        self.p = subprocess.Popen([srv["command"], *srv["args"]], cwd=here, env=env, text=True,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.pid = self.p.pid
        if not QUIET:
            user = subprocess.run(["ps", "-o", "user=", "-p", str(self.pid)], capture_output=True, text=True).stdout.strip()
            print(f"server process pid {self.pid}, user {user} (the same user as this client)", flush=True)
    def send(self, msg):
        self.p.stdin.write(json.dumps(msg) + "\n"); self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())
    def close(self):
        self.p.stdin.close(); self.p.wait(timeout=5)

class Http:
    def __init__(self, url):
        self.url = url
    def send(self, msg):
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
                   "MCP-Protocol-Version": VERSION, "Mcp-Method": msg["method"]}
        if msg["method"] == "tools/call":
            headers["Mcp-Name"] = msg["params"]["name"]
        req = urllib.request.Request(self.url, json.dumps(msg).encode(), headers)
        return json.load(urllib.request.urlopen(req, timeout=10))
    def close(self):
        pass

def connect(target):
    return Http(target) if target.startswith("http") else Stdio(target)

def rpc(conn, i, method, params=None):
    msg = {"jsonrpc": "2.0", "id": i, "method": method, "params": {**(params or {}), "_meta": META}}
    show(">", msg)
    resp = conn.send(msg)
    show("<", resp)
    return resp["result"]

def list_tools(target):
    conn = connect(target)
    rpc(conn, 1, "server/discover")
    tools = rpc(conn, 2, "tools/list")["tools"]
    return conn, tools

if __name__ == "__main__":
    conn, tools = list_tools(sys.argv[1])
    print(f"\ntools from server: {len(tools)}")
    for t in tools:
        print(f"  {t['name']}: {t['description']}")
    if "--call" in sys.argv:
        host = sys.argv[sys.argv.index("--call") + 1]
        r = rpc(conn, 3, "tools/call", {"name": "dns_lookup", "arguments": {"host": host}})
        print(f"\ndns_lookup({host}) = {r['content'][0]['text']}")
    conn.close()
