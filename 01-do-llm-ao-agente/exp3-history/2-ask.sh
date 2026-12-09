#!/bin/sh
# Experiment 3, call 2: ask the name in a NEW call, with only the question.
# Each call is independent (stateless): the model only sees what this call sends.
curl -s localhost:11434/api/chat -d '{
  "model": "qwen3.5:4b-q4_K_M", "stream": false, "think": false,
  "messages": [
    {"role": "user", "content": "What is my name?"}
  ]}' | jq '{answer: .message.content, tokens_in: .prompt_eval_count}'
