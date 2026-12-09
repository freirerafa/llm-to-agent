#!/bin/sh
# The command the terminal agent chose in the lesson: connect, read the certificate dates
# and test 30 days ahead (-checkend 2592000 seconds = 30 days).
# exit=1 means "expires within 30 days"; exit=0 means it does not.
echo | openssl s_client -connect localhost:${LAB_PORT:-8443} -servername localhost 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates -checkend 2592000
echo "exit=$?"
