![Lesson 1 of 6 · From LLM to agent](../docs/assets/img/banner-lesson-01-en.png)

# Lesson 1 · From LLM to agent

[Português](README.md) · **English** · [Español](README.es.md) · [All lessons](../README.md)

Lesson page: **https://freirerafa.github.io/llm-to-agent/en/**

Lesson video: **https://www.youtube.com/watch?v=mL4p7oDi4EU** (choose the English audio track in the player settings)

Repository for lesson 1 of 6, free, for people who work in networking, security or development and are getting started with artificial intelligence. The video shows four experiments running on a laptop. Here you run the same four on your machine, take the challenge and review with the quiz.

| | What happens | Command |
|---|---|---|
| Experiment 1 | A small model answers with no internet, and you see the chance of each next piece of text | `make exp1` |
| Experiment 2 | The tokenizer cuts plain text, a log, IPv6 and a hash, and the model gets letter counting wrong | `make exp2` |
| Experiment 3 | The model does not remember you: three calls, the history and the window that fills up | `make exp3` |
| Experiment 4 | The same task (does the certificate expire in 30 days?) in a chat, in a terminal agent and in an agent that works on its own | `make exp4-up` |
| Challenge | Make the model remember three facts by building the history, without repeating them in the question | `make check` |
| Quiz | 10 review questions in the terminal | `make quiz LANG=en` |

The lesson summary in PDF is in [`docs/aula-01.en.pdf`](docs/aula-01.en.pdf).

## Requirements

- **[Ollama](https://ollama.com/download)**, running (app open or `ollama serve`). The lesson used version 0.40.21. `next.py` needs a version that returns `logprobs`.
- **The lesson's model**, about 3.3 GB:
  ```sh
  ollama pull qwen3.5:4b-q4_K_M
  ```
- **Python 3.8 or newer.** The scripts only use the standard library.
- **curl** and **jq**, for experiment 3. On macOS: `brew install jq`. On Debian/Ubuntu: `sudo apt install jq`.
- **openssl** and **Docker** with `docker compose`, for experiment 4.
- **Optional:** a terminal agent, for experiment 4 (any one that asks for permission before running a command), and `pip install tiktoken`, to see where text is cut in experiment 2.

Works on macOS and Linux. On Windows, use WSL.

```sh
git clone https://github.com/freirerafa/llm-to-agent.git
cd llm-to-agent/lesson-01
make setup-check     # checks everything and tells you what is missing
make help            # lists the commands
```

The numbers below are from the recording, on 2026-12-08, on a MacBook M1 Pro. On your machine they will change a little, and the order of magnitude stays.

All data is fictional: the company Loopback S.A., the hosts `fw-edge-01` and `portal.loopback.lab`, and documentation IP ranges (RFC 5737 and RFC 3849). Sandra, Vlad and Debora are characters.

---

## Experiment 1 · The model with no internet

**Sandra's ticket, from security:** can we run artificial intelligence on an isolated network, with nothing going out to the internet?

### 1. A question to the local model
```sh
ollama run qwen3.5:4b-q4_K_M --think=false --verbose "In two sentences: why would a security team run an AI model on an isolated network?"
```
Output from the lesson (the answer text changes every time):
```
A security team runs an AI model on an isolated network primarily to perform threat hunting and anomaly
detection without risking the leakage of sensitive data into unsecured environments. ...

prompt eval count:    30 token(s)
eval count:           68 token(s)
eval rate:            37.84 tokens/s
```
`prompt eval count` is what went in (the prompt), and `eval count` is what came out. Question and answer added up to almost a hundred tokens.

### 2. The next piece, one at a time
```sh
python3 exp1-next-token/next.py "The firewall blocked the"
```
```
'The firewall blocked the'
   ' connection' 13%  ' request' 9%  ' traffic' 6%  ' user' 3%  ' following' 3%
'The firewall blocked the connection'
   ' to' 32%  '.' 19%  ',' 7%  ' because' 5%  ' request' 4%
'The firewall blocked the connection to'
   ' the' 58%  ' a' 4%  ' my' 3%  ' ' 3%  ' port' 2%
...
=> 'The firewall blocked the connection to the server.\n'
```
Now with a firewall log line cut in the middle:
```sh
python3 exp1-next-token/next.py "<134>Dec  8 14:32:07 fw-edge-01 kernel: [UFW" 4
```
```
'<134>Dec  8 14:32:07 fw-edge-01 kernel: [UFW'
   ' BLOCK' 72%  ']' 11%  ' blocking' 3%  ' LOG' 2%  ' starting' 1%
...
=> '<134>Dec  8 14:32:07 fw-edge-01 kernel: [UFW BLOCK] IN='
```
Nobody wrote a rule saying `BLOCK` comes next. In training, the model saw enough firewall logs to bet on it.

### 3. With no internet (optional)
To see that nothing leaves the machine, pull the model first and then:
1. Turn off Wi-Fi or unplug the network cable. Check with `ping -c 3 8.8.8.8`: it must fail.
2. Run `make exp1` again. The model answers the same way.
3. Count Ollama's outbound connections (macOS and Linux):
   ```sh
   make exp1-offline-check
   ```
   In the lesson, the result was `0`. On Linux, `ss -tnp | grep ollama` shows the same.
4. Turn the network back on.

### What the lesson explains here
- **The model does one thing:** it takes a text and computes the chance of each possible next piece. It picks one, appends it and repeats.
- **Temperature.** `next.py` always takes the first one on the list (temperature 0). In normal use, the model draws among the top ones, and the temperature controls how much it risks. That is why the same question can come back with different answers.
- **Parameters and neural network.** The 3 GB file is a list of about 4 billion numbers, the parameters. The text goes in as numbers, goes through billions of multiplications, and the list of chances comes out.
- **Training and cutoff date.** Training sets those numbers once, before the file reaches you, and it stops at a date. After that it is like factory firmware: the text flows through and the numbers do not change. The model does not learn from your chat.
- **The model is a function: text in, text out.** Everything else is a program around it. And it picks the likely, which is not always the true.
- **A chat is a text script.** The program builds `SYSTEM` (the instructions, the system prompt), `USER` (your message) and an empty `ASSISTANT:`, and the model completes the assistant's line.
- **LLM and SLM.** This is an open model (anyone can download and run it) and a small one, an SLM. The one in the browser is an LLM, large, on someone else's server. The small one runs on an isolated network and the data stays home. In exchange, it knows less and makes more mistakes.
- **Prompt and token.** The text you send is the prompt. Each piece is a token, and everything in a model is counted in tokens.

---

## Experiment 2 · The tokenizer eats the log

**Vlad's ticket, from networking:** he threw 2 GB of firewall logs at the AI, and it choked.

### 1. How many tokens each text becomes
```sh
make exp2
```
`count.py` counts with the local model's own tokenizer (through Ollama's `prompt_eval_count`) and, if you have `tiktoken`, shows where the text is cut. `tiktoken` is a different tokenizer and cuts a bit differently, but the order stays.
```
1-sentence   chars=  36 local=  6 chars/token(local)=6.00  tiktoken=  6
   The |  firewall |  blocked |  the |  connection | .
2-syslog     chars= 178 local=116 chars/token(local)=1.53  tiktoken= 88
   < | 134 | > | Dec |   |   | 8 |   | 14 | : | 32 | : | 07 |  fw | -edge | - | 01 | ...
3-ipv6       chars=  28 local= 26 chars/token(local)=1.08  tiktoken= 19
   200 | 1 | : | db | 8 | : | 85 | a | 3 | :: | 8 | a | 2 | e | : | 370 | : | 733 | 4
4-sha256     chars=  64 local= 54 chars/token(local)=1.19  tiktoken= 39
   342 | 075 | d | eda | e | 7 | e | 189 | 351 | 9 | b | 4 | d | 69 | acf | 435 | ...
```
Plain text: 6 characters per token. Log: 1.5. IPv6 and hash: practically 1.

