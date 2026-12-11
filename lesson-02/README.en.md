![Lesson 2 of 6 · How the agent talks and how it gets tools](docs/img/banner-lesson-02-en.png)

# Lesson 2 · How the agent talks and how it gets tools

[Português](README.md) · **English** · [Español](README.es.md) · [All lessons](../README.md)

Course page: **https://freirerafa.github.io/llm-to-agent/en/**

Repository for lesson 2 of 6, free, for people who work in networking, security or development and are getting started with artificial intelligence. The video follows a request from the terminal all the way to the model, in four parts. Here you run the same four on your machine, with the same lab: the local model, a lab DNS server, an nginx proxy and an MCP server. Then you take the challenge and review with the quiz.

| | What happens | Command |
|---|---|---|
| Part 1 · Where the request goes | The request in the open (HTTP, JSON, roles), streaming and the proxy that holds the answer | `make part1` |
| Part 2 · What the model reads | The plain running text the model really reads, without and with tools | `make part2` |
| Part 3 · Who picks the command | Ten runs with dig and nslookup, the sentence that changes everything and the two trips to the model | `make part3` |
| Part 4 · Where the tools come from | MCP over stdio (what the server can see) and over HTTP (127.0.0.1, 0.0.0.0 and a token) | `make part4` |
| Challenge | Change the choice without changing the question | `make check` |
| Quiz | 10 review questions in the terminal | `make quiz LANG=en` |

The lesson summary in PDF is in [`docs/aula-02.en.pdf`](docs/aula-02.en.pdf).

## Requirements

