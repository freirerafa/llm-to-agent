# Lesson 1 · From LLM to agent
# Language for the quiz and the check: make quiz LANG=pt|en|es (default: your system language, else en)
LANG_CODE := $(firstword $(subst _, ,$(subst ., ,$(LANG))))
PY := python3
export PYTHONIOENCODING := utf-8
SOLUTION ?= challenge/solution.py
LINES ?= 400

.PHONY: help setup-check exp1 exp1-offline-check exp2 exp2-log exp3 exp3-turns exp4-up exp4-check exp4-agent exp4-down check quiz

help: ## show this list
	@echo "Lesson 1 · From LLM to agent"
	@echo
	@grep -E '^[a-z0-9-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-20s %s\n", $$1, $$2}'
	@echo
	@echo "  Language: make quiz LANG=pt | make quiz LANG=en | make quiz LANG=es"

setup-check: ## check Python, Ollama, the model, jq, openssl, Docker
	@$(PY) tools/setup_check.py

exp1: ## exp. 1: the model completes text, with the chance of each next token
	@printf '\n== Experiment 1 · a question to the local model ==\n\n'
	ollama run qwen3.5:4b-q4_K_M --think=false --verbose "In two sentences: why would a security team run an AI model on an isolated network?" < /dev/null
	@printf '\n== The next token, one at a time ==\n\n'
	$(PY) exp1-next-token/next.py "The firewall blocked the"
	@echo
	$(PY) exp1-next-token/next.py "<134>Dec  8 14:32:07 fw-edge-01 kernel: [UFW" 4

exp1-offline-check: ## exp. 1: count outbound connections from Ollama (should be 0)
	@echo "external connections from ollama:"
	@lsof -nP -iTCP -a -c ollama 2>/dev/null | grep -v -E "127\.0\.0\.1|\[::1\]|localhost" | grep -c -E "ESTABLISHED|SYN_SENT" || true

exp2: ## exp. 2: tokens per sample, and counting letters in a hash
	$(PY) exp2-tokens/count.py
	@echo
	$(PY) exp2-tokens/count_a.py 5

exp2-log: ## exp. 2: the 2 GB log math (LINES=400 takes a few minutes; LINES=50 is quick)
	$(PY) exp2-tokens/gen_log.py $(LINES) > exp2-tokens/fw.log
	$(PY) exp2-tokens/measure_log.py exp2-tokens/fw.log

exp3: ## exp. 3: three calls, the model does not remember you
	@printf '\n== call 1: introduce yourself ==\n' && sh exp3-history/1-tell.sh
	@printf '\n== call 2: only the question ==\n' && sh exp3-history/2-ask.sh
	@printf '\n== call 3: history + question ==\n' && sh exp3-history/3-history.sh

exp3-turns: ## exp. 3: 20 turns, full window vs a 512-token window (~2 min)
	@printf '\n== full window ==\n' && $(PY) exp3-history/turns.py
	@printf '\n== 512-token window ==\n' && $(PY) exp3-history/turns.py 512

exp4-up: ## exp. 4: new 12-day certificate + TLS lab host on localhost:8443 (Docker)
	sh exp4-agent/tls-host/make-cert.sh
	cd exp4-agent && docker compose up -d

exp4-check: ## exp. 4: the openssl command the terminal agent ran
	sh exp4-agent/check-cert.sh

exp4-agent: ## exp. 4: the rules to give your terminal agent (folder and allowed commands)
	@echo "Open your terminal agent in: $(CURDIR)/exp4-agent/workdir"
	@echo "Allow only: openssl, echo, date"
	@echo "Block: file edits and web access. Any other command: ask first, and say no."
	@echo "Then ask: Does the TLS certificate on the lab host localhost:8443 expire in the next 30 days?"

exp4-down: ## exp. 4: stop and remove the TLS lab host
	cd exp4-agent && docker compose down

check: ## challenge: check challenge/solution.py against the local model
	@$(PY) challenge/check.py "$(SOLUTION)" --lang $(or $(LANG_CODE),en)

quiz: ## review quiz in the terminal (LANG=pt|en|es)
	@$(PY) quiz/quiz.py --lang $(or $(LANG_CODE),en)
