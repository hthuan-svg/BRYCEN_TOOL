#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE="$ROOT/deploy/compose.sh"
UNITS_FILE="$ROOT/deploy/units.conf"
if [[ -f "$UNITS_FILE" ]]; then
    # shellcheck source=/dev/null
    source "$UNITS_FILE"
fi
PROJECT="${COMPOSE_PROJECT_NAME:-cvat}"
SERVER_IMAGE="${SERVER_IMAGE:-brycen/cvat-server:2.87.0}"
BACKUP_ROOT="${BACKUP_DIR:-$ROOT/deploy/backups}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DEST="$BACKUP_ROOT/backup-$TIMESTAMP"

umask 077
mkdir -p "$DEST"

"$COMPOSE" exec -T cvat_db sh -c \
    'PGPASSWORD="$POSTGRES_PASSWORD" pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' \
    > "$DEST/postgres.dump"

archive_volume() {
    local volume="$1"
    local output="$2"
    docker run --rm --entrypoint tar \
        -v "${PROJECT}_${volume}:/source:ro" \
        "$SERVER_IMAGE" \
        -czf - -C /source . > "$DEST/$output"
}

archive_volume cvat_data cvat_data.tar.gz
archive_volume cvat_keys cvat_keys.tar.gz

(
    cd "$DEST"
    sha256sum postgres.dump cvat_data.tar.gz cvat_keys.tar.gz > SHA256SUMS
)

echo "Backup written to $DEST"
