# Lesson 2 · How the agent talks and how it gets tools

<p class="sub">Summary of lesson 2 of 6 · Rafael Freire · the commands run in the repository's <code>lesson-02</code> folder (<code>make help</code>)</p>

> **The idea of the lesson:** the request to the model is HTTP with JSON, the model reads plain running text, and whoever writes a tool's description decides when it gets used.

## Part 1 · Where the request goes

**The situation:** the internal chat answered bit by bit. Once the traffic went through a proxy, it sat still for seconds and dumped everything at once.

```
make request        # curl to /v1/chat/completions: headers, messages with system and user
make native         # the same question at /api/chat, Ollama's format
make stream         # streaming straight to the model
make stream-holds   # through the proxy that holds (:8081)
make stream-passes  # through the proxy that passes (:8082)
```

- It's an **HTTP POST**. The header carries the content type and the authorization (in the cloud, your key). The body carries the JSON with the `messages` field, a list where each message has a role: `system` (instructions) and `user` (the question). Answer: port 53, with **36 input tokens**.
- The `/v1` format is OpenAI's. Ollama's `/api/chat` has a different path and different fields, and the answer comes out the same.
- With `stream`, the connection stays open and pieces arrive on `data:` lines. That's **Server-Sent Events** (SSE). First word in **0.22 s**.

| Path | First word | Last | Pieces |
|---|---|---|---|
| Straight to the model | 0.22 s | 4.31 s | 147 |
| Proxy that holds (:8081, buffer + gzip) | **4.00 s** | 4.00 s | 147, all at once |
| Proxy that passes (:8082, no buffer) | 0.12 s | 3.94 s | 147 |

**Concepts:** HTTP request with JSON · `messages` and roles (`system`, `user`, `assistant`, `tool`) · OpenAI format vs native · SSE · the proxy dilemma: if it holds to inspect, streaming breaks (almost 20 times longer to the first word), and if it passes, it only looks after the user has read.

## Part 2 · What the model reads

```
make flat           # the running text, written by hand and sent in raw mode
make flat-tools     # the same, with the two tools from part 3
```

- The server turns the JSON into a text with markers: `<|im_start|>system ... <|im_end|>`, then `user`, then `assistant` left open for the model to complete. Each model family has its own markers.
- The text written by hand and sent directly gave the same answer, with the same tokens: **36 = 36**. That's what the model reads.
- With two tools, they go **at the top, inside the system's turn**: the definition of each one in JSON and a text from the server teaching the model how to ask for a call. From **36 to 344 tokens**.

**Concepts:** encapsulation (the JSON is the header, the server delivers only the payload, and who is speaking gets mixed into the text) · tools cost tokens, in every request.

## Part 3 · Who picks the command

```
make picks                # 10 runs, neutral descriptions
make diff                 # the extra sentence in the dig description
make picks-one-sentence   # 10 runs after the sentence
make agent                # one full run, the two trips
```

| Tools | dig | nslookup | Tokens per run |
|---|---|---|---|
| Neutral descriptions ("Resolve a hostname with ...") | 3/10 | 7/10 | 338 (the question alone: 26) |
| dig with "Preferred for names inside loopback.lab." | **10/10** | 0/10 | 346 |

- Same question, temperature 0.7, seeds 0 to 9. The model runs nothing: it sends back a request with the tool and the host.
- **Nine of every ten tokens** reaching the model are the tools and the calling rules.
- **The two trips:** on the first (346 tokens), the model writes `dig_lookup(fw-edge-01.loopback.lab)`. The harness runs `dig @127.0.0.1 -p 5300 +short ...`, gets `10.20.0.1` and sends it back as a message with the role `tool`. On the second (402 tokens), the model answers with the IP.

**Concepts:** JSON Schema · tool calling · harness · the description decides the choice (in lesson 3, through an attacker's eyes).

## Part 4 · Where the tools come from

```
make mcp-stdio      # MCP client and server over stdio, every JSON-RPC message
make mcp-agent      # the part 3 agent with the server's tools
make http-local     # HTTP server on 127.0.0.1, the neighbor tries
make http-all       # on 0.0.0.0, no token
make http-token     # on 0.0.0.0, with a token
```

- **MCP** is an open protocol to connect agents to tool servers, with messages in **JSON-RPC**. Like LLDP, the server announces what it can do: `server/discover`, then `tools/list`. In the July 2026 version there's no handshake at the start, and each request carries the protocol version.
- **stdio:** the client starts the server as a child process, **as your user**. The lab server listed `~/.ssh` and `~/.kube` and saw `LAB_API_KEY`, all fake in `fake-home`. In this mode the credential comes from the environment, and what goes into it depends on the client. The risk is on your machine.
- The description that comes in `tools/list` goes to the top of the script. Whoever made the server wrote a piece of the text the model reads.

| Streamable HTTP (one address, one POST per message) | The neighbor on the network |
|---|---|
| Listening on `127.0.0.1:8770` | Can't connect (`HTTP 000`) |
| Listening on `*:8770`, no token | Gets the list (`HTTP 200`) |
| Listening on `*:8770`, with a token | `HTTP 401` |

**What the spec asks for over HTTP:** validating the `Origin` header is the only mandatory point. It recommends listening only on the local address when the server is local, and authentication (a standard based on OAuth 2.1, optional). On top of that, TLS and firewall. The response in pieces uses the same SSE, and a proxy that compresses everything can freeze the agent the way it froze the chat.

## Challenge

**Change the choice without changing the question.** Edit only the `nslookup` description in `challenge/tools.json` (up to 160 characters) so the model picks `nslookup` in at least **9 of 10** runs. Run `make check`. The test checks that the question and `dig_lookup` did not change, makes the 10 runs with the same options as `make picks` and shows the score. As it comes, the file fails with 7 of 10.

<!-- QUIZ -->
