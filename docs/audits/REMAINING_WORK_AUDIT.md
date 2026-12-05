# Business Management Portal — Remaining Work Audit

**Audit Date:** 2026-12-06  
**Auditor:** Claude Code  
**Baseline Documents:** `CURRENT_PHASE.md`, `PROJECT_STATUS.md`, `PHASE_HISTORY.md`, `DEVELOPMENT_RULES.md`, `BMP_Remaining_Work_Security_Release_Roadmap.md`

---

## Executive Summary

| Category | Total Items | DONE | PARTIAL | MISSING | BLOCKED | NOT APPLICABLE |
|----------|-------------|------|---------|---------|---------|----------------|
| P0 Critical Defects | 4 | 0 | 1 | 3 | 0 | 0 |
| P1 Phase 12 (Polish) | 6 | 0 | 0 | 6 | 0 | 0 |
| P1 Infrastructure | 6 | 0 | 0 | 6 | 0 | 0 |
| P2 Product Readiness | 9 | 0 | 0 | 9 | 0 | 0 |
| P2 Quality/CI/CD | 10 | 0 | 0 | 10 | 0 | 0 |
| **Total** | **35** | **0** | **1** | **34** | **0** | **0** |

**Key Finding:** Phase 11 (Customer Portal) is **reported as COMPLETE AND VERIFIED** in project status documents, but **the backend API endpoints that the frontend portal calls DO NOT EXIST**. This is a critical functional gap (P0 item 2.1).

---

## 1. P0 — Critical Functional and Production Defects

### 2.1 Customer Portal Backend API Gap — **MISSING**

**Finding:** The frontend `customerPortalApi` in `frontend/lib/api.ts` calls `/customer-portal/{shopId}/...` endpoints that **do not exist in the backend**.

**Evidence:**

#### Frontend Calls (from `frontend/lib/api.ts` lines 1490-1558):

| Frontend Method | HTTP Method | Expected Backend Endpoint | Frontend File/Line |
|----------------|-------------|--------------------------|-------------------|
| `customerPortalApi.listApplications()` | GET | `/customer-portal/{shopId}/applications` | `api.ts:1492-1499` |
| `customerPortalApi.getApplication()` | GET | `/customer-portal/{shopId}/applications/{id}` | `api.ts:1502-1506` |
| `customerPortalApi.listDocuments()` | GET | `/customer-portal/{shopId}/documents` | `api.ts:1510-1517` |
| `customerPortalApi.listPayments()` | GET | `/customer-portal/{shopId}/payments` | `api.ts:1521-1527` |
| `customerPortalApi.getProfile()` | GET | `/customer-portal/{shopId}/profile` | `api.ts:1531-1534` |
| `customerPortalApi.updateProfile()` | PATCH | `/customer-portal/{shopId}/profile` | `api.ts:1538-1544` |
| `customerPortalApi.changePassword()` | POST | `/customer-portal/{shopId}/change-password` | `api.ts:1548-1557` |

#### Backend Routes Registered (`backend/app/api/v1/router.py`):
- Only `/api/v1/customer-auth/*` routes exist (login, refresh, logout, me)
- **No** `/customer-portal/*` routes registered
- Backend module structure: `backend/app/modules/customers/` has only `auth/` submodule — **no `portal/` submodule exists**

#### Frontend Pages Using These APIs (all in `frontend/app/portal/[shopId]/`):
- `dashboard/page.tsx` — calls `listApplications`, `listDocuments`, `listPayments`, `getProfile`
- `applications/page.tsx` — calls `listApplications`
- `applications/[id]/page.tsx` — calls `getApplication` (needs verification)
- `documents/page.tsx` — calls `listDocuments`
- `payments/page.tsx` — calls `listPayments`
- `profile/page.tsx` — calls `getProfile`, `updateProfile`
- `settings/page.tsx` — calls `changePassword`

#### Backend Models Available for Portal Queries:
- `CustomerAccount` — authentication identity with `shop_id`, `customer_id`, `email`, `status`
- `Customer` — profile data with `shop_id`, `name`, `mobile`, `email`, `address`, `status`
- `Application` — has `shop_id`, `customer_id`, `service_id`, `status`, `application_number`, `application_data`
- `Document` — has `shop_id`, `application_id`, `customer_id` (via application), `status`, `storage_key`
- `Billing` — has `shop_id`, `customer_id`, `payment_status`, `total_amount`, `balance_amount`
- `Payment` — has `shop_id`, `billing_id`, `amount`, `payment_method`, `paid_at`

