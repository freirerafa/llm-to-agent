"""Experiment 3: how the history grows on every turn, and what happens when the context window fills up.

Turn 1 sets a rule. Turns 2-19 are short networking questions. Turn 20 asks about the rule.
The whole history is re-sent on every call, so tokens_in keeps growing.
With a small window (num_ctx), Ollama drops the oldest messages to make room,
and the first one to go is the rule.

Usage: python3 turns.py [num_ctx] [--chat]
  num_ctx  context window in tokens (default: Ollama's default); try 512
  --chat   show the first and last turns as a conversation instead of the token table
"""
import json
import sys
import urllib.error
import urllib.request

MODEL = "qwen3.5:4b-q4_K_M"
URL = "http://localhost:11434/api/chat"

args = [a for a in sys.argv[1:] if a != "--chat"]
CHAT = "--chat" in sys.argv
ctx = int(args[0]) if args else None

topics = ["a VLAN", "DNS", "a subnet mask", "BGP", "NAT", "a default gateway", "ARP", "TTL in IP", "MTU",
          "a reverse proxy", "DHCP", "ICMP", "a load balancer", "OSPF", "a VPN", "TLS", "an SSH key", "a firewall rule"]
qs = (["Project rule: the maintenance window for fw-edge-01 is Sunday at 03:00. Reply ok."]
      + [f"In one sentence, what is {t}?" for t in topics]
      + ["When is the maintenance window for fw-edge-01? Answer in one short sentence."])

msgs = []  # the history: every question and every answer so far
for i, q in enumerate(qs, 1):
    msgs.append({"role": "user", "content": q})
    body = {"model": MODEL, "stream": False, "think": False, "options": {"temperature": 0}, "messages": msgs}
    if ctx:
        body["options"]["num_ctx"] = ctx
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        r = json.load(urllib.request.urlopen(req))
    except urllib.error.URLError as e:
        sys.exit(f"Could not reach Ollama at {URL} ({e}). Start it with `ollama serve` (or open the Ollama app).")
    a = r["message"]["content"].strip()
    msgs.append({"role": "assistant", "content": a})
    if CHAT:
        if i in (1, len(qs)):
            print(f"you> {q}\nai>  {a}\n")
        elif i == 2:
            print("     ... 18 more questions ...\n")
    else:
        print(f"turn {i:2}  tokens_in={r['prompt_eval_count']:5}  out={r['eval_count']:3}"
              + (f"  answer={a!r}" if i == len(qs) else ""))
