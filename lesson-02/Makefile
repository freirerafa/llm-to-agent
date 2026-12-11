# Lesson 2 · How the agent talks and how it gets tools
# Language for the quiz and the check: make quiz LANG=pt|en|es (default: your system language, else en)
LANG_CODE := $(firstword $(subst _, ,$(subst ., ,$(LANG))))
PY := python3
export PYTHONIOENCODING := utf-8
TOOLS ?= challenge/tools.json
COMPOSE := docker compose -f 1-request/compose.yaml
RUN := .run

.PHONY: help setup-check up dns proxy down status \
        request native stream proxy-config stream-holds stream-passes part1 \
        flat flat-tools part2 \
        tools-file picks diff picks-one-sentence agent part3 \
        fake-home mcp-stdio mcp-agent http-local http-all http-token part4 \
        check quiz need-ollama need-dns need-proxy need-docker

help: ## show this list
	@echo "Lesson 2 · How the agent talks and how it gets tools"
	@echo
	@grep -E '^[a-z0-9-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-20s %s\n", $$1, $$2}'
	@echo
	@echo "  Start with: make setup-check, then make up. When you are done: make down."
	@echo "  Language: make quiz LANG=pt | make quiz LANG=en | make quiz LANG=es"

setup-check: ## check Python, Ollama, the model, curl, jq, dig, nslookup, Docker
	@$(PY) tools/setup_check.py

# ------------------------------------------------------------------ the lab: DNS + proxy
up: dns proxy ## start the lab: DNS (127.0.0.1:5300/udp) and the proxy (Docker, :8081 and :8082)

dns: ## start only the lab DNS for loopback.lab (127.0.0.1:5300/udp)
	@mkdir -p $(RUN)
	@if [ -f $(RUN)/dns.pid ] && kill -0 $$(cat $(RUN)/dns.pid) 2>/dev/null; then \
	  echo "lab DNS already running (pid $$(cat $(RUN)/dns.pid))"; \
	else \
	  nohup $(PY) dns/dns_lab.py > dns/dns.log 2>&1 & echo $$! > $(RUN)/dns.pid; sleep 1; \
	  if kill -0 $$(cat $(RUN)/dns.pid) 2>/dev/null; then \
	    echo "lab DNS on 127.0.0.1:5300/udp (pid $$(cat $(RUN)/dns.pid), log in dns/dns.log)"; \
	  else \
	    cat dns/dns.log; rm -f $(RUN)/dns.pid; echo "The lab DNS did not start. Is port 5300/udp in use?"; exit 1; \
	  fi; \
	fi
	dig @127.0.0.1 -p 5300 +short fw-edge-01.loopback.lab

proxy: need-docker ## start only the lab proxy (nginx in Docker: :8081 holds, :8082 passes)
	$(COMPOSE) up -d

down: ## stop everything the lab started: DNS, proxy and the MCP HTTP server
	@for f in dns mcp-http; do \
	  if [ -f $(RUN)/$$f.pid ]; then \
	    pid=$$(cat $(RUN)/$$f.pid); kill $$pid 2>/dev/null && echo "stopped $$f (pid $$pid)"; rm -f $(RUN)/$$f.pid; \
	  fi; \
	done
	@if docker info >/dev/null 2>&1; then $(COMPOSE) down; fi

status: ## what of the lab is running now
	@for f in dns mcp-http; do \
	  if [ -f $(RUN)/$$f.pid ] && kill -0 $$(cat $(RUN)/$$f.pid) 2>/dev/null; then echo "$$f: running (pid $$(cat $(RUN)/$$f.pid))"; \
	  else echo "$$f: stopped"; fi; \
	done
	@if ! docker info >/dev/null 2>&1; then echo "proxy: Docker is not running"; \
	 elif [ -n "$$($(COMPOSE) ps -q)" ]; then echo "proxy: running"; else echo "proxy: stopped"; fi

# ------------------------------------------------------------------ part 1 · where the request goes
request: need-ollama ## part 1: the request in the open (curl, OpenAI format: headers, messages, roles)
	cd 1-request && bash 1-request.sh

native: need-ollama ## part 1: the same question in Ollama's own format (/api/chat)
	cd 1-request && bash 2-native.sh

stream: need-ollama ## part 1: streaming (Server-Sent Events) straight to the model
	cd 1-request && $(PY) stream.py

proxy-config: ## part 1: the two proxy ports, the one that holds and the one that passes
	grep -E 'listen|proxy_buffering|gzip' 1-request/proxy/nginx.conf