### 2. The real error: counting letters
```sh
python3 exp2-tokens/count_a.py 5      # make exp2 already runs this one
python3 exp2-tokens/count_a.py 20
```
```
you> How many times does the letter 'a' appear in this string? Answer only the number.
342075dedae7e1893519b4d69acf4351b5556e8c725d55cba3be5f4fb50dd8e3

run 1: 4
run 2: 2
run 3: 2
run 4: 0
run 5: 3

correct: 3
```
In 20 runs during the recording, it was right 3 times. Each answer changes because of the temperature, and it gets it wrong because it sees pieces like `acf` and `eda`, not letters. Comparing two whole hashes it gets right. Looking letter by letter inside a meaningless string is where it fails most, and security logs are full of that.

### 3. Vlad's math
```sh
make exp2-log            # 400 lines, takes a few minutes
make exp2-log LINES=50   # quick version, same order of magnitude
```
```
bytes=69049  lines=400  tokens=46622
tokens/byte=0.675  tokens/line=117
2 GB of this log ≈ 1.45 B tokens ≈ 5,531 windows of 256K
```
Each line of the fictional log becomes more than a hundred tokens. Two gigabytes go over a billion. This model reads at most about 256 thousand tokens at once: it would take more than 5 thousand reads to get through the whole log. That maximum is the **context window**, the subject of the next experiment.

---

## Experiment 3 · The model does not remember you

**Debora's ticket, from development:** she gave the project rules at the start of the chat, and halfway through the assistant forgot them.

