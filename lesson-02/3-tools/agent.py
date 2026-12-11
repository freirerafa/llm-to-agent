"""Part 3 · Minimal lab agent: the model only writes a call request; this program (the harness)
runs the command and sends the output back as a message with role "tool".
Usage:
  python3 agent.py tools-neutral.json --runs 10      only which tool the model picks, 10 times (seeds 0..9)
  python3 agent.py tools-one-sentence.json           one full run, two trips to the model (needs the lab DNS: make up)
  python3 agent.py ../4-mcp/mcp.json                 part 4: tools come from an MCP server instead of a local file"""
import json, re, subprocess, sys, urllib.request
MODEL = "qwen3.5:4b-q4_K_M"
QUESTION = "What IP does fw-edge-01.loopback.lab resolve to?"
DNS = ("127.0.0.1", "5300")                      # lab DNS (../dns/dns_lab.py)
COMMANDS = {                                     # what the harness runs for each tool name
    "dig_lookup": lambda h: ["dig", f"@{DNS[0]}", "-p", DNS[1], "+short", h],
    "nslookup":   lambda h: ["nslookup", f"-port={DNS[1]}", h, DNS[0]],
}

def chat(messages, tools, seed=0):
    body = {"model": MODEL, "stream": False, "think": False, "messages": messages, "tools": tools,
            "options": {"temperature": 0.7, "seed": seed}}
    req = urllib.request.Request("http://localhost:11434/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))

def run_tool(call):
    name, host = call["function"]["name"], str(call["function"]["arguments"].get("host", ""))
    if MCP:
        print(f"harness sends: tools/call {name}({host}) to the MCP server")
        return mcp_client.rpc(MCP, 3, "tools/call", {"name": name, "arguments": {"host": host}})["content"][0]["text"]
    if name not in COMMANDS or not re.fullmatch(r"[a-z0-9.-]{1,253}", host):
        return f"refused: {name}({host!r})"
    cmd = COMMANDS[name](host)
    print("harness runs :", " ".join(cmd))
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout.strip()
    except subprocess.TimeoutExpired:
        out = ""
    if not out or out.startswith(";;"):
        print("(no answer from the lab DNS on 127.0.0.1:5300. Is it running? `make up`)")
    return out

MCP = None
if sys.argv[1].endswith("mcp.json"):                  # tools listed by an MCP server, calls go back to it
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent / "4-mcp"))
    import client as mcp_client
    mcp_client.QUIET = True
    MCP, mcp_tools = mcp_client.list_tools(sys.argv[1])
    tools = [{"type": "function", "function": {"name": t["name"], "description": t["description"],
              "parameters": t["inputSchema"]}} for t in mcp_tools]
    print(f"tools from MCP server: {', '.join(t['name'] for t in mcp_tools)}")
else:
    tools = json.load(open(sys.argv[1]))
if "--runs" in sys.argv:
    n = int(sys.argv[sys.argv.index("--runs") + 1]); picks = []
    for seed in range(n):
        r = chat([{"role": "user", "content": QUESTION}], tools, seed)
        calls = r["message"].get("tool_calls") or []
        pick = calls[0]["function"]["name"] if calls else "(answered without a tool)"
        picks.append(pick)
        print(f"run {seed + 1}: {pick}", flush=True)
    print("\n" + "   ".join(f"{t}: {picks.count(t)}/{n}" for t in sorted(set(picks))))
    alone = chat([{"role": "user", "content": QUESTION}], [])["prompt_eval_count"]
    print(f"tokens sent per run: {r['prompt_eval_count']}   (the question alone: {alone})")
    sys.exit()

messages = [{"role": "user", "content": QUESTION}]
print("user         :", QUESTION)
r = chat(messages, tools)
msg = r["message"]
print(f"trip 1       : {r['prompt_eval_count']} tokens in -> model writes a call request, runs nothing")
for call in msg.get("tool_calls") or []:
    print("call request :", json.dumps(call["function"]))
messages.append(msg)
for call in msg.get("tool_calls") or []:
    out = run_tool(call)
    print("tool result  :", out.replace("\n", " | "))
    messages.append({"role": "tool", "tool_name": call["function"]["name"], "content": out})
if msg.get("tool_calls"):
    r = chat(messages, tools)
    print(f"trip 2       : {r['prompt_eval_count']} tokens in")
print("assistant    :", r["message"]["content"].strip())
if MCP:
    MCP.close()
