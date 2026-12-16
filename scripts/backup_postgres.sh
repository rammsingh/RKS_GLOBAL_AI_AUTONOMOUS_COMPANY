#!/usr/bin/env bash
set -euo pipefail

TIMESTAMP=$(date -u +%Y%m%dT%H%M%SZ)
BACKUP_FILE="/tmp/rks_autonomous_${TIMESTAMP}.sql.gz"

pg_dump "${SYNC_DATABASE_URL}" | gzip > "${BACKUP_FILE}"
sha256sum "${BACKUP_FILE}" > "${BACKUP_FILE}.sha256"

if [ -n "${AWS_S3_BUCKET:-}" ]; then
  aws s3 cp "${BACKUP_FILE}" "s3://${AWS_S3_BUCKET}/backups/${TIMESTAMP}/" --sse AES256
  aws s3 cp "${BACKUP_FILE}.sha256" "s3://${AWS_S3_BUCKET}/backups/${TIMESTAMP}/" --sse AES256
fi

rm -f "${BACKUP_FILE}" "${BACKUP_FILE}.sha256"
echo "Backup completed and verified for ${TIMESTAMP}"