stream-holds: need-ollama need-proxy ## part 1: the same stream through the proxy that holds (:8081)
	cd 1-request && $(PY) stream.py http://localhost:8081

stream-passes: need-ollama need-proxy ## part 1: the same stream through the proxy that passes (:8082)
	cd 1-request && $(PY) stream.py http://localhost:8082

part1: request native stream proxy-config stream-holds stream-passes ## all of part 1, in the lesson's order (needs make up)

# ------------------------------------------------------------------ part 2 · what the model reads
flat: need-ollama ## part 2: the flat text the model reads, built by hand and checked
	cd 2-flat && $(PY) flat.py

flat-tools: need-ollama ## part 2: the same, with the two tools of part 3
	cd 2-flat && $(PY) flat.py ../3-tools/tools-neutral.json

part2: flat flat-tools ## all of part 2

# ------------------------------------------------------------------ part 3 · who picks the command
tools-file: ## part 3: the two tools, as they go in the request
	cat 3-tools/tools-neutral.json

picks: need-ollama ## part 3: 10 runs, same question, which tool the model picks (~30 s)
	cd 3-tools && $(PY) agent.py tools-neutral.json --runs 10

diff: ## part 3: the one sentence that changes
	@echo 'diff 3-tools/tools-neutral.json 3-tools/tools-one-sentence.json'
	@diff 3-tools/tools-neutral.json 3-tools/tools-one-sentence.json || true

picks-one-sentence: need-ollama ## part 3: 10 runs again, after the sentence (~30 s)
	cd 3-tools && $(PY) agent.py tools-one-sentence.json --runs 10

agent: need-ollama need-dns ## part 3: one full run, the two trips to the model (needs make up)
	cd 3-tools && $(PY) agent.py tools-one-sentence.json

part3: tools-file picks diff picks-one-sentence agent ## all of part 3 (needs the lab DNS)

# ------------------------------------------------------------------ part 4 · where the tools come from
fake-home: ## part 4: create the fake home the MCP server runs with (placeholders, no real keys)
	@bash 4-mcp/make-fake-home.sh

mcp-stdio: fake-home need-dns ## part 4: MCP over stdio, every JSON-RPC message, and what the server can see
	cd 4-mcp && $(PY) client.py mcp.json --call fw-edge-01.loopback.lab 2>&1

mcp-agent: fake-home need-ollama need-dns ## part 4: the agent of part 3, with tools from the MCP server
	cd 4-mcp && $(PY) ../3-tools/agent.py mcp.json 2>&1

http-local: ## part 4: MCP over HTTP on 127.0.0.1, a neighbor on the network tries the tool list
	bash 4-mcp/http-neighbor.sh 127.0.0.1

http-all: ## part 4: the same on 0.0.0.0 (every interface), no token
	bash 4-mcp/http-neighbor.sh 0.0.0.0

http-token: ## part 4: 0.0.0.0 with a token: the neighbor without it gets 401
	bash 4-mcp/http-neighbor.sh 0.0.0.0 lab-token

part4: mcp-stdio mcp-agent http-local http-all http-token ## all of part 4 (needs the lab DNS; Docker for the neighbor)

# ------------------------------------------------------------------ challenge and quiz
check: ## challenge: check challenge/tools.json against the local model (10 runs, ~30 s)
	@$(PY) challenge/check.py "$(TOOLS)" --lang $(or $(LANG_CODE),en)

quiz: ## review quiz in the terminal (LANG=pt|en|es)
	@$(PY) quiz/quiz.py --lang $(or $(LANG_CODE),en)

# ------------------------------------------------------------------ helpers
need-ollama:
	@curl -s -o /dev/null -m 3 http://localhost:11434/api/tags || { \
	  echo "Ollama is not answering on localhost:11434. Open the Ollama app or run 'ollama serve', then 'make setup-check'."; exit 1; }

need-dns:
	@dig @127.0.0.1 -p 5300 +short +time=1 +tries=1 fw-edge-01.loopback.lab 2>/dev/null | grep -q '^10\.' || { \
	  echo "The lab DNS is not running. Start it with: make up   (or only the DNS: make dns)"; exit 1; }

need-proxy:
	@curl -s -o /dev/null -m 3 http://localhost:8082/api/tags || { \
	  echo "The lab proxy is not answering on localhost:8082. Start it with: make up   (needs Docker)"; exit 1; }

need-docker:
	@docker info >/dev/null 2>&1 || { echo "Docker is not running. Start Docker Desktop (or the Docker service) and try again."; exit 1; }
