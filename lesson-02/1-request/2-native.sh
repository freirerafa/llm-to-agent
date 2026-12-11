#!/usr/bin/env bash
# Part 1 · Same question, the server's own format (/api/chat). Different path and field names, same roles.
curl -sS http://localhost:11434/api/chat -d '{
  "model": "qwen3.5:4b-q4_K_M", "stream": false, "think": false, "options": {"temperature": 0},
  "messages": [
    {"role": "system", "content": "You are the on-call network assistant. Answer in one line."},
    {"role": "user",   "content": "Which port does DNS use?"}
  ]}' | jq '{answer: .message.content, tokens_in: .prompt_eval_count, tokens_out: .eval_count}'
