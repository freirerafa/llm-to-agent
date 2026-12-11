"""Part 2 · Shows the flat text the model actually reads. Builds it by hand (Qwen3.5 layout, as rendered by Ollama),
sends it in raw mode, and compares with the same request sent as JSON to /api/chat.
Same answer and same token count on both lines = this text is what the model reads.
Usage: python3 flat.py                              no tools
       python3 flat.py ../3-tools/tools-neutral.json  with the two tools of part 3"""
import json, sys, urllib.request
MODEL = "qwen3.5:4b-q4_K_M"
SYSTEM = "You are the on-call network assistant. Answer in one line."
USER = "Which port does DNS use?"
POSTAMBLE = """
</tools>

If you choose to call a function ONLY reply in the following format with NO suffix:

<tool_call>
<function=example_function_name>
<parameter=example_parameter_1>
value_1
</parameter>
<parameter=example_parameter_2>
This is the value for the second parameter
that can span
multiple lines
</parameter>
</function>
</tool_call>

<IMPORTANT>
Reminder:
- Function calls MUST follow the specified format: an inner <function=...></function> block must be nested within <tool_call></tool_call> XML tags
- Required parameters MUST be specified
- You may provide optional reasoning for your function call in natural language BEFORE the function call, but NOT after
- If there is no function call available, answer the question like normal with your current knowledge and do not tell the user about function calls
</IMPORTANT>"""

def post(path, body):
    req = urllib.request.Request("http://localhost:11434" + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))

def flat(system, user, tools):
    s = "<|im_start|>system\n"
    if tools:
        s += "# Tools\n\nYou have access to the following functions:\n\n<tools>"
        for t in tools:
            s += "\n" + json.dumps(t, separators=(", ", ": "))
        s += POSTAMBLE + "\n\n" + system
    else:
        s += system
    s += "<|im_end|>\n<|im_start|>user\n" + user + "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
    return s

tools = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else []
text = flat(SYSTEM, USER, tools)
print(text, end="\n" + "-" * 60 + "\n")
raw = post("/api/generate", {"model": MODEL, "raw": True, "stream": False, "prompt": text, "options": {"temperature": 0}})
chat = post("/api/chat", {"model": MODEL, "stream": False, "think": False, "options": {"temperature": 0},
                          "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": USER}],
                          **({"tools": tools} if tools else {})})
print(f"flat text, raw mode : {raw['prompt_eval_count']} tokens -> {raw['response'].strip()[:70]!r}")
print(f"JSON to /api/chat   : {chat['prompt_eval_count']} tokens -> {(chat['message'].get('content') or str(chat['message'].get('tool_calls')))[:70]!r}")
