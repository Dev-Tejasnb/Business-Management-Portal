# Backup, Restore & Disaster Recovery Runbook

## 1. Scope
This runbook covers PostgreSQL (`bmp`), MinIO object storage (`bmp-documents`), and Redis (`bmp-redis`) for Business Management Portal (BMP).

## 2. Automated Backups (Production VPS)

### PostgreSQL Daily Logical Backup
```bash
# Run daily via cron (e.g. 02:00 UTC)
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
docker compose -f docker-compose.prod.yml exec -T postgres \
  pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --format=custom --no-owner \
  | gzip > "/var/backups/bmp/pg_${TIMESTAMP}.dump.gz"
```

### MinIO Object Storage Mirror
```bash
# Mirror document bucket to encrypted off-host/local backup directory
mc mirror --overwrite local/bmp-documents /var/backups/bmp/minio/bmp-documents
```

### Retention & Encryption
- Encrypt backup archives before off-host upload (`gpg --symmetric --cipher-algo AES256` or KMS-encrypted S3 bucket).
- Retain daily backups for 14 days, weekly for 8 weeks, monthly for 6 months.
- Restrict `/var/backups/bmp` permissions to `0700` owned by deploy user.

## 3. Restoration & Verification Procedure

### Restore PostgreSQL to Staging / Recovery Instance
```bash
gunzip -c /var/backups/bmp/pg_YYYYMMDD_HHMMSS.dump.gz > /tmp/restore.dump
docker compose -f docker-compose.prod.yml exec -T postgres \
  pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists < /tmp/restore.dump
rm -f /tmp/restore.dump
```

### Verify Restore Integrity
1. Run `docker compose -f docker-compose.prod.yml exec -T backend alembic current` to confirm migration head matches release commit.
2. Verify row counts in `shops`, `users`, `customers`, `applications`, `documents`, `billings`, `payments`, and `audit_logs`.
3. Verify `/api/health` and `/api/v1/health` return `200 OK`.

## 4. RPO / RTO Targets
- **RPO (Recovery Point Objective):** 24 hours (daily automated snapshots; tighter with WAL archiving).
- **RTO (Recovery Time Objective):** 2 hours (re-provision compose stack + restore DB & MinIO).
