#!/bin/sh
# Experiment 3, call 3: send the previous messages (the history) together with the question.
# This is what every chat app does behind the scenes, on every message.
curl -s localhost:11434/api/chat -d '{
  "model": "qwen3.5:4b-q4_K_M", "stream": false, "think": false,
  "messages": [
    {"role": "user", "content": "My name is Debora and I run host fw-edge-01. Reply ok."},
    {"role": "assistant", "content": "ok"},
    {"role": "user", "content": "What is my name?"}
  ]}' | jq '{answer: .message.content, tokens_in: .prompt_eval_count}'
