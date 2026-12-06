#!/usr/bin/env bash
# AlphaQuant AI - Automated Disaster Recovery Restoration Script
set -e

if [ -z "$1" ]; then
  echo "Usage: $0 <path_to_pg_backup.sql.gz>"
  exit 1
fi

BACKUP_FILE="$1"
DB_NAME="${DB_NAME:-alphaquant_db}"
DB_USER="${DB_USER:-alphaquant}"
DB_HOST="${DB_HOST:-postgres}"
DB_PORT="${DB_PORT:-5432}"

if [ ! -f "${BACKUP_FILE}" ]; then
  echo "Error: Backup file '${BACKUP_FILE}' not found."
  exit 1
fi

echo "🚨 Starting Disaster Recovery Restoration..."
echo "Target DB: ${DB_NAME} on ${DB_HOST}:${DB_PORT}"
echo "Source Backup: ${BACKUP_FILE}"

# Terminate existing connections and drop/recreate database
PGPASSWORD="${DB_PASSWORD:-secret_password}" psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d postgres -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '${DB_NAME}';" || true
PGPASSWORD="${DB_PASSWORD:-secret_password}" psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d postgres -c "DROP DATABASE IF EXISTS ${DB_NAME};"
PGPASSWORD="${DB_PASSWORD:-secret_password}" psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d postgres -c "CREATE DATABASE ${DB_NAME};"

# Restore database from compressed backup
gunzip -c "${BACKUP_FILE}" | PGPASSWORD="${DB_PASSWORD:-secret_password}" psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}"

echo "✅ Disaster Recovery Restoration Completed Successfully."
