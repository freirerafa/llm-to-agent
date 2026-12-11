#!/usr/bin/env bash
# Part 1 · The whole request to a model, in the open: method, headers, JSON body with roles.
# Local model, OpenAI-compatible path. In the cloud the API key goes in the Authorization header.
# Shows only the request and response headers that matter, then the answer and the token count (needs jq).
curl -sS -v http://localhost:11434/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer lab-no-secret" \
  -d '{
  "model": "qwen3.5:4b-q4_K_M", "reasoning_effort": "none", "temperature": 0,
  "messages": [
    {"role": "system", "content": "You are the on-call network assistant. Answer in one line."},
    {"role": "user",   "content": "Which port does DNS use?"}
  ]}' 2>&1 \
  | grep -E '^[<>] [A-Za-z]|^\{"' | grep -viE '^[<>] (user-agent|date|accept):' \
  | while IFS= read -r l; do
      case "$l" in
        \{\"*) echo; echo "$l" | jq '{answer: .choices[0].message.content, usage: {prompt_tokens: .usage.prompt_tokens, completion_tokens: .usage.completion_tokens}}';;
        *) echo "$l";;
      esac
    done
