#!/usr/bin/env bash
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-/backups}"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
FILENAME="${BACKUP_DIR}/ttc_save_backup_${TIMESTAMP}.dump"

echo "[$(date)] Starting backup to ${FILENAME}..."
mkdir -p "${BACKUP_DIR}"

pg_dump \
  -h "${POSTGRES_HOST:-localhost}" \
  -p "${POSTGRES_PORT:-5432}" \
  -U "${POSTGRES_USER:-ttc_admin}" \
  -d "${POSTGRES_DB:-ttc_save_db}" \
  -Fc \
  -b \
  -v \
  -f "${FILENAME}"

# Generate SHA-256 checksum
sha256sum "${FILENAME}" > "${FILENAME}.sha256"

echo "[$(date)] Backup completed successfully."

# Retention: delete dumps older than 30 days
find "${BACKUP_DIR}" -type f -name "ttc_save_backup_*.dump" -mtime +30 -delete
find "${BACKUP_DIR}" -type f -name "*.sha256" -mtime +30 -delete
