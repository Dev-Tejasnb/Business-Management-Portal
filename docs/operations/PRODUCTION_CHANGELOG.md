# Business Management Portal — Production Changelog

**Purpose:** Record of all verified production-only changes, server-only fixes, and configuration drift between Git and the production VPS.  
**Status:** Draft — pending VPS access for verification  
**Last Updated:** 2026-12-06

---

## ⚠️ Prerequisites for Verification

| Item | Status | Notes |
|------|--------|-------|
| VPS SSH Access | ❌ Not obtained | Required for reconciliation |
| GitHub Actions CI | ❌ Missing | `.github/workflows/` does not exist |
| Production Docker Compose | ❌ Missing | `docker-compose.prod.yml` not in repo |
| Caddy Reverse Proxy | ❌ Missing | `Caddyfile` not in repo |
| `.env` in Git | ⚠️ Not tracked (good) | But exists in working dir with dev values |

---

## 1. Production Configuration Drift (Known from Roadmap)

*Items documented in `BMP_Remaining_Work_Security_Release_Roadmap.md` as "server-only fixes" awaiting verification.*

| ID | Component | Issue | Roadmap Reference | Verification Status |
|----|-----------|-------|-------------------|---------------------|
| PC-01 | Caddy Reverse Proxy | Routing: `/api/health` → Next.js, `/api/v1/*` → FastAPI, block `/docs`, `/redoc`, `/openapi.json` | Section 4.6 | ❌ Pending VPS |
| PC-02 | Alembic Migration | `alembic_version.version_num` column length extended from 32→64 chars (Phase 8 fix) | Section 4.6 | ❌ Pending VPS |
| PC-03 | Dockerfile Targets | Production images must use `target: prod` not `target: dev` | Section 4.5 | ❌ Pending VPS |
| PC-04 | Network/Firewall | AWS SG + UFW: only 22 (restricted), 80, 443 public; internal services isolated | Section 4.1 | ❌ Pending VPS |
| PC-05 | Secrets Rotation | All production secrets (DB, JWT, MinIO, SMTP) must be rotated from dev defaults | Section 4.2 | ❌ Pending VPS |
| PC-06 | Health Checks | Production health endpoints must be comprehensive (DB, Redis, MinIO connectivity) | Section 4.6 | ❌ Pending VPS |

---

## 2. Code Changes Requiring Verification

*Backend/frontend changes that may have been applied to production server but not committed to Git.*

| Area | Suspected Drift | Evidence | Verification Method |
|------|-----------------|----------|---------------------|
| Customer Portal Auth | May be deployed but backend portal APIs missing | `CURRENT_PHASE.md` claims "COMPLETE" but `customer-portal` routes don't exist | `curl /customer-portal/...` on prod |
| Shop Creation | Owner onboarding may be manual | `POST /shops` doesn't create owner atomically | Check prod shop creation flow |
| Staff Management | UI bugs reported | Three-dot menu, SHOP_OWNER role issues | Test prod staff management |
| Rate Limiting | May not be enabled | No `slowapi` in requirements | Check auth endpoint responses |
| Security Headers | May be missing | No middleware visible in codebase | `curl -I` on prod endpoints |

---

## 3. Database State Verification

*Required once VPS access is obtained.*

| Check | Query/Command | Expected |
|-------|---------------|----------|
| Migration head | `alembic current` | Matches latest in repo (`4b5174192b0d`) |
| Applied migrations | `alembic history --verbose` | All repo migrations applied in order |
| `alembic_version.version_num` | `SELECT version_num FROM alembic_version` | Length 64, value matches head |
| Customer accounts table | `SELECT count(*) FROM customer_accounts` | > 0 if portal in use |
| Shop ownership | `SELECT s.id, s.name, m.user_id, m.role FROM shops s JOIN memberships m ON m.shop_id=s.id WHERE m.role='SHOP_OWNER'` | Every shop has ≥1 owner |
| Refresh token revocation | `SELECT count(*) FROM refresh_token_revocation` | Table exists, cleanup job runs |

---

## 4. Infrastructure Verification Checklist

*To be completed once VPS access granted.*

### 4.1 Network & Firewall
- [ ] AWS Security Group: Inbound 22 (admin CIDR only), 80, 443
- [ ] UFW status matches SG rules
- [ ] Docker networks: services not exposed on host (5432, 6379, 9000, 9001, 8000)
- [ ] Only Caddy listens on 80/443