#### Backend Auth Dependencies Already Implemented (`backend/app/modules/customers/auth/dependencies.py`):
- `get_current_customer` — validates Bearer access token, returns `CustomerAccount`
- `get_customer_shop` — verifies route `shop_id` matches `customer_account.shop_id`
- `get_customer` — verifies route `customer_id` matches `customer_account.customer_id`

**Risk:** **CRITICAL** — All 7 customer portal pages will fail at runtime with 404/500 errors. The "COMPLETE AND VERIFIED" status in `CURRENT_PHASE.md` and `PROJECT_STATUS.md` is **incorrect**.

**Recommendation:** Implement missing backend endpoints in a new `backend/app/modules/customers/portal/` submodule with proper tenant/customer ownership validation.

---

### 2.2 Shop Creation Must Create/Assign First Shop Owner — **PARTIAL**

**Finding:** Shop creation endpoint (`POST /api/v1/shops` in `backend/app/modules/shops/router.py`) only accepts `code`, `name`, `slug`. Owner assignment is a separate step via `/shops/{shop_id}/memberships`.

**Evidence:**
- `ShopCreateRequest` schema (in `backend/app/modules/shops/schemas.py`): only `code`, `name`, `slug`, optional `owner_user_id`
- `create_shop` service: creates shop only, no owner membership
- Frontend platform shop creation UI: needs verification

**Risk:** MEDIUM — Shops can exist without owners. Platform admin must manually assign owner afterward.

**Recommendation:** Extend shop creation to accept owner details and atomically create shop + owner membership in one transaction.

---

### 2.3 Shop Staff Management Bugs — **MISSING** (needs frontend investigation)

**Finding:** Reported production UI issues:
1. Create Staff form doesn't show `Shop Owner` role; Change Role does
2. Selecting `Shop Owner` in Change Role returns "Failed to change role"
3. Three-dot menu appears to deactivate instead of opening menu
4. Inconsistent role arrays between create/change components

**Evidence:** Not yet verified in codebase. Need to inspect:
- Frontend staff management components
- Backend role validation for `SHOP_OWNER`
- Membership role enum and permissions

**Risk:** MEDIUM — Staff management UX broken; potential RBAC bypass.

**Recommendation:** Audit frontend staff components and backend role validation; centralize role options; fix menu handler.

---

### 2.4 Production Source-Control Reconciliation — **MISSING** (needs VPS access)

**Finding:** Cannot verify — no VPS access. No `Caddyfile`, `docker-compose.prod.yml`, or `deploy/` directory found in repository.

**Evidence:**
- `docker-compose.yml` is development-only (ports exposed, dev targets)
- No production deployment configs in repo
- Roadmap mentions server-only fixes: Caddyfile routing, Alembic revision ID length, Dockerfile fixes

**Risk:** HIGH — Production deployment not reproducible from Git. Secrets may be exposed.

**Recommendation:** Obtain VPS access to capture production state; reconcile with Git; create production deployment configs.

---

## 2. P1 — Phase 12: Final Polish and Release Preparation

### 3.1 End-to-End Integration Testing — **MISSING**

**Finding:** No Playwright tests exist. Backend has 169 unit/integration tests but no multi-role, multi-tenant E2E test matrix.

**Evidence:**
- `backend/tests/` contains only unit-style tests
- No `playwright.config.ts` or test files in frontend
- No CI configuration found (`.github/workflows/` empty or missing)

**Risk:** HIGH — No automated regression protection for critical user journeys.

**Recommendation:** Add Playwright tests for all 6 role workflows + customer portal; add CI pipeline.

---

### 3.2 Performance and Scalability — **MISSING**

**Finding:** No performance baselines, load tests, or query optimization evidence.

**Evidence:**
- No `locustfile.py`, `k6` scripts, or similar
- No database index analysis in migrations
- Pagination exists but max page sizes need verification

**Risk:** MEDIUM — Unknown production capacity limits.

**Recommendation:** Establish baseline metrics; add indexes from query plans; configure connection pools.

---

### 3.3 Security Audit — **MISSING**

**Finding:** No formal security audit performed. Several areas need verification per roadmap checklist.