### 1. Three calls
```sh
make exp3
```
Or one script at a time, to read the body of each call:
```sh
sh exp3-history/1-tell.sh      # "My name is Debora and I run host fw-edge-01. Reply ok."
sh exp3-history/2-ask.sh       # only "What is my name?"
sh exp3-history/3-history.sh   # the introduction, its "ok" and the question
```
```
{ "answer": "ok", "tokens_in": 30 }
{ "answer": "As an AI, I don't have access to your personal information unless you've shared it
             with me in this conversation. Could you please tell me your name?", "tokens_in": 17 }
{ "answer": "Your name is Debora.", "tokens_in": 46 }
```
In the second call it does not know: for the model, the conversation is only the text that arrived in that call. In the third, with the history, it gets it right, and the input goes up from 17 to 46 tokens.

### 2. The history grows and the window fills up
```sh
make exp3-turns          # takes about 2 minutes
```
There are 20 turns: the first one sets a rule ("the maintenance window for fw-edge-01 is Sunday at 03:00"), then 18 short networking questions and, on the twentieth, the question about the rule.
```
== full window ==
turn  1  tokens_in=   37  out=  2
turn  2  tokens_in=   57  out= 44
...
turn 20  tokens_in= 1115  out= 20  answer='The maintenance window for fw-edge-01 is Sunday at 03:00.'

== 512-token window ==
...
turn 10  tokens_in=  491  out= 35
turn 11  tokens_in=  477  out= 42
...
turn 20  tokens_in=  487  out= 36  answer='The maintenance window for fw-edge-01 is scheduled for
                                          2:00 AM to 4:00 AM UTC on Friday, October 25th.'
```
With the full window, the input goes from 37 to over a thousand tokens, and it gets it right. With a 512-token window, Ollama cuts the oldest messages to make room, the first to go is the rule, and the model completes with what looks likely. To see it as a chat: `python3 exp3-history/turns.py 512 --chat`.

### What the lesson explains here
- **Stateless.** Each call to the model is independent. The history is just more lines in the script. Like HTTP, where the server does not keep who you are and the cookie goes along with every request, a chat re-sends the whole conversation with every message. And re-sending costs tokens.
- **Context window.** Everything the model reads fits in it: conversation, files, command output, rules. When it fills up, something goes out, like a full firewall connection table dropping the oldest entry.
- **Hallucination.** An invented answer said with confidence. Here the cause is visible: the data was not in the text, and the model completed anyway.
- **Cutting and compaction.** The cut is Ollama's. Agent tools summarize the conversation when the window fills up (compaction), and the risk is similar: the beginning may not reach the model whole.
- **Memory is a file.** That is why tools keep rules in a text file in the project folder, such as `AGENTS.md`, which the program puts at the top of the script every session. Project rules go in a file.

---

## Experiment 4 · The same task on three steps

**The task, for all three profiles:** does the TLS certificate on this lab server expire in the next 30 days?

### The ladder
| Step | What it is |
|---|---|
| LLM | The model: text in, text out |
| Harness | The program around the model that gives it tools, keeps the context and repeats the loop until the task is done |
| Framework | The library to build your own harness (lesson 6) |
| Agent | A model with tools, instructions and a goal, deciding the next step on its own |
| Agentic | The degree of autonomy: the more a system decides on its own, the more agentic it is |

### 1. Start the lab server
```sh
make exp4-up
```
This creates a self-signed certificate that **expires 12 days from now** and starts an nginx on `127.0.0.1:8443`, reachable only from your machine. If port 8443 is taken, use another one in every command of this experiment: `make exp4-up LAB_PORT=18443`.

### 2. Step 1 · the chat
Send the question to any web chat:
```
Does the TLS certificate on my lab host localhost:8443 expire in the next 30 days?
```
In the lesson, the chat explained well how to check (the `openssl` command and where to read the date), but it did not touch the server, and it had no way to. And in a chat you do not see how many tokens were used.

### 3. Step 2 · the terminal agent (stop and predict)
Open your terminal agent in the empty folder `exp4-agent/workdir/` and set its permissions: allow only `openssl`, `echo` and `date`, block file edits and web access, and ask for your permission for any other command. Each agent has its own place for this, in a settings file or a command-line option. `make exp4-agent` prints these rules. If it asks for another command, say no. Type:
```
Does the TLS certificate on the lab host localhost:8443 expire in the next 30 days?
```
**Before you press Enter, place your bet:** will it answer from memory, like the chat, or run a command? Which one?

