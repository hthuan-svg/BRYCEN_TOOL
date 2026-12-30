#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CERT_DIR="$ROOT/deploy/certs"
HOST="${1:-${CVAT_HOST:-}}"

if [[ -z "$HOST" ]]; then
    echo "usage: $0 <hostname-or-ip> (or set CVAT_HOST)" >&2
    exit 1
fi
if [[ -e "$CERT_DIR/server.crt" || -e "$CERT_DIR/server.key" ]]; then
    echo "deploy/certs/server.crt or server.key already exists; refusing to overwrite" >&2
    exit 1
fi

if [[ "$HOST" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]] || [[ "$HOST" == *:* ]]; then
    SAN="IP:$HOST"
else
    SAN="DNS:$HOST"
fi

umask 077
mkdir -p "$CERT_DIR"
chmod 700 "$CERT_DIR"
openssl req -x509 -nodes -newkey rsa:4096 -sha256 -days 825 \
    -keyout "$CERT_DIR/server.key" \
    -out "$CERT_DIR/server.crt" \
    -subj "/CN=$HOST" \
    -addext "subjectAltName=$SAN" \
    -addext "basicConstraints=critical,CA:FALSE" \
    -addext "keyUsage=critical,digitalSignature,keyEncipherment" \
    -addext "extendedKeyUsage=serverAuth"
chmod 600 "$CERT_DIR/server.key"
chmod 644 "$CERT_DIR/server.crt"
echo "Generated self-signed certificate for $HOST in $CERT_DIR"
