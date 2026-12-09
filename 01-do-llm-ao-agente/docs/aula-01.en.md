# Lesson 1 · From LLM to agent

<p class="sub">Summary of lesson 1 of 6 · Rafael Freire · the commands run in the lesson's repository (<code>make help</code>)</p>

> **The idea of the lesson:** the model is a function. Text in, text out. Everything you know as "the AI" is a program around it.

## Experiment 1 · The model with no internet

**Sandra's ticket (security):** can we run AI on an isolated network?

```
ollama run qwen3.5:4b-q4_K_M --verbose "In two sentences: why would a security team ..."
python3 exp1-next-token/next.py "The firewall blocked the"
```

- With Wi-Fi off, ping does not go out and the web chat does not load. The 3.3 GB model on disk answers, with **0 outbound connections**.
- Question and answer: almost **100 tokens** (30 in).
- `next.py` shows the chance of each next piece: `connection` 13%, `request` 9%, `traffic` 6%. Then `to` 32%, `the` 58%... and out comes "The firewall blocked the connection to the server."
- On the log line `[UFW`, it bets on `BLOCK` at 72%. Nobody wrote that rule: it saw enough logs in training.

**Concepts:** next token and chance · temperature (in normal use it draws among the top ones, which is why the same question gets different answers) · parameters (about 4 billion numbers) and neural network · trained once, with a cutoff date, like factory firmware · the chat as a `SYSTEM / USER / ASSISTANT` script (system prompt) · open model, LLM vs SLM · prompt and token · likely is not true.

## Experiment 2 · The tokenizer eats the log

**Vlad's ticket (networking):** 2 GB of firewall logs, and the AI choked.

```
make exp2         # count.py and count_a.py
make exp2-log     # gen_log.py 400 and measure_log.py
```

| Sample | Characters | Tokens (local model) | Characters per token |
|---|---|---|---|
| The firewall blocked the connection. | 36 | 6 | 6.0 |
| Firewall syslog line | 178 | 116 | 1.5 |
| IPv6 `2001:db8:85a3::8a2e:370:7334` | 28 | 26 | 1.1 |
| SHA-256 | 64 | 54 | 1.2 |

- **Counting letters fails:** "how many 'a' in this hash?" In 5 runs: 4, 2, 2, 0, 3. In 20, it was right 3 times (the answer is 3). It sees pieces like `acf` and `eda`, not letters.
- **Vlad's math:** 117 tokens per log line. 2 GB ≈ 1.45 billion tokens ≈ 5,531 reads of the 256K-token window.

**Concepts:** token and tokenizer · everything is counted in tokens (limit, price, time) · logs, IPv6 and hashes yield 4 to 5 times less than plain text.

## Experiment 3 · The model does not remember you

**Debora's ticket (development):** she gave the rules at the start of the chat, and the assistant forgot them.

```
sh exp3-history/1-tell.sh     # "My name is Debora ... Reply ok."   -> ok              (30 tokens)
sh exp3-history/2-ask.sh      # "What is my name?"                  -> does not know   (17 tokens)
sh exp3-history/3-history.sh  # history + question                  -> Your name is Debora. (46 tokens)
python3 exp3-history/turns.py        # 20 turns, full window
python3 exp3-history/turns.py 512    # 20 turns, 512-token window
```

- Each call is **stateless**. A chat seems to remember because it re-sends the history: the input goes from 17 to 46 tokens.
- In 20 short questions, the input goes from **37 to 1,115 tokens**.
- Rule on turn 1: maintenance "Sunday at 03:00". On turn 20, with the full window: **"Sunday at 03:00"**. With a 512-token window: Ollama cuts the oldest messages, the rule goes out, and the answer becomes **"Friday, October 25th"**, invented and said with confidence.

**Concepts:** stateless (like HTTP, the cookie goes with every request) · history · context window · cutting (Ollama) and compaction (agent tools) · hallucination · memory is a file (`AGENTS.md`), put at the top of the script every session.

## Experiment 4 · The same task on three steps

**Task:** does the lab server's TLS certificate expire in the next 30 days?

```
make exp4-up      # 12-day certificate + nginx on 127.0.0.1:8443
make exp4-agent   # agent rules: only openssl, echo and date
make exp4-check   # the same command, by hand
```

| Step | What it did | Result |
|---|---|---|
| Web chat | Explained how to check with `openssl` | Did not touch the server; tokens not visible |
| Terminal agent | Ran `openssl s_client ... -checkend 2592000` | Expires on Dec 20, **12 days**; noticed it is self-signed; ≈ **150 thousand tokens** in 2 trips to the model, for a question of about 20 |
| Agent that works on its own | Refused `localhost` (it runs elsewhere), read the certificate file | The same 12 days; check scheduled every Monday |

**The ladder:** LLM (the model) → harness (the program around it: tools, context, loop) → framework (a library to build your own harness) → agent (model + tools + instructions + goal) → agentic (degree of autonomy).

**Tool call:** the model writes a request ("I want to run this command"), the harness runs it and returns the output as a new line, and the model answers on the second trip. Agent loop: gather context, act, verify, repeat.

## Challenge

Make the local model remember **three facts** by building the history, **without repeating them in the question**: the host `portal.loopback.lab`, the TLS port `8443` and maintenance on Sunday at 03:00. Edit `build_messages()` in `challenge/solution.py` and run `make check LANG=en`. The test checks that the history has earlier messages, that the final question does not repeat the facts and that the answer contains all three.

<!-- QUIZ -->