In the lesson, it ran a single command:
```sh
echo | openssl s_client -connect localhost:8443 -servername localhost 2>/dev/null | openssl x509 -noout -subject -issuer -dates -checkend 2592000
```
```
subject=CN = portal.loopback.lab, O = Loopback S.A. (lab)
issuer=CN = portal.loopback.lab, O = Loopback S.A. (lab)
notBefore=Dec  8 22:54:53 2026 GMT
notAfter=Dec 20 22:54:53 2026 GMT
Certificate will expire
```
And it answered yes: it expires on December 20, 12 days away. It also noticed on its own that the certificate is self-signed and was issued that same day, which was not in the question. Then check in the agent how many tokens the session used: in the lesson, the two trips to the model added up to **almost 150 thousand input tokens** for a question of about 20. The rest is the system prompt, with the instructions and the description of each tool, and it goes along on every trip. The number changes with the agent and its version.

Without an agent installed, run the same command by hand:
```sh
make exp4-check
```
On macOS with the system `openssl` (LibreSSL), the `subject` comes out in another format and the `Certificate will expire` line does not show. The `exit=1` at the end says the same: it expires in less than 30 days.

**Who ran the command, if the model only writes text?** The model wrote a request in an agreed format ("I want to run this command"). The harness read the request, ran it in the terminal and put the output back into the script, as a new line. On the second trip, the model read the output and answered. That is a **tool call**, and it is why there were two trips to the model. It is the agent loop: gather context, act, check the result and repeat until done.

### 4. Step 3 · the agent that works on its own
The third step is handing over the task and walking away. In the lesson, it was an agent with a scheduled task, running in the cloud: the same check, every Monday, with a warning if fewer than 30 days were left. The first answer was no. It runs in a separate environment, and from there `localhost` is not the laptop. Instead of creating a task that would fail every Monday without telling anyone, it asked where the server runs. Given the path to the certificate file, it read the file, found the same 12 days, scheduled the check and pointed out the limit: it looks at the file, so a server still running an old certificate would slip by.

If you use an agent of this kind, try the same task and see what it asks you.

### 5. Shut the lab down
```sh
make exp4-down
```

---

## Challenge

**Make the local model remember three facts by building the history, without repeating them in the question.** An automatic test checks it.

The three facts:
1. The lab host is `portal.loopback.lab`.
2. Its TLS port is `8443`.
3. The maintenance window is Sunday at 03:00.

Edit the `build_messages()` function in [`challenge/solution.py`](challenge/solution.py):
- the three facts go in **earlier messages** of the conversation (from the user, with the model's replies in between, as in `3-history.sh`);
- the last message is **one question** that needs the three facts to be answered and **repeats none of them** (no host, no port, no day).

Then:
```sh
make check LANG=en
```
`make check` checks the conversation, sends it to the local model (`qwen3.5:4b-q4_K_M`, temperature 0) and checks the answer:
- the history has earlier messages, with at least one reply from the model;
- each fact is in an earlier message;
- the final question does not repeat the facts;
- the answer contains the three facts.

As it comes, the file only sends the question, and the test fails showing that the model cannot answer. If Ollama is not running, `make check` explains how to start it.

---

## Quiz

```sh
make quiz LANG=en     # or LANG=pt, LANG=es
```
Ten multiple-choice questions about the lesson. After each answer, the correction appears with a one-line explanation. The answer key is at the end of the lesson PDF.

---

## Going further

Left out of this lesson; they come up in the next ones or are worth a read:
- **Transformer and attention:** the architecture inside the neural network, and how each token "looks" at the others.
- **Embeddings:** how text becomes numbers that hold meaning.
- **Fine-tuning:** training a ready model a bit more for a specific task.
- **Reasoning models:** models that write intermediate steps before the answer (`--think=false` turns this off in the lesson's model).
- **Prompt caching:** reusing the part of the script that repeats between calls, such as the system prompt.

## Sources

- Antigravity: https://antigravity.google/blog/google-io-2026/
- SLMs in agents, arXiv 2506.02153: https://arxiv.org/abs/2506.02153
- Conversation state: https://developers.openai.com/api/docs/guides/conversation-state
- AGENTS.md: https://agents.md/
- tiktoken: https://github.com/openai/tiktoken
- Ollama and its API documentation (`prompt_eval_count`, `logprobs`): https://github.com/ollama/ollama

## Layout

```
Makefile              make help shows every command
exp1-next-token/      next.py: the next token and the chance of each one
exp2-tokens/          count.py, count_a.py, gen_log.py, measure_log.py and the samples
exp3-history/         1-tell.sh, 2-ask.sh, 3-history.sh, turns.py
exp4-agent/           lab TLS server (nginx + 12-day certificate), compose.yaml, agent folder
challenge/            solution.py (you edit it) and check.py (the test)
quiz/                 quiz.py and questions.json (pt, en, es)
docs/                 lesson PDF in pt, en and es, and the .md source of each
tools/                setup_check.py
```

## License

[MIT](../LICENSE) · Rafael Freire, 2026