**Evidence:**
- Argon2id params not verified against current best practices
- Cookie flags (HttpOnly, Secure, SameSite) — code review needed
- CSRF protection — not visibly implemented for cookie auth
- CORS origins — uses env var but needs exact origin list
- Security headers — no middleware visible
- Rate limiting — not found on auth endpoints
- API docs (`/docs`, `/redoc`) — not confirmed disabled in production

**Risk:** HIGH — Public VPS deployment without security hardening.

**Recommendation:** Perform threat-model-led audit; implement missing protections.

---

### 3.4 Documentation Completion — **PARTIAL**

**Finding:** Core docs exist (`README.md`, `CURRENT_PHASE.md`, `PROJECT_STATUS.md`, `PHASE_HISTORY.md`, `DEVELOPMENT_RULES.md`) but gaps per roadmap section 3.4.

**Missing:**
- Architecture diagram/request flow
- Database ERD
- API documentation with auth examples
- Role/permission matrix
- Customer portal ownership model
- Environment variable reference
- Production deployment/rollback procedures
- Troubleshooting guide

**Risk:** MEDIUM — Operational knowledge not captured.

**Recommendation:** Create missing docs in `docs/` structure.

---

### 3.5 Deployment Guides — **MISSING**

**Finding:** No production deployment guide. Development `docker-compose.yml` only.

**Evidence:**
- No `docker-compose.prod.yml`, `Caddyfile`, or TLS config
- No backup/restore procedures documented
- No DNS/Cloudflare/AWS security group docs
- No bootstrap Platform Owner safe-use documentation

**Risk:** HIGH — Cannot reliably deploy/recover production.

**Recommendation:** Create deployment guide after VPS reconciliation.

---

### 3.6 Release Notes — **MISSING**

**Finding:** No release notes, versioning scheme, or changelog for releases.

**Evidence:**
- `PHASE_HISTORY.md` tracks phase history but not release format
- No `CHANGELOG.md` or version tags visible

**Risk:** LOW (for now) — Needed for release candidate.

**Recommendation:** Define versioning; create release notes template.

---

## 3. P1 — Production Infrastructure Hardening

### 4.1 Network and Firewall — **MISSING** (needs VPS access)

**Finding:** Cannot verify AWS Security Groups, UFW, Docker network config.

**Risk:** HIGH — Public VPS may have over-permissive rules.

---

### 4.2 Secrets Management and Rotation — **MISSING**

**Finding:** `.env` exists in repo root (should be gitignored). No secret scanning in CI.

**Evidence:**
- `.env` file present (2131 bytes) — **should not be committed**
- `.gitignore` needs verification
- No `secrets/` directory audit

**Risk:** CRITICAL — Secrets in Git history if `.env` was committed.

---

### 4.3 Backups and Disaster Recovery — **MISSING**

**Finding:** No automated backups, restore tests, or RPO/RTO defined.

**Risk:** HIGH — No recovery capability.

---

### 4.4 Monitoring and Incident Response — **MISSING**

**Finding:** No uptime checks, alerting, log centralization, or runbooks.

**Risk:** HIGH — No operational visibility.

---

### 4.5 Container and Host Hardening — **MISSING**

**Finding:** Development Dockerfiles (target: dev). No non-root users, capability drops, or read-only filesystems.

**Risk:** MEDIUM — Containers run as root in production if not changed.

---

### 4.6 Reverse Proxy and Health Routing — **MISSING** (needs VPS)

**Finding:** No Caddyfile. Health routing (`/api/health` → Next.js, `/api/v1/*` → FastAPI) not configured.

**Risk:** HIGH — Production routing broken without reverse proxy.

---

## 4. P2 — Product Readiness and Business Workflows

| Item | Status | Notes |
|------|--------|-------|
| 5.1 Shop onboarding/lifecycle | MISSING | Owner invitation, trial, suspension, deletion policies undefined |
| 5.2 Staff/access administration | MISSING | Role matrix incomplete; last-owner protection not implemented |
| 5.3 Customer/application experience | MISSING | Status transition matrix, notifications, bulk ops not verified |
| 5.4 Documents | MISSING | Categories, tracking, retention policies need confirmation |
| 5.5 Payments/receipts/finance | MISSING | Refund/void workflows, tax compliance, reconciliation undefined |
| 5.6 Reports/exports | MISSING | CSV injection protection, background jobs, export audit missing |
| 5.7 Communications | MISSING | Mock providers only; real provider config, consent, opt-out missing |
| 5.8 Subscription/platform billing | MISSING | Plan limits, payment provider, entitlements not implemented |
| 5.9 UX/accessibility | MISSING | No accessibility audit; responsive/keyboard/focus states unverified |

---

## 5. P2 — Quality Engineering and CI/CD

| Item | Status | Notes |
|------|--------|-------|
| CI pipeline | MISSING | No `.github/workflows/` found |
| Migration checks | MISSING | No clean-DB migration test in CI |
| API contract tests | MISSING | No frontend/backend drift detection |
| Playwright tests | MISSING | None exist |
| Dependency scanning | MISSING | No `pip-audit`, `npm audit` in CI |
| Secret scanning | MISSING | No `truffleHog`, `git-secrets` in CI |
| Protected branches | UNKNOWN | GitHub settings not visible |
| Immutable images | MISSING | No SHA-tagged builds |
| Staging→prod promotion | MISSING | No staging environment |
| Release checklist | MISSING | Not documented |

---

## 6. Conflicts with Phase Rules

### Rule 14 Violation: "No Premature Future Modules"
- **Conflict:** `CURRENT_PHASE.md` and `PROJECT_STATUS.md` mark Phase 11 as "COMPLETE AND VERIFIED" but backend APIs are missing.
- **Resolution:** Phase 11 must be reclassified as **PARTIAL** until backend endpoints are implemented and tested.

### Rule 11 Violation: "Test Before Declaring Complete"
- **Conflict:** Phase 11 declared complete without backend route tests or E2E portal tests.
- **Resolution:** Add integration tests for all portal endpoints before marking complete.

### Rule 15 Violation: "Protect Existing Features"
- **Conflict:** Missing portal backend may break existing staff/platform auth if routes conflict.
- **Resolution:** Verify no route conflicts; test full auth matrix.

### Rule 18 Violation: "Interrupted Sessions - Do Not Start From Zero"
- **Status:** Current session correctly inspected existing state before planning.

---

## 7. Detailed Customer Portal API Audit

### 7.1 Endpoint-by-Endpoint Analysis

| # | Frontend API Call | Expected Backend Route | Actual Backend Route | Status | Auth Required | Tenant Isolation | Ownership Check |
|---|-------------------|------------------------|----------------------|--------|---------------|------------------|-----------------|
| 1 | `listApplications(shopId, params)` | `GET /customer-portal/{shopId}/applications` | **MISSING** | MISSING | Bearer token | `shop_id` from token | `customer_id` from token → filter `Application.customer_id` |
| 2 | `getApplication(shopId, applicationId)` | `GET /customer-portal/{shopId}/applications/{id}` | **MISSING** | MISSING | Bearer token | `shop_id` from token | `customer_id` from token → verify `Application.customer_id` |
| 3 | `listDocuments(shopId, params)` | `GET /customer-portal/{shopId}/documents` | **MISSING** | MISSING | Bearer token | `shop_id` from token | `customer_id` from token → filter via `Application.customer_id` |
| 4 | `listPayments(shopId, params)` | `GET /customer-portal/{shopId}/payments` | **MISSING** | MISSING | Bearer token | `shop_id` from token | `customer_id` from token → filter via `Billing.customer_id` |
| 5 | `getProfile(shopId)` | `GET /customer-portal/{shopId}/profile` | **MISSING** | MISSING | Bearer token | `shop_id` from token | `customer_id` from token → return `Customer` |
| 6 | `updateProfile(shopId, payload)` | `PATCH /customer-portal/{shopId}/profile` | **MISSING** | MISSING | Bearer token | `shop_id` from token | `customer_id` from token → update `Customer` |
| 7 | `changePassword(shopId, payload)` | `POST /customer-portal/{shopId}/change-password` | **MISSING** | MISSING | Bearer token | `shop_id` from token | `customer_id` from token → verify current password, update `CustomerAccount.hashed_password` |

### 7.2 Authentication & Authorization Analysis

**Current Auth Flow (Implemented):**
1. Customer logs in via `POST /api/v1/customer-auth/login` with `email`, `password`, `x-shop-id` header
2. Backend verifies credentials against `CustomerAccount` (email + shop_id)
3. Returns access token (JWT) in body, refresh token in HTTP-only cookie
4. Access token contains `sub` = `customer_account_id`
5. `get_current_customer` dependency decodes token, loads `CustomerAccount` from DB, verifies `status == "active"`

