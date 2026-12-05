# Business Management Portal — Implementation Plan

**Plan Date:** 2026-12-06  
**Auditor:** Claude Code  
**Based on:** `BMP_Remaining_Work_Security_Release_Roadmap.md` and `docs/audits/REMAINING_WORK_AUDIT.md`

---

## Overview

This implementation plan provides a dependency-ordered execution sequence for all remaining work, organized into phases with clear exit gates, deliverables, and verification criteria.

---

## Phase 0: Audit & Reconciliation (Week 1)

**Objective:** Establish a verified baseline of production state and fix critical Git/repository issues.

### Dependencies
- None (starting point)

### Tasks

| # | Task | Owner | Deliverable | Verification |
|---|------|-------|-------------|--------------|
| 0.1 | Complete repository audit | Claude | `docs/audits/REMAINING_WORK_AUDIT.md` | ✓ Done |
| 0.2 | Obtain VPS access | Project Owner | SSH/VPN credentials, server inventory | Can access production VPS |
| 0.3 | Capture production state | Claude | `docs/operations/PRODUCTION_CHANGELOG.md` | All server files diffed vs Git |
| 0.4 | Reconcile Git ↔ VPS | Claude | List of server-only changes | No uncommitted production changes |
| 0.5 | Fix `.gitignore` | Claude | Updated `.gitignore` | `.env`, `secrets/`, `*.key`, `*.pem` excluded; `frontend/next-env.d.ts` included |
| 0.6 | Create production deployment configs | Claude | `docker-compose.prod.yml`, `Caddyfile`, `deploy/` | Configs validate; health routes correct |

### Exit Gate
- [ ] Production state documented
- [ ] All server-only changes identified and plan to merge created
- [ ] `.gitignore` verified clean
- [ ] Production Docker configs created and validated locally

---

## Phase 1: Customer Portal Backend APIs (Week 1-2) — **P0 BLOCKER**

**Objective:** Implement all 7 missing customer portal backend endpoints with proper tenant isolation and ownership validation.

### Dependencies
- Phase 0 complete (verified audit baseline)

### Tasks

| # | Task | Owner | Deliverable | Verification |
|---|------|-------|-------------|--------------|
| 1.1 | Create portal module structure | Claude | `backend/app/modules/customers/portal/` with `__init__.py`, `schemas.py`, `service.py`, `router.py`, `dependencies.py` | Module imports without errors |
| 1.2 | Implement `GET /customer-portal/{shop_id}/applications` | Claude | Endpoint + service method | Returns paginated applications for authenticated customer only |
| 1.3 | Implement `GET /customer-portal/{shop_id}/applications/{id}` | Claude | Endpoint + service method | Returns single application; 403 if wrong customer/shop |
| 1.4 | Implement `GET /customer-portal/{shop_id}/documents` | Claude | Endpoint + service method | Returns paginated documents with signed URLs |
| 1.5 | Implement `GET /customer-portal/{shop_id}/payments` | Claude | Endpoint + service method | Returns paginated payments for customer's billings |
| 1.6 | Implement `GET /customer-portal/{shop_id}/profile` | Claude | Endpoint + service method | Returns customer profile data |
| 1.7 | Implement `PATCH /customer-portal/{shop_id}/profile` | Claude | Endpoint + service method | Updates allowed fields; validates mobile uniqueness |
| 1.8 | Implement `POST /customer-portal/{shop_id}/change-password` | Claude | Endpoint + service method | Verifies current password; hashes new; updates `password_changed_at` |
| 1.9 | Register portal router in main API | Claude | Updated `backend/app/api/v1/router.py` | Routes appear in OpenAPI schema |
| 1.10 | Add integration tests | Claude | `backend/tests/test_customer_portal.py` | All 7 endpoints tested: happy path, cross-customer (403), cross-shop (403), not found (404) |
| 1.11 | Run full test suite | Claude | Test results | `pytest -v` → all tests pass (169+) |
| 1.12 | Verify frontend build | Claude | Build output | `npm run build` → success |
| 1.13 | Manual E2E verification | Claude | Screenshots/logs | All 7 portal pages load and function |

### Exit Gate
- [ ] All 7 backend endpoints implemented and registered
- [ ] Integration tests pass for all endpoints
- [ ] Cross-customer/cross-shop access returns 403/404
- [ ] Full backend test suite passes
- [ ] Frontend build passes
- [ ] All 7 portal pages functional

---

