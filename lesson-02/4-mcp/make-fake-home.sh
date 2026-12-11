#!/usr/bin/env bash
# Part 4 · Creates the fake home folder the lab MCP server runs with (mcp.json sets HOME to it).
# It has the files a real home usually has (~/.ssh, ~/.kube), filled with obvious placeholders.
# Nothing here is a key. The folder is created at run time and is ignored by git.
set -e
cd "$(dirname "$0")"
H=fake-home
mkdir -p "$H/.ssh" "$H/.kube"
note="not a real credential, created by make-fake-home.sh for the lesson 2 lab"
printf 'FAKE-LAB-KEY-0001 (%s)\n' "$note" > "$H/.ssh/id_ed25519"
printf 'FAKE-LAB-KEY-0001.pub (%s)\n' "$note" > "$H/.ssh/id_ed25519.pub"
printf '# FAKE lab ssh config (%s)\nHost fw-edge-01.loopback.lab\n  User lab\n' "$note" > "$H/.ssh/config"
printf '# FAKE lab known_hosts (%s)\n' "$note" > "$H/.ssh/known_hosts"
printf '# FAKE lab kubeconfig (%s)\napiVersion: v1\nkind: Config\nclusters: []\n' "$note" > "$H/.kube/config"
echo "fake home ready: 4-mcp/$H (.ssh: config, id_ed25519, id_ed25519.pub, known_hosts · .kube: config)"
