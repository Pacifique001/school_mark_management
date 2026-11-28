#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -ne 1 ]; then
    echo "Usage: $0 <path_to_backup_dump>"
    exit 1
fi

BACKUP_FILE="$1"

if [ ! -f "${BACKUP_FILE}" ]; then
    echo "Error: Backup file ${BACKUP_FILE} not found."
    exit 1
fi

echo "[$(date)] Restoring database from ${BACKUP_FILE}..."

pg_restore \
  -h "${POSTGRES_HOST:-localhost}" \
  -p "${POSTGRES_PORT:-5432}" \
  -U "${POSTGRES_USER:-ttc_admin}" \
  -d "${POSTGRES_DB:-ttc_save_db}" \
  -c \
  -v \
  "${BACKUP_FILE}"

echo "[$(date)] Database restore completed successfully."
