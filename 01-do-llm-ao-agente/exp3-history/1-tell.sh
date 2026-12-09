#!/bin/sh
# Experiment 3, call 1: introduce yourself. One message, no history.
curl -s localhost:11434/api/chat -d '{
  "model": "qwen3.5:4b-q4_K_M", "stream": false, "think": false,
  "messages": [
    {"role": "user", "content": "My name is Debora and I run host fw-edge-01. Reply ok."}
  ]}' | jq '{answer: .message.content, tokens_in: .prompt_eval_count}'