### 4.2 Secrets
- [ ] `.env` not in Git history (`git log --all --full-history -- .env`)
- [ ] `POSTGRES_PASSWORD` ≠ `change-me-db-password`
- [ ] `JWT_SECRET_KEY` ≠ `change-me-generate-a-random-secret`
- [ ] `MINIO_SECRET_KEY` ≠ `change-me-minio-secret`
- [ ] SMTP/API keys configured
- [ ] `.env` file permissions: `600`, owned by deploy user

### 4.3 Containers
- [ ] All containers run as non-root (UID 1000)
- [ ] Capabilities dropped (`drop: [ALL]` in compose)
- [ ] Read-only root filesystem (except `/tmp`, volumes)
- [ ] Resource limits set (CPU, memory)
- [ ] Health checks comprehensive (DB, Redis, MinIO)

### 4.4 Backups
- [ ] `pg_dump` daily cron configured
- [ ] MinIO `mc mirror` daily cron configured
- [ ] Backup encryption enabled
- [ ] Restore test performed in last 30 days
- [ ] RPO/RTO documented with owner

### 4.5 Monitoring
- [ ] Uptime checks: homepage, `/api/health`, `/api/v1/health`
- [ ] Disk alert > 80%
- [ ] Memory/CPU alert > 85% sustained
- [ ] DB connections alert > 80% pool
- [ ] Redis memory alert > 80% maxmemory
- [ ] Cert expiry alert < 30 days
- [ ] Backup age alert > 26 hours
- [ ] 5xx rate alert > 1%
- [ ] Log centralization (Loki/ELK/syslog)

### 4.6 Caddy Reverse Proxy
- [ ] `Caddyfile` exists and version-controlled
- [ ] `/api/health` → Next.js `:3000/api/health`
- [ ] `/api/v1/*` → FastAPI `:8000/api/v1/*`
- [ ] `/*` → Next.js `:3000`
- [ ] `/docs`, `/redoc`, `/openapi.json` → 404
- [ ] TLS automatic via ACME (Let's Encrypt/ZeroSSL)
- [ ] HSTS, security headers configured

---

## 5. Reconciliation Log

*To be filled after VPS access obtained.*

| Date | Action | Files Changed | Commit | Verified By |
|------|--------|---------------|--------|-------------|
| — | — | — | — | — |

---

## 6. Known Production-Specific Behaviors

*Documented behaviors that differ from development and must be preserved.*

| Behavior | Description | Config Location |
|----------|-------------|-----------------|
| Platform Owner Bootstrap | One-time creation via `BOOTSTRAP_PLATFORM_OWNER_*` env vars | `.env` (dev only; removed after bootstrap) |
| MinIO Bucket | Created by `minio-init` service on first deploy | `docker-compose.yml` → `minio-init` |
| Migration Column Width | `alembic_version.version_num` = VARCHAR(64) | Migration `0008_create_billing_payment_tables.py` fix |
| Customer Portal Auth | Separate from staff/platform; uses `x-shop-id` header | `customer_auth_router.py` |

---

## 7. Next Steps

1. **Obtain VPS access** — SSH credentials, IP, AWS console access
2. **Run verification queries** (Section 3) — capture output
3. **Audit network/firewall** (Section 4.1) — screenshot SG/UFW rules
4. **Verify secrets** (Section 4.2) — rotate all from dev defaults
5. **Create production configs** — `docker-compose.prod.yml`, `Caddyfile`
6. **Commit verified production state** — single reconciliation commit
7. **Tag release candidate** — after all drift resolved

---

## Appendix: Commands for VPS Reconciliation

```bash
# Capture production state
ssh <vps> "
  cd /opt/bmp &&
  git status &&
  git log --oneline -5 &&
  docker compose -f docker-compose.prod.yml ps &&
  docker compose -f docker-compose.prod.yml exec backend alembic current &&
  docker compose -f docker-compose.prod.yml exec postgres psql -U bmp_user -d bmp -c 'SELECT version_num FROM alembic_version;' &&
  curl -s http://localhost/health &&
  curl -s http://localhost/api/v1/health &&
  curl -I http://localhost/api/v1/docs 2>&1 | head -1
"
```

---

**End of Document** — Update after VPS reconciliation complete.