**Tenant Isolation (Already Implemented in Dependencies):**
- `get_customer_shop(shop_id, customer_account)` — raises `ForbiddenError` if `customer_account.shop_id != shop_id`
- `get_customer(customer_id, customer_account)` — raises `ForbiddenError` if `customer_account.customer_id != customer_id`

**Ownership Verification Needed for Each Endpoint:**
- Applications: Filter by `Application.customer_id == customer_account.customer_id`
- Documents: Join `Document → Application → Customer`, filter by `Application.customer_id == customer_account.customer_id`
- Payments: Join `Payment → Billing → Customer`, filter by `Billing.customer_id == customer_account.customer_id`
- Profile: Return `Customer` where `Customer.id == customer_account.customer_id`
- Change Password: Verify current password against `CustomerAccount.hashed_password`, update hash

### 7.3 Test Coverage

**Existing Tests:**
- `backend/tests/test_auth.py` — tests for staff/platform auth (`/api/v1/auth/*`)
- `backend/tests/test_customers.py` — tests for staff-facing customer management (`/api/v1/shops/{shop_id}/customers/*`)
- **NO tests for customer portal endpoints** (they don't exist)

**Missing Tests Required:**
- Customer login with valid/invalid credentials, lockout behavior
- Token refresh and rotation
- Logout revokes session
- Each portal endpoint: happy path, cross-customer access (403), cross-shop access (403), invalid IDs (404)
- Password change: current password required, strong validation, audit log

### 7.4 Implementation Plan for Portal Endpoints

**New Module Structure:**
```
backend/app/modules/customers/portal/
├── __init__.py
├── schemas.py          # Request/response models
├── service.py          # CustomerPortalService with tenant-isolated queries
├── router.py           # Protected endpoints with get_current_customer dependency
└── dependencies.py     # Reuse get_current_customer, get_customer_shop, get_customer from auth
```

**Endpoint Implementation Details:**

1. **GET /customer-portal/{shop_id}/applications**
   - Query params: `page`, `page_size`, `status`
   - Returns: `CustomerApplicationListResponse` (items, total, page, page_size, total_pages)
   - Query: `Application` where `shop_id == token.shop_id` AND `customer_id == token.customer_id`
   - Include: `service_name` from `Service` relationship

2. **GET /customer-portal/{shop_id}/applications/{application_id}**
   - Returns: `CustomerApplicationResponse`
   - Query: `Application` where `id == application_id` AND `shop_id == token.shop_id` AND `customer_id == token.customer_id`
   - 404 if not found, 403 if wrong shop/customer

3. **GET /customer-portal/{shop_id}/documents**
   - Query params: `page`, `page_size`, `status`
   - Returns: `CustomerDocumentListResponse`
   - Query: `Document` join `Application` where `Document.shop_id == token.shop_id` AND `Application.customer_id == token.customer_id`
   - Include: `signed_url` from document service (short-lived)

4. **GET /customer-portal/{shop_id}/payments**
   - Query params: `page`, `page_size`
   - Returns: `CustomerPaymentListResponse`
   - Query: `Payment` join `Billing` where `Payment.shop_id == token.shop_id` AND `Billing.customer_id == token.customer_id`
   - Include: `recorder_name` from `User` relationship

5. **GET /customer-portal/{shop_id}/profile**
   - Returns: `CustomerProfileResponse`
   - Query: `Customer` where `id == token.customer_id` AND `shop_id == token.shop_id`

6. **PATCH /customer-portal/{shop_id}/profile**
   - Body: `CustomerProfileUpdate` (name, email, mobile, address — restricted fields)
   - Returns: `CustomerProfileResponse`
   - Update: `Customer` where `id == token.customer_id` AND `shop_id == token.shop_id`
   - Validate: mobile uniqueness within shop (excluding archived), email format

7. **POST /customer-portal/{shop_id}/change-password**
   - Body: `ChangePasswordRequest` (current_password, new_password)
   - Returns: `{ message: string }`
   - Verify: `verify_password(current_password, customer_account.hashed_password)`
   - Update: `customer_account.hashed_password = hash_password(new_password)`
   - Update: `customer_account.password_changed_at = now()`
   - Audit log

**Register in Main Router:**
- Add to `backend/app/api/v1/router.py`: `from app.modules.customers.portal.router import router as customer_portal_router`
- `api_router.include_router(customer_portal_router, prefix="/customer-portal", tags=["customer-portal"])`

---

## 8. Priority Implementation Plan

### Phase 0: Audit & Reconciliation (Week 1)
1. **Complete this audit** ✓ (this document)
2. **Obtain VPS access** — capture production state
3. **Reconcile Git ↔ VPS** — identify all server-only changes
4. **Fix `.gitignore`** — ensure `.env`, secrets excluded
5. **Create production deployment configs** (`docker-compose.prod.yml`, `Caddyfile`)

### Phase 1: Customer Portal Backend APIs (Week 1-2) — **P0 BLOCKER**
1. Create `backend/app/modules/customers/portal/` module
2. Implement all 7 endpoint groups with:
   - Customer ownership validation (customer_id from auth token)
   - Tenant isolation (shop_id from token, not URL)
   - Pagination, sorting, consistent error responses
   - Audit logging
3. Add integration tests for each endpoint
4. Test cross-customer/cross-shop access returns 403/404
5. Verify frontend builds and all 7 pages work

### Phase 2: Shop Creation + Owner Onboarding (Week 2)
1. Extend `ShopCreateRequest` with owner fields
2. Atomic transaction: create shop + owner user + membership
3. Invitation/set-password flow (no plaintext passwords)
4. Audit events
5. Tests: rollback, duplicates, owner login, isolation

### Phase 3: Staff Management Fixes (Week 2-3)
1. Audit frontend staff components
2. Centralize role options
3. Fix three-dot menu handler
4. Fix `SHOP_OWNER` role validation
5. Add last-owner protection
6. Tests for all mutations

### Phase 4: Security Audit & Hardening (Week 3-4)
1. Threat-model review (auth, authz, API, DB, files, audit, deps)
2. Implement missing: rate limits, CSRF, security headers, cookie flags
3. Disable `/docs` in production
4. Dependency vulnerability scan + remediation
5. Container hardening (non-root, capabilities, read-only)

### Phase 5: Infrastructure & Operations (Week 4-5)
1. Network/firewall audit (AWS SG, UFW, Docker networks)
2. Secrets rotation (all production secrets)
3. Automated encrypted backups + restore drill
4. Monitoring/alerting (uptime, disk, DB, Redis, certs)
5. Log centralization + redaction

### Phase 6: E2E Testing & Performance (Week 5-6)
1. Playwright test matrix (6 roles + customer portal)
2. API contract tests
3. Load testing baseline
4. Query optimization from plans
5. Connection pool tuning

### Phase 7: Documentation & Release (Week 6)
1. Complete all missing docs
2. Deployment guide
3. Release notes + versioning
4. CI/CD pipeline
5. Release candidate + owner approval

---

## 9. Acceptance Criteria for Phase 1 (Customer Portal APIs)

| Criterion | Verification |
|-----------|--------------|
| Every frontend portal request maps to registered backend route | `grep -r "customer-portal" frontend/` → all routes exist in backend |
| No portal page uses mock/static data | All pages call `customerPortalApi` methods |
| Cross-customer access returns 403/404 | Integration test: customer A cannot access customer B's data |
| Cross-shop access returns 403/404 | Integration test: customer in shop A cannot access shop B resources |
| Documents via signed URLs only | Response contains `signed_url`, not direct MinIO path |
| Full backend tests pass | `pytest -v` → 169+ tests pass |
| Frontend build passes | `npm run build` → success |

---

## 10. Files Requiring Changes (Phase 1)

### New Files
```
backend/app/modules/customers/portal/
├── __init__.py
├── schemas.py          # Request/response models
├── service.py          # CustomerPortalService with tenant-isolated queries
├── router.py           # Protected endpoints with get_current_customer dependency
└── dependencies.py     # Reuse from auth or extend
```

### Modified Files
- `backend/app/api/v1/router.py` — register new portal router
- `backend/app/modules/customers/__init__.py` — export portal module
- `backend/app/core/roles.py` — verify `CUSTOMER_PORTAL_ACCESS` permission usage (or use existing auth dependency)
- `frontend/lib/api.ts` — verify all calls match implemented routes (should already match)

### Test Files
- `backend/tests/test_customer_portal.py` — integration tests for all endpoints

---

## 11. Next Steps

1. **Immediate:** Begin Phase 1 — implement missing Customer Portal backend endpoints
2. **Parallel:** Request VPS access for production reconciliation (Phase 0 item 2)
3. **Decision needed:** Confirm shop owner onboarding model (invitation vs. password) for Phase 2

---

**Audit Complete.** Ready to proceed with Phase 1 implementation upon approval.