## Phase 2: Shop Creation + Owner Onboarding (Week 2)

**Objective:** Make shop creation atomic with owner assignment.

### Dependencies
- Phase 1 complete (portal APIs working)

### Tasks

| # | Task | Owner | Deliverable | Verification |
|---|------|-------|-------------|--------------|
| 2.1 | Extend `ShopCreateRequest` schema | Claude | Updated `schemas.py` | Owner fields: `owner_full_name`, `owner_email`, `owner_mobile` |
| 2.2 | Implement atomic shop + owner creation | Claude | Updated `service.py` + `router.py` | Single transaction; rollback on any failure |
| 2.3 | Implement invitation/set-password flow | Claude | New endpoint + email template | No plaintext passwords; secure token expiry |
| 2.4 | Add audit events for shop creation & owner assignment | Claude | Audit log entries | `shop.created`, `shop.owner_assigned` in audit |
| 2.5 | Add tests | Claude | `backend/tests/test_shops_platform.py` additions | Rollback, duplicates, owner login, isolation |
| 2.6 | Update frontend shop creation UI | Claude | Updated platform shop creation form | Owner fields visible; submission works |

### Exit Gate
- [ ] Shop creation creates owner atomically
- [ ] Owner can authenticate via shop login flow
- [ ] No duplicate shops/owners on repeated submissions
- [ ] Tests pass for transaction rollback and edge cases

---

## Phase 3: Staff Management Fixes (Week 2-3)

**Objective:** Fix reported production UI bugs in staff management.

### Dependencies
- Phase 1 complete (independent but parallel-friendly)

### Tasks

| # | Task | Owner | Deliverable | Verification |
|---|------|-------|-------------|--------------|
| 3.1 | Audit frontend staff components | Claude | Component inventory + issues list | All create/edit/role-change components identified |
| 3.2 | Centralize role options | Claude | Shared constants/hook | Single source for `SHOP_OWNER`, `SHOP_MANAGER`, `STAFF`, `FINANCIAL_STAFF` |
| 3.3 | Fix three-dot menu handler | Claude | Fixed component | Menu opens only; no mutation on click |
| 3.4 | Fix `SHOP_OWNER` role validation | Claude | Backend + frontend fix | Role change to `SHOP_OWNER` succeeds with correct permissions |
| 3.5 | Add last-owner protection | Claude | Backend validation + frontend warning | Cannot deactivate/demote last owner |
| 3.6 | Add audit logging for role changes | Claude | Audit entries | `staff.role_changed`, `staff.activated`, `staff.deactivated` |
| 3.7 | Add tests | Claude | Unit + integration tests | All mutations tested; unauthorized returns 403 |

### Exit Gate
- [ ] Three-dot menu only opens (no side effects)
- [ ] Create and Change Role forms use same role source
- [ ] Valid role changes work; unauthorized fail safely
- [ ] Last-owner protection tested
- [ ] Regression tests pass

---

## Phase 4: Security Audit & Hardening (Week 3-4)

**Objective:** Complete threat-model-led security review and implement missing protections.

### Dependencies
- Phase 1 complete (portal APIs need security review)

### Tasks

| # | Task | Owner | Deliverable | Verification |
|---|------|-------|-------------|--------------|
| 4.1 | Threat model review | Claude | `docs/security/THREAT_MODEL.md` | STRIDE analysis for all components |
| 4.2 | Verify Argon2id parameters | Claude | Config review | `memory_cost`, `time_cost`, `parallelism` meet 2024+ standards |
| 4.3 | Implement rate limiting on auth endpoints | Claude | Middleware/dependency | Login, refresh, password reset limited |
| 4.4 | Implement CSRF protection for cookie auth | Claude | Middleware | Double-submit cookie or SameSite strict |
| 4.5 | Add security headers middleware | Claude | Middleware | CSP, HSTS, X-Frame-Options, etc. |
| 4.6 | Verify cookie flags (HttpOnly, Secure, SameSite) | Claude | Code review | All auth cookies properly configured |
| 4.7 | Restrict CORS to exact origins | Claude | Config update | No wildcard with credentials |
| 4.8 | Disable `/docs`, `/redoc`, `/openapi.json` in production | Claude | Config/environment | 404 in production mode |
| 4.9 | Dependency vulnerability scan | Claude | `pip-audit`, `npm audit` reports | No critical/high unaddressed |
| 4.10 | Container hardening | Claude | Updated Dockerfiles | Non-root user, dropped capabilities, read-only fs |
| 4.11 | Verify no secrets in frontend bundles | Claude | Build analysis | No `NEXT_PUBLIC_*` secrets |

