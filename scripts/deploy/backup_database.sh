#!/usr/bin/env bash
# AlphaQuant AI - Automated PostgreSQL & Redis Backup Script
set -e

BACKUP_DIR="${BACKUP_DIR:-/app/backups}"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
DB_NAME="${DB_NAME:-alphaquant_db}"
DB_USER="${DB_USER:-alphaquant}"
DB_HOST="${DB_HOST:-postgres}"
DB_PORT="${DB_PORT:-5432}"

mkdir -p "${BACKUP_DIR}"

echo "Starting database backup at ${TIMESTAMP}..."

# PostgreSQL Dump
PG_BACKUP_FILE="${BACKUP_DIR}/pg_backup_${DB_NAME}_${TIMESTAMP}.sql.gz"
PGPASSWORD="${DB_PASSWORD:-secret_password}" pg_dump -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" | gzip > "${PG_BACKUP_FILE}"

echo "PostgreSQL backup completed: ${PG_BACKUP_FILE}"

# Redis Snapshot
REDIS_BACKUP_FILE="${BACKUP_DIR}/redis_backup_${TIMESTAMP}.rdb"
if docker exec alphaquant-redis redis-cli save > /dev/null 2>&1; then
    docker cp alphaquant-redis:/data/dump.rdb "${REDIS_BACKUP_FILE}" || true
    echo "Redis backup completed: ${REDIS_BACKUP_FILE}"
fi

# Rotate backups older than 7 days
find "${BACKUP_DIR}" -type f -name "*.gz" -mtime +7 -delete
find "${BACKUP_DIR}" -type f -name "*.rdb" -mtime +7 -delete

echo "Backup process finished successfully."
