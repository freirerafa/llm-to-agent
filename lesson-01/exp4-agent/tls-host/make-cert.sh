#!/bin/sh
# Self-signed certificate for the lab host. It expires 12 days from the moment you run this.
# Fictional names only: portal.loopback.lab / "Loopback S.A. (lab)".
set -e
cd "$(dirname "$0")"
mkdir -p certs
openssl req -x509 -newkey rsa:2048 -nodes -days 12 \
  -subj "/CN=portal.loopback.lab/O=Loopback S.A. (lab)" \
  -addext "subjectAltName=DNS:portal.loopback.lab,DNS:localhost" \
  -keyout certs/lab.key -out certs/lab.crt 2>/dev/null
echo "cert ok, $(openssl x509 -enddate -noout -in certs/lab.crt)"
