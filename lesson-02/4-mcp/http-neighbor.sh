#!/usr/bin/env bash
# Part 4 · Starts the lab MCP server over HTTP with the given bind address (and optional token),
# shows the listening socket, then asks for the tool list from a container on another network,
# using this machine's LAN address, the way a neighbor on the office network would.
# The server is stopped at the end. With 0.0.0.0 it is reachable from your network for about a second.
# Usage: bash http-neighbor.sh 127.0.0.1|0.0.0.0 [token]
BIND=${1:?usage: bash http-neighbor.sh 127.0.0.1|0.0.0.0 [token]}; TOKEN=$2; PORT=${PORT:-8770}
cd "$(dirname "$0")"
RUN=../.run; mkdir -p "$RUN"

lan_ip() {   # this machine's address on the local network (macOS, then Linux)
  local ifc
  ifc=$(route -n get default 2>/dev/null | awk '/interface:/ {print $2}')
  [ -n "$ifc" ] && ipconfig getifaddr "$ifc" 2>/dev/null && return
  ip -4 route get 1.1.1.1 2>/dev/null | awk '{for (i = 1; i <= NF; i++) if ($i == "src") {print $(i + 1); exit}}'
}
IP=$(lan_ip)
if [ -z "$IP" ]; then
  echo "No LAN address found (no network?). Connect to a network and try again."; exit 1
fi

python3 server.py --http "$BIND:$PORT" ${TOKEN:+--token "$TOKEN"} > http.log 2>&1 &
PID=$!; echo "$PID" > "$RUN/mcp-http.pid"
stop() { kill "$PID" 2>/dev/null; wait "$PID" 2>/dev/null; rm -f "$RUN/mcp-http.pid"; }
trap stop EXIT INT TERM
sleep 1
if ! kill -0 "$PID" 2>/dev/null; then
  cat http.log; echo "The server did not start (port $PORT in use?)."; exit 1
fi

echo "\$ lsof -iTCP:$PORT -sTCP:LISTEN"
if command -v lsof >/dev/null; then
  lsof -nP -iTCP:"$PORT" -sTCP:LISTEN | awk 'NR>1 {print $1, $2, $9, $10}'
else
  ss -ltnp "sport = :$PORT" | awk 'NR>1 {print $4, "(LISTEN)"}'
fi
echo

REQ="curl -sS -m 5 -w '\nHTTP %{http_code}\n' -X POST http://$IP:$PORT/mcp \
  -H 'Content-Type: application/json' -H 'MCP-Protocol-Version: 2026-07-28' -H 'Mcp-Method: tools/list' \
  -d '{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/list\",\"params\":{}}'"
if docker info >/dev/null 2>&1; then
  echo "\$ (neighbor) curl -X POST http://$IP:$PORT/mcp  tools/list  (no token)"
  docker run --rm nginx:alpine sh -c "$REQ" 2>&1
else
  echo "(Docker is not running: asking from this machine, to its LAN address)"
  echo "\$ curl -X POST http://$IP:$PORT/mcp  tools/list  (no token)"
  sh -c "$REQ" 2>&1
fi | sed -E 's/.*"tools": \[\{"name": "([^"]+)", "description": "([^"]+)".*/tool: \1 - \2/'
true