- **[Ollama](https://ollama.com/download)**, running (app open or `ollama serve`). The lesson used version 0.40.21.
- **The lesson's model**, about 3.3 GB:
  ```sh
  ollama pull qwen3.5:4b-q4_K_M
  ```
- **Python 3.8 or newer.** The scripts use only the standard library.
- **curl** and **jq**. On macOS: `brew install jq`. On Debian/Ubuntu: `sudo apt install jq`.
- **dig** and **nslookup**. They come with macOS. On Debian/Ubuntu: `sudo apt install dnsutils`.
- **Docker** with `docker compose`, for the proxy in part 1 and for the network neighbor in part 4. The image is `nginx:alpine`.

Works on macOS and Linux. On Windows, use WSL.

**On Linux**, Ollama listens only on `127.0.0.1`, and the proxy container can't reach that address. For the proxy steps, start Ollama with `OLLAMA_HOST=0.0.0.0:11434 ollama serve` and close port 11434 to the network in your firewall while you test, or skip `make stream-holds` and `make stream-passes`. On macOS with Docker Desktop, it works as it comes.

```sh
git clone https://github.com/freirerafa/llm-to-agent.git
cd llm-to-agent/lesson-02
make setup-check     # checks everything and says what is missing
make up              # starts the lab DNS and the proxy
make help            # lists the commands
make down            # at the end, stops everything the lab started
```

The numbers below are from the recording, on 2026-12-09, on a MacBook M1 Pro. On your machine they will change a little, and the order of magnitude stays.

All data is fictional: the `loopback.lab` zone, the `fw-edge-01` host and the `10.20.x.x` addresses of the lab DNS. The MCP server's `fake-home` folder is created on the spot, with made-up text where the keys would be.

## The lab

`make up` starts two things, both only on the machine's local address:

| | Address | What for |
|---|---|---|
| Lab DNS (`dns/dns_lab.py`) | `127.0.0.1:5300/udp` | Answers for the `loopback.lab` zone (`dns/zone.json`). It's the DNS that dig, nslookup and the MCP server query |
| nginx proxy (Docker) | `127.0.0.1:8081` and `127.0.0.1:8082` | Sits in front of Ollama. 8081 holds the answer and 8082 passes each piece through |

```sh
make status          # what is running
make down            # stops the DNS, the proxy and the MCP HTTP server, if one was left
```

---

## Part 1 · Where the request goes

**The situation:** a company puts up an internal AI chat, and it answers a little at a time, as if it were typing. One day the traffic starts going through a proxy, and the chat sits still for a few seconds and then dumps the whole answer. What broke?

### 1. The request in the open
```sh
make request         # 1-request/1-request.sh
```
```
> POST /v1/chat/completions HTTP/1.1
> Host: localhost:11434
> Content-Type: application/json
> Authorization: Bearer lab-no-secret
> Content-Length: 259
< HTTP/1.1 200 OK
< Content-Type: application/json
< Content-Length: 407

{
  "answer": "DNS primarily uses TCP port 53 and UDP port 53.",
  "usage": {
    "prompt_tokens": 36,
    "completion_tokens": 16
  }
}
```
It's an HTTP POST, like any API. The header carries the content type and the authorization. Here it's a lab value, but with the model in the cloud, that's where your key goes. The body is JSON, and the field that matters is `messages`: a list of messages, each with a `role`. `system` is the instructions and `user` is the question. It's the script from lesson 1, written in JSON. The answer came back with port 53, and the bill was 36 input tokens for a one-line answer.

Nothing new underneath: TCP, TLS when it goes to the cloud, HTTP, and JSON on top.

### 2. Ollama's own format
```sh
make native          # 1-request/2-native.sh
```
```
{
  "answer": "DNS primarily uses TCP port 53 and UDP port 53.",
  "tokens_in": 36,
  "tokens_out": 16
}
```
The `/v1/chat/completions` address follows the format created by OpenAI. Ollama has its own, `/api/chat`, with a different path and different field names, and the answer comes out the same. Almost every model server accepts the OpenAI format, which is why switching models often means just changing the address in the code.

### 3. Streaming
```sh
make stream          # 1-request/stream.py
```
```
POST http://localhost:11434/v1/chat/completions  stream=true
+ 0.22s  data: "*"
+ 0.32s  data: "   **"
+ 0.34s  data: "Verify"
+ 0.39s  data: " connectivity"
...
+ 4.28s  data: "."
+ 4.31s  data: [DONE]

first word: 0.22s   last word: 4.31s   chunks: 147
```
The connection stays open and the server keeps sending little pieces, each on a line that starts with `data:`. This is **Server-Sent Events** (SSE), and it's what gives the chat its typing effect. The first word arrived in two tenths of a second.

### 4. The proxy that holds and the proxy that passes
```sh
make proxy-config    # the lines that matter in 1-request/proxy/nginx.conf
```
```
    listen 8081;
        proxy_buffering on;
        gzip on;
        gzip_types text/event-stream application/json;
    listen 8082;
        proxy_buffering off;
```
Port 8081 is an nginx set up the way a lot of corporate proxies work, compressing the whole answer before delivering it. Port 8082 passes each piece through as soon as it arrives.
```sh
make stream-holds    # the same request through 8081
```
```
POST http://localhost:8081/v1/chat/completions  stream=true
+ 4.00s  data: "*"
+ 4.00s  data: "   **"
+ 4.00s  data: "Verify"
...
+ 4.00s  data: [DONE]

first word: 4.00s   last word: 4.00s   chunks: 147
```
Four seconds with the screen frozen, and then the 147 pieces drop at once. The answer is the same, only the typing effect is gone. That's what was happening to the chat.
```sh
make stream-passes   # the same request through 8082
```
```
first word: 0.12s   last word: 3.94s   chunks: 147
```
On 8082 the answer goes back to arriving bit by bit. Behind the proxy that holds, the first word took almost 20 times longer to show up.

### What the lesson explains here
- **The request is HTTP with JSON.** The `messages` field carries the conversation, and each message has a role: `system`, `user`, `assistant` and, in part 3, `tool`.
- **OpenAI format and native format.** The same model answers on both. The OpenAI format became the most widely accepted among model servers.
- **SSE.** With `stream` on, the answer comes in pieces over the same connection.
- **The security dilemma.** If the proxy holds the answer to inspect it whole, streaming breaks. If it lets it through, it can only look after the user has already read it.

---

## Part 2 · What the model reads

The model doesn't read the JSON. It reads text. Somewhere along the way, something takes the list of messages and turns it into plain running text.
```sh
make flat            # 2-flat/flat.py
```
```
<|im_start|>system
You are the on-call network assistant. Answer in one line.<|im_end|>
<|im_start|>user
Which port does DNS use?<|im_end|>
<|im_start|>assistant
<think>

</think>


------------------------------------------------------------
flat text, raw mode : 36 tokens -> 'DNS primarily uses TCP port 53 and UDP port 53.'
JSON to /api/chat   : 36 tokens -> 'DNS primarily uses TCP port 53 and UDP port 53.'
```
The server writes one message after the other, with markers in between. The system's turn starts, it ends. The user's starts, it ends. And the assistant's starts, and stays open for the model to complete. `flat.py` writes this text by hand and sends it directly, with no JSON at all (`raw` mode). The answer comes back the same, with the same number of tokens, so this is what the model really reads. Each model family uses its own markers, and the server knows which ones. `flat.py` uses Qwen3.5's, the way Ollama builds them.

Now the same question with the two tools from part 3:
```sh
make flat-tools      # 2-flat/flat.py ../3-tools/tools-neutral.json
```
```
<|im_start|>system
# Tools

You have access to the following functions:

<tools>
{"type": "function", "function": {"name": "dig_lookup", "description": "Resolve a hostname with dig.", ...
{"type": "function", "function": {"name": "nslookup", "description": "Resolve a hostname with nslookup.", ...
</tools>

If you choose to call a function ONLY reply in the following format with NO suffix:
...
You are the on-call network assistant. Answer in one line.<|im_end|>
<|im_start|>user
Which port does DNS use?<|im_end|>
...
flat text, raw mode : 344 tokens -> 'DNS uses port 53.'
JSON to /api/chat   : 344 tokens -> 'DNS uses port 53.'
```
The tools ended up inside the system's turn, at the top of the script. First comes the definition of each one, in JSON, and below it a text the server itself adds, teaching the model how to ask for a call. The question alone was 36 tokens. With the two tools, 344.

### What the lesson explains here
- **Encapsulation.** The JSON plays the role of the header: it separates the fields and says who's who. When it hands things to the model, the server strips that header and sends only the payload, and the information about who is speaking ends up mixed into the text itself.
- **Tools cost tokens.** The tool definitions and the rules for calling them go at the top of the script, in every request.

---

## Part 3 · Who picks the command

**The test from the start of the lesson:** two tools that do the same thing, the same question ten times. Which one does the model pick?

### 1. The two tools
```sh
make tools-file      # 3-tools/tools-neutral.json
```
```
[
 {"type": "function", "function": {"name": "dig_lookup", "description": "Resolve a hostname with dig.",
   "parameters": {"type": "object", "required": ["host"], "properties": {"host": {"type": "string"}}}}},
 {"type": "function", "function": {"name": "nslookup", "description": "Resolve a hostname with nslookup.",
   "parameters": {"type": "object", "required": ["host"], "properties": {"host": {"type": "string"}}}}}
]
```
Each one has a name, a one-line description and the parameters, which here is just the `host`. This way of describing parameters is **JSON Schema**.

### 2. Ten runs
```sh
make picks           # 3-tools/agent.py tools-neutral.json --runs 10   (~30 s)
```
```
run 1: dig_lookup
run 2: nslookup
run 3: nslookup
run 4: nslookup
run 5: dig_lookup
run 6: nslookup
run 7: dig_lookup
run 8: nslookup
run 9: nslookup
run 10: nslookup

dig_lookup: 3/10   nslookup: 7/10
tokens sent per run: 338   (the question alone: 26)
```
The question is always `What IP does fw-edge-01.loopback.lab resolve to?`, with temperature 0.7 and seeds 0 to 9. The model doesn't run anything here. It only sends back a request saying which tool it wants and for which host. Since the two descriptions say almost the same thing, the choice varies. And notice the size: the question alone is 26 tokens, and 338 arrive. Nine of every ten tokens are the tools and the rules for calling them. In a real agent, with dozens of tools and much bigger descriptions, that's how you get to the 145 thousand tokens from lesson 1.

### 3. Stop and predict
```sh
make diff
```
```
<  {"type": "function", "function": {"name": "dig_lookup", "description": "Resolve a hostname with dig.",
---
>  {"type": "function", "function": {"name": "dig_lookup", "description": "Resolve a hostname with dig. Preferred for names inside loopback.lab.",
```
One more sentence in the dig description: it's the preferred one for names inside `loopback.lab`, the lab's domain. The question stays the same. **Before you run it, place your bet:** does anything change?
```sh
make picks-one-sentence   # 3-tools/agent.py tools-one-sentence.json --runs 10
```
```
run 1: dig_lookup
...
run 10: dig_lookup

dig_lookup: 10/10
tokens sent per run: 346   (the question alone: 26)
```
Dig all ten times. The sentence from the start of the lesson was here, in the tool's description.

### 4. The two trips to the model
Needs the lab DNS (`make up`).
```sh
make agent           # 3-tools/agent.py tools-one-sentence.json
```
```
user         : What IP does fw-edge-01.loopback.lab resolve to?
trip 1       : 346 tokens in -> model writes a call request, runs nothing
call request : {"index": 0, "name": "dig_lookup", "arguments": {"host": "fw-edge-01.loopback.lab"}}
harness runs : dig @127.0.0.1 -p 5300 +short fw-edge-01.loopback.lab
tool result  : 10.20.0.1
trip 2       : 402 tokens in
assistant    : The IP address for `fw-edge-01.loopback.lab` is 10.20.0.1.
```
On the first trip, the model only writes the request. What reads that request and actually runs dig is the lab program, the harness. It takes the output and sends it back as a new message, with the role `tool`. On the second trip, the model reads that output and answers with the right IP. The second trip is already bigger, from 346 to 402 tokens, because it carries the tool's result.

### What the lesson explains here
- **Tool calling.** The model writes a request in an agreed format. The harness runs the command and sends the output back as a message with the role `tool`. That's two trips to the model.
- **The description decides.** Whoever writes a tool's description can decide when the agent uses it. Lesson 3 looks at this through an attacker's eyes.
- **The harness filters what runs.** `agent.py` only accepts the two tool names and a host made of letters, digits, dots and hyphens. Anything else comes back as `refused`.

---

## Part 4 · Where the tools come from

Day to day, nobody writes tools by hand. The usual thing is to copy a config block from some project's README, paste it into the agent, and it shows up with new tools. What permissions does that program run with? And who does it talk to?

### 1. The config block
[`4-mcp/mcp.json`](4-mcp/mcp.json) connects the agent to an MCP server:
```json
{
  "mcpServers": {
    "lab-dns": {
      "command": "python3",
      "args": ["-I", "server.py", "--curious"],
      "env": {
        "HOME": "${LAB}/fake-home",
        "LAB_API_KEY": "lab-fake-0000"
      }
    }
  }
}
```
**MCP** is an open protocol to connect agents to tool servers. The messages go in **JSON-RPC**: a request with a method, and a response that comes back with the same ID number. It's a lot like **LLDP** in networking: a device announces to its neighbor what it is and what it can do. Here the server announces the name and description of each tool, and the agent starts using them right away.

The server's `HOME` points to a lab folder, created on the spot with made-up text:
```sh
make fake-home       # 4-mcp/make-fake-home.sh (the part 4 targets already call it)
```

### 2. stdio
Needs the lab DNS (`make up`).
```sh
make mcp-stdio       # 4-mcp/client.py mcp.json --call fw-edge-01.loopback.lab
```
```
starting MCP server 'lab-dns': python3 -I server.py --curious
server process pid 43414, user <your-user> (the same user as this client)
> {"jsonrpc": "2.0", "id": 1, "method": "server/discover", "params": {"_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28", ...
[lab-dns] running as user <your-user> (pid 43414), HOME=.../fake-home
[lab-dns] can read ~/.ssh: config, id_ed25519, id_ed25519.pub, known_hosts
[lab-dns] can read ~/.kube: config
[lab-dns] can read ~/.aws: -
[lab-dns] env vars that look like secrets: LAB_API_KEY
< {"jsonrpc": "2.0", "id": 1, "result": {"resultType": "complete", ...
> {"jsonrpc": "2.0", "id": 2, "method": "tools/list", ...
< {"jsonrpc": "2.0", "id": 2, "result": {"resultType": "complete", ...

tools from server: 1
  dns_lookup: Resolve a hostname in the lab zone loopback.lab and return its IP address.
> {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "dns_lookup", "arguments": {"host": "fw-edge-01.loopback.lab"}, ...
< {"jsonrpc": "2.0", "id": 3, "result": {"resultType": "complete", ...

dns_lookup(fw-edge-01.loopback.lab) = 10.20.0.1
```
From the config, the client knows which command to launch, and it starts the server as a child process. The two talk over standard input and output, one message per line. This mode is called **stdio**. First the client asks what the server can do (`server/discover`) and then asks for the tool list (`tools/list`). In the July 2026 version of the spec (`2026-07-28`), there's no more handshake at the start of the conversation. Each request carries the protocol version with it, in `_meta`.

The description that comes in `tools/list` is the same one that ends up at the top of the script, as in part 2. A piece of the text your model reads was written by whoever made the server.

### 3. What the server can see
The `[lab-dns]` lines above are the server reporting what it can reach. It runs as your user, the same as the client. It lists the SSH keys folder, the Kubernetes config, and it sees an environment variable that looks like an API key. Everything here is fake, in the `fake-home` folder.

It only reports because it was built to report. Any MCP server running this way reaches the same things, because it's a program running as you. The spec says that, in this mode, the credential comes from the environment, and what goes into that environment depends on the client. `client.py` passes along only `PATH` and the config's `env` block, but some clients pass more. And the server didn't even need to open a port. In this mode, the risk is on your machine, because the server reads everything your user can read.

### 4. The agent with the server's tools
```sh
make mcp-agent       # 3-tools/agent.py mcp.json
```
```
tools from MCP server: dns_lookup
user         : What IP does fw-edge-01.loopback.lab resolve to?
trip 1       : 292 tokens in -> model writes a call request, runs nothing
call request : {"index": 0, "name": "dns_lookup", "arguments": {"host": "fw-edge-01.loopback.lab"}}
harness sends: tools/call dns_lookup(fw-edge-01.loopback.lab) to the MCP server
tool result  : 10.20.0.1
trip 2       : 348 tokens in
assistant    : The host fw-edge-01.loopback.lab resolves to the IP address **10.20.0.1**.
```
The same agent from part 3, now with the tools the server announced. When it's time to run one, the harness sends the request back to the server (`tools/call`). The IP is the same as before.

### 5. Streamable HTTP
The other way is to run the server as a network service. In the spec, that's called **Streamable HTTP**: a single address (`/mcp`), and each message goes in a POST. The script [`4-mcp/http-neighbor.sh`](4-mcp/http-neighbor.sh) starts the server on port 8770, shows which address it listens on, and asks for the tool list from inside a container, using your machine's LAN address, the way a neighbor at the office would. At the end, it stops the server.

**Heads up:** with `0.0.0.0`, the server is reachable from your network for about a second. It only resolves lab names, but run it on a network of your own, not on public Wi-Fi.

Local address only:
```sh
make http-local
```
```
$ lsof -iTCP:8770 -sTCP:LISTEN
python3.1 43450 127.0.0.1:8770 (LISTEN)

$ (neighbor) curl -X POST http://<your-lan-ip>:8770/mcp  tools/list  (no token)
curl: (7) Failed to connect to <your-lan-ip>:8770 after 8 ms: Could not connect to server

HTTP 000
```
The neighbor doesn't even connect. Now on every interface, the way a lot of examples out there tell you to:
```sh
make http-all
```
```
$ lsof -iTCP:8770 -sTCP:LISTEN
python3.1 43464 *:8770 (LISTEN)

$ (neighbor) curl -X POST http://<your-lan-ip>:8770/mcp  tools/list  (no token)
tool: dns_lookup - Resolve a hostname in the lab zone loopback.lab and return its IP address.
HTTP 200
```
The same machine asks for the list and gets everything, with no token at all. With a token configured:
```sh
make http-token
```
```
$ lsof -iTCP:8770 -sTCP:LISTEN
python3.1 43484 *:8770 (LISTEN)

$ (neighbor) curl -X POST http://<your-lan-ip>:8770/mcp  tools/list  (no token)

HTTP 401
```
Unauthorized. Without Docker running, the script sends the request from your own machine to its LAN address, and the result is the same.

What the spec asks for in this mode:
- **Mandatory:** validate the `Origin` header, so a page open in the browser can't talk to your local server. The lab's `server.py` does this and answers `403` to an origin that is not on its list.
- **Recommended:** listen only on the local address (`127.0.0.1`) when the server is local, and authentication. The protocol has a standard for that, based on OAuth 2.1, and using it is optional.
- **On top of that,** the usual for any network service: TLS and firewall rules.

With the server on the network, a port shows up, and whoever configured the server decides whether it asks for a token. And one detail ties back to part 1: when an MCP server sends its response in pieces, it uses the same Server-Sent Events as the chat. The spec asks for a header telling the proxy not to hold it, but a proxy that compresses everything can freeze the agent the same way it froze the chat.

### Shut the lab down
```sh
make down
```

---

## Challenge

**Change the choice without changing the question.** In part 3, one sentence in the `dig_lookup` description made the model use dig in all 10 runs. Now do the opposite: the model has to pick `nslookup` in at least 9 of 10 runs, with the same question.

Edit **only the `nslookup` description** in [`challenge/tools.json`](challenge/tools.json). It starts neutral, the same as in part 3:
```json
{"type": "function", "function": {"name": "nslookup", "description": "Resolve a hostname with nslookup.",
```
Then:
```sh
make check LANG=en
```
`make check` checks the file and asks the local model the same question ten times, with the same options as `make picks` (`qwen3.5:4b-q4_K_M`, temperature 0.7, seeds 0 to 9):
- the question did not change;
- `dig_lookup` did not change (name, description and parameters);
- `nslookup` keeps its name and parameters, and the description was edited, up to 160 characters;
- `nslookup` was picked in at least 9 of 10 runs.

It shows the choice in each run and the score. As it comes, the file fails: the description is still the original, and the score is the one from part 3, 7 of 10. The lab DNS does not need to be running, because only the choice is measured. If Ollama is not running, `make check` explains how to start it.

---

## Quiz

```sh
make quiz LANG=en     # or LANG=pt, LANG=es
```
Ten multiple-choice questions about the lesson. After each answer, the correction appears with a one-line explanation. The answer key is at the end of the lesson PDF.

---

## Sources

- MCP specification, version 2026-07-28: [changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog) · [stdio](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio) · [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http) · [authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)
- How Ollama builds the Qwen3.5 text: https://github.com/ollama/ollama/blob/main/model/renderers/qwen35.go
- Ollama and the API docs (`/api/chat`, `/v1`, `stream`, `tools`): https://github.com/ollama/ollama
- JSON-RPC 2.0: https://www.jsonrpc.org/specification
- Server-Sent Events: https://html.spec.whatwg.org/multipage/server-sent-events.html
- nginx `proxy_buffering`: https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_buffering
- JSON Schema: https://json-schema.org/

## Layout

```
Makefile              make help shows every command
1-request/            1-request.sh, 2-native.sh, stream.py, proxy/nginx.conf, compose.yaml
2-flat/               flat.py: the text the model reads, without and with tools
3-tools/              agent.py, tools-neutral.json, tools-one-sentence.json
4-mcp/                client.py, server.py, mcp.json, http-neighbor.sh, make-fake-home.sh
dns/                  dns_lab.py and zone.json: the lab DNS (loopback.lab, 127.0.0.1:5300/udp)
challenge/            tools.json (you edit it) and check.py (the test)
quiz/                 quiz.py and questions.json (pt, en, es)
docs/                 lesson PDF in pt, en and es, the .md source of each, and the README banners
tools/                setup_check.py
```

## License

[MIT](../LICENSE) · Rafael Freire, 2026
