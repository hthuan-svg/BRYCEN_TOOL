#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE="$ROOT/deploy/compose.sh"
PROJECT="${COMPOSE_PROJECT_NAME:-cvat}"
SERVER_IMAGE="${SERVER_IMAGE:-brycen/cvat-server:2.87.0}"
BACKUP_ROOT="${BACKUP_DIR:-$ROOT/deploy/backups}"

if [[ $# -lt 1 ]]; then
    echo "usage: $0 <backup-dir> --yes" >&2
    exit 1
fi
SOURCE="$1"
shift
CONFIRMED=0
for arg in "$@"; do
    if [[ "$arg" == "--yes" ]]; then
        CONFIRMED=1
    fi
done
if [[ "$CONFIRMED" != "1" ]]; then
    echo "restore replaces the current database and data volumes; pass --yes after taking a backup" >&2
    exit 1
fi
if [[ ! -d "$SOURCE" ]]; then
    echo "backup directory not found: $SOURCE" >&2
    exit 1
fi
for required in postgres.dump cvat_data.tar.gz cvat_keys.tar.gz SHA256SUMS; do
    if [[ ! -f "$SOURCE/$required" ]]; then
        echo "missing $SOURCE/$required" >&2
        exit 1
    fi
done

(
    cd "$SOURCE"
    sha256sum -c SHA256SUMS
)

echo "Creating a safety backup of the current state before restore..."
PRE_RESTORE_DIR="$BACKUP_ROOT/pre-restore"
mkdir -p "$PRE_RESTORE_DIR"
BACKUP_DIR="$PRE_RESTORE_DIR" "$ROOT/deploy/backup.sh"

echo "Stopping application services..."
"$COMPOSE" stop cvat_ui cvat_server cvat_worker_utils cvat_worker_import \
    cvat_worker_export cvat_worker_annotation cvat_worker_webhooks \
    cvat_worker_quality_reports cvat_worker_chunks cvat_worker_consensus

echo "Restoring PostgreSQL..."
"$COMPOSE" exec -T cvat_db sh -c \
    'PGPASSWORD="$POSTGRES_PASSWORD" pg_restore --clean --if-exists --no-owner --single-transaction -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
    < "$SOURCE/postgres.dump"

restore_volume() {
    local volume="$1"
    local archive="$2"
    docker run --rm -i --entrypoint sh \
        -v "${PROJECT}_${volume}:/target" \
        "$SERVER_IMAGE" \
        -c "find /target -mindepth 1 -delete && tar -xzpf - -C /target" < "$SOURCE/$archive"
}

echo "Restoring data and key volumes..."
restore_volume cvat_data cvat_data.tar.gz
restore_volume cvat_keys cvat_keys.tar.gz

echo "Starting application services..."
"$COMPOSE" up -d

echo "Restore completed from $SOURCE"
