#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SECRET_DIR="$ROOT/deploy/tool3d-secrets"

if [[ -e "$SECRET_DIR" ]]; then
    echo "Tool3D secret directory already exists; refusing to overwrite secrets" >&2
    exit 1
fi

read -r -p 'Tool3D username: ' username
read -r -s -p 'Tool3D password: ' password
printf '\n'
if [[ -z "$username" || -z "$password" ]]; then
    echo 'Username and password must not be empty' >&2
    exit 1
fi
if (( ${#password} < 12 )); then
    echo 'Tool3D password must contain at least 12 characters' >&2
    exit 1
fi

umask 077
mkdir -m 700 "$SECRET_DIR"
printf '%s' "$username" > "$SECRET_DIR/tool3d_auth_username"
printf '%s' "$password" > "$SECRET_DIR/tool3d_auth_password"
openssl rand -hex 48 > "$SECRET_DIR/tool3d_jwt_secret"
chmod 0444 "$SECRET_DIR/tool3d_auth_username" "$SECRET_DIR/tool3d_auth_password" "$SECRET_DIR/tool3d_jwt_secret"
unset username password

echo "Created Tool3D Docker secrets in deploy/tool3d-secrets (directory mode 700; secret file values were not printed)."