### Exit Gate
- [ ] Threat model documented
- [ ] All critical/high findings from roadmap section 3.3 addressed
- [ ] Security headers present in production responses
- [ ] Rate limiting active on sensitive endpoints
- [ ] Production API docs disabled
- [ ] Containers run as non-root
- [ ] Dependency scan clean

---

## Phase 5: Infrastructure & Operations (Week 4-5)

**Objective:** Production-grade infrastructure with monitoring, backups, and recovery.

### Dependencies
- Phase 0 complete (VPS access required)
- Phase 4 complete (security baseline)

### Tasks

| # | Task | Owner | Deliverable | Verification |
|---|------|-------|-------------|--------------|
| 5.1 | Network/firewall audit | Project Owner + Claude | `docs/operations/NETWORK_AUDIT.md` | Only 22, 80, 443 public; DB/Redis/MinIO private |
| 5.2 | Rotate all production secrets | Project Owner | Updated `.env.prod` | New secrets; old revoked; services healthy |
| 5.3 | Automated encrypted PostgreSQL backups | Project Owner | Backup script + schedule | Daily backups; off-server storage; retention policy |
| 5.4 | MinIO/object storage backup | Project Owner | Backup script | Consistent with DB backup |
| 5.5 | Restore drill to staging | Project Owner + Claude | Restore test report | Staging restored from backup; data verified |
| 5.6 | Uptime monitoring | Project Owner | Monitoring config | Homepage, API health, dependencies checked |
| 5.7 | Alerting rules | Project Owner | Alert config | 5xx, health failure, disk, backup failure, cert expiry |
| 5.8 | Log centralization + redaction | Project Owner | Log config | Structured logs; PII/secrets redacted |
| 5.9 | Incident runbook | Project Owner | `docs/operations/INCIDENT_RUNBOOK.md` | Detect, contain, preserve, recover, notify, postmortem |

### Exit Gate
- [ ] Network rules verified and documented
- [ ] All production secrets rotated
- [ ] Automated backups running + restore drill successful
- [ ] Monitoring and alerting active
- [ ] Incident runbook documented

---

## Phase 6: E2E Testing & Performance (Week 5-6)

**Objective:** Comprehensive test coverage and performance baselines.

### Dependencies
- Phase 1 complete (portal APIs)
- Phase 2 complete (shop creation)
- Phase 3 complete (staff management)

### Tasks

| # | Task | Owner | Deliverable | Verification |
|---|------|-------|-------------|--------------|
| 6.1 | Set up Playwright | Claude | `playwright.config.ts`, test structure | Runs locally and in CI |
| 6.2 | Platform Owner workflow tests | Claude | Playwright tests | Login, shop CRUD, owner assignment, manager assignment |
| 6.3 | Shop Owner workflow tests | Claude | Playwright tests | Login, staff, customers, services, applications, documents, payments, receipts, reports |
| 6.4 | Staff/Manager workflow tests | Claude | Playwright tests | Permissions, assigned applications, document upload |
| 6.5 | Customer portal workflow tests | Claude | Playwright tests | Login, dashboard, applications, documents, payments, profile, password |
| 6.6 | Financial Staff workflow tests | Claude | Playwright tests | Billing, payments, receipts, reports |
| 6.7 | Cross-tenant isolation tests | Claude | Playwright tests | 2 shops, multiple users; verify no cross-access |
| 6.8 | API contract tests | Claude | Schema validation tests | Frontend/backend drift detection |
| 6.9 | Load testing baseline | Project Owner | Locust/k6 scripts + results | p50/p95/p99, error rate, resource usage |
| 6.10 | Query optimization | Claude | Added indexes + query plans | Slow queries identified and optimized |
| 6.11 | Connection pool tuning | Claude | Pool config | No pool exhaustion under load |

### Exit Gate
- [ ] Playwright tests for all 6 roles + customer portal
- [ ] Cross-tenant isolation verified
- [ ] API contract tests catch drift
- [ ] Load test baseline documented
- [ ] Query optimizations applied

---

## Phase 7: Documentation & Release (Week 6)

**Objective:** Complete all documentation and prepare release candidate.

### Dependencies
- All previous phases complete

### Tasks

