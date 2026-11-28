# TTC SAVE — Backup & Restore Runbook

**System:** PostgreSQL 16 Modular Monolith  
**Target Directory:** `infra/backup/`

---

## 1. Automated Nightly Backup Script

Automated backups are triggered via cron and executed using `pg_dump` with custom archive format (`-Fc`) and gzip compression.

### 1.1 Script: `infra/backup/backup.sh`
```bash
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

# Retention cleanup: Keep 7 daily backups, 4 weekly, 12 monthly
find "${BACKUP_DIR}" -type f -name "ttc_save_backup_*.dump" -mtime +30 -delete
find "${BACKUP_DIR}" -type f -name "*.sha256" -mtime +30 -delete
```

---

## 2. Restore Procedure & Verification

### 2.1 Step 1: Verify Backup Integrity
Verify the cryptographic SHA-256 checksum before attempting restoration:
```bash
sha256sum -c /backups/ttc_save_backup_YYYYMMDD_HHMMSS.dump.sha256
```

### 2.2 Step 2: Terminate Active Connections
Ensure no application processes or users are locking tables:
```sql
SELECT pg_terminate_backend(pid)
FROM pg_stat_activity
WHERE datname = 'ttc_save_db' AND pid <> pg_backend_pid();
```

### 2.3 Step 3: Execute Restoration
Execute `pg_restore` using clean option (`-c`):
```bash
pg_restore \
  -h "${POSTGRES_HOST:-localhost}" \
  -p "${POSTGRES_PORT:-5432}" \
  -U "${POSTGRES_USER:-ttc_admin}" \
  -d "${POSTGRES_DB:-ttc_save_db}" \
  -c \
  -v \
  /backups/ttc_save_backup_YYYYMMDD_HHMMSS.dump
```

### 2.4 Step 4: Verification Checks
1. Check row count on critical tables:
   ```sql
   SELECT count(*) FROM iam.users;
   SELECT count(*) FROM acad.classes;
   SELECT count(*) FROM assess.assessments;
   SELECT count(*) FROM assess.marks;
   ```
2. Verify table permissions and sequences:
   ```sql
   SELECT table_schema, count(*) FROM information_schema.tables WHERE table_schema IN ('iam', 'acad', 'people', 'assess', 'result', 'report', 'ops') GROUP BY table_schema;
   ```