| # | Task | Owner | Deliverable | Verification |
|---|------|-------|-------------|--------------|
| 7.1 | Architecture documentation | Claude | `docs/architecture/` | Components, request flow, tenant resolution, auth flow |
| 7.2 | Database ERD | Claude | `docs/database/ERD.md` | Tables, relationships, indexes |
| 7.3 | API documentation | Claude | `docs/api/` | OpenAPI export + auth examples |
| 7.4 | Role/permission matrix | Claude | `docs/rbac/MATRIX.md` | All roles × all permissions |
| 7.5 | Customer portal ownership model | Claude | `docs/portal/OWNERSHIP.md` | Token → customer → shop → resources |
| 7.6 | Environment variable reference | Claude | `docs/config/ENV.md` | All vars with safe placeholders |
| 7.7 | Production deployment guide | Project Owner + Claude | `docs/deployment/PRODUCTION.md` | DNS, Cloudflare, AWS, Docker, TLS, migrations, bootstrap, health, backup, rollback |
| 7.8 | Troubleshooting guide | Claude | `docs/operations/TROUBLESHOOTING.md` | Common issues + resolutions |
| 7.9 | Release notes + versioning | Claude | `CHANGELOG.md`, `RELEASE_NOTES_v1.0.md` | Version, features, fixes, migrations, config changes, known issues, upgrade steps |
| 7.10 | CI/CD pipeline | Claude | `.github/workflows/` | Lint, type-check, test, build, scan, deploy |
| 7.11 | Release candidate build | Project Owner | Tagged Docker images | Clean build from tag; smoke tests pass |
| 7.12 | Owner approval | Project Owner | Signed release checklist | All acceptance criteria met |

### Exit Gate
- [ ] All documentation complete and reviewed
- [ ] Deployment guide tested on clean environment
- [ ] CI/CD pipeline runs successfully
- [ ] Release candidate built and smoke-tested
- [ ] Owner approves release

---

## Dependency Graph

```
Phase 0 (Audit & Reconciliation)
    │
    ├── Phase 1 (Customer Portal APIs) ──────────────┐
    │                                                │
    ├── Phase 2 (Shop Creation + Owner) ─────────────┤
    │                                                │
    ├── Phase 3 (Staff Fixes) ───────────────────────┤
    │                                                │
    └── Phase 4 (Security Audit) ────────────────────┤
                                                       ▼
                                              Phase 5 (Infrastructure)
                                                       │
                                                       ▼
                                              Phase 6 (E2E Testing)
                                                       │
                                                       ▼
                                              Phase 7 (Documentation & Release)
```

---

## Resource Requirements

| Phase | Backend Dev | Frontend Dev | DevOps/Infra | Project Owner |
|-------|-------------|--------------|--------------|---------------|
| 0 | ✓ | | ✓ | ✓ (VPS access) |
| 1 | ✓ | | | |
| 2 | ✓ | ✓ | | |
| 3 | ✓ | ✓ | | |
| 4 | ✓ | | ✓ | |
| 5 | | | ✓ | ✓ (secrets, AWS, monitoring) |
| 6 | ✓ | ✓ | ✓ | |
| 7 | ✓ | ✓ | ✓ | ✓ (approval) |

---

## Risk Mitigation

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| VPS access delayed | Blocks Phase 0, 5 | Medium | Start Phase 1-4 in parallel; use local Docker for infra tasks |
| Portal API implementation reveals more gaps | Delays Phase 1 | Low | Thorough audit already done; models exist |
| Security audit finds critical issues | Delays Phase 4 | Medium | Time-boxed; critical-only for release; others to backlog |
| Load test reveals major bottlenecks | Delays Phase 6 | Low | Baseline first; optimize incrementally |
| Owner unavailable for approval | Delays Phase 7 | Low | Async review; documented checklist |

---

## Success Metrics

| Metric | Target |
|--------|--------|
| Backend test pass rate | 100% (169+ tests) |
| Frontend build | Success |
| Portal page functionality | 7/7 pages working |
| Cross-tenant isolation | 0 leaks in tests |
| Security critical findings | 0 unresolved |
| Backup restore time | < RTO (define with owner) |
| Load test p95 latency | < 500ms (define with owner) |
| Documentation completeness | 100% of roadmap items |
| CI/CD pipeline | Green on main branch |

---

## Approval

This implementation plan requires approval before execution begins.

**Reviewed by:** _________________________ **Date:** ___________

**Approved by:** _________________________ **Date:** ___________