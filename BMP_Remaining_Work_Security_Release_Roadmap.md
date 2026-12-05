# Business Management Portal — Remaining Work, Security Hardening & Release Roadmap

**Project:** Business Management Portal (BMP)  
**Purpose:** Master backlog and implementation instructions for Claude Code  
**Status baseline:** Based on the project status and production issues supplied by the project owner. This document is a proposed forward-looking backlog, not proof that every item is currently missing. Claude must inspect the repository, deployment, tests, and current phase documents before changing anything.

---

## 0. Mandatory instructions for Claude

Read this document completely, then inspect the repository and deployment configuration before implementation.

### Non-negotiable rules

1. **Do not rewrite the architecture.** Preserve the existing modular-monolith architecture and established conventions unless a documented defect requires a change.
2. **Do not assume an item is unfinished merely because it appears here.** Mark each item `DONE`, `PARTIAL`, `MISSING`, `BLOCKED`, or `NOT APPLICABLE` after verifying the code, tests, database, and deployment.
3. Read and obey `DEVELOPMENT_RULES.md`, `CURRENT_PHASE.md`, `PHASE_HISTORY.md`, README files, architecture documents, and module-specific documentation. Resolve conflicting instructions by reporting the conflict; do not silently override project rules.
4. Do not start implementation until you have produced a repository-grounded audit, identified dependencies, and proposed a safe execution order.
5. Do not mark a phase complete because tests pass alone. Require implementation review, relevant tests, migrations, frontend build, security checks, and deployment verification as applicable.
6. Never run destructive database commands, reset production data, drop tables, rewrite migration history, rotate production credentials, or modify firewall/cloud security-group rules without explicit approval and a verified recovery plan.
7. Never print, commit, upload, or include secrets in reports. Do not read out `.env` values. Do not commit `.env`, private keys, MinIO license files, credentials, production backups, customer documents, or real personal data.
8. Preserve tenant isolation. Never trust a frontend-supplied `shop_id` as authorization. Resolve tenant access from authenticated identity and verified membership/platform permissions.
9. Preserve Argon2id password hashing, secure token handling, append-only audit history, financial integrity, private document storage, and existing RBAC.
10. Make small, reviewable changes. Add regression tests for every confirmed bug. Do not bundle unrelated refactors into a security patch.
11. Before production deployment: show exact files changed, migration impact, commands, expected downtime, rollback steps, and verification commands. Ask for approval before executing production-impacting actions.
12. Update documentation and phase tracking only after the work is verified. Never change `CURRENT_PHASE.md` or `PHASE_HISTORY.md` just to make progress appear complete.

### Required initial deliverables

Create:
- `docs/audits/REMAINING_WORK_AUDIT.md` — item-by-item findings, evidence (file paths, routes, tests), status, risk, and recommendation.
- `docs/roadmap/IMPLEMENTATION_PLAN.md` — dependency-ordered plan with phase boundaries.
- `docs/operations/PRODUCTION_CHANGELOG.md` — verified production-only changes that need to be brought back into source control.

Do not duplicate this entire document into the repository unless the owner asks. Use it as the task specification.

---

## 1. Current known baseline

The project owner reports these phases as completed:

| Phase | Area | Reported status |
|---|---|---|
| 3.1 | Security, RBAC, multi-tenancy | Complete |
| 4 | Service management | Complete |
| 5 / 5.1 | Customer management | Complete |
| 6 | Application management | Complete |
| 7 | Document management | Complete |
| 8 | Billing and payments | Complete |
| 9 | Reports and financial analytics | Complete |
| 10 | Receipt generation and communication | Complete |
| 11 | Customer portal | Complete, but see critical API gap below |
| 12 | Final polish and release preparation | Reported as planned in the supplied status |

Reported verification:
- Backend suite: 169/169 passing.
- Frontend production build: passing.
- Production Docker services: reported healthy.
- Customer authentication module exists with Argon2id, short-lived access tokens, HTTP-only refresh cookies, Redis-backed revocation, lockout, and auth audit events.

**Important verification caveat:** A passing suite of 169 tests does not establish complete end-to-end coverage, production security, or that every frontend API route exists. The reported portal route mismatch and live shop/staff bugs must be investigated before release.

---

## 2. P0 — Critical functional and production defects

These are the first items to investigate and fix. Do not proceed to public launch until the critical items are resolved or explicitly accepted as launch blockers.

### 2.1 Customer Portal backend API gap

**Known finding from the supplied review:** The frontend `customerPortalApi` calls `/customer-portal/{shopId}/...` endpoints, but the review could not locate matching backend routes. The customer auth module currently exposes:
- `/api/v1/customer-auth/login`
- `/api/v1/customer-auth/refresh`
- `/api/v1/customer-auth/logout`
- `/api/v1/customer-auth/me`

The portal UI also expects data operations for applications, documents, payments, profile, and password changes.

**Tasks**
- Trace every call in `frontend` customer portal API clients and pages.
- Inventory every expected HTTP method, URL, request schema, response schema, auth requirement, and tenant/customer ownership rule.
- Search the entire backend router registration tree before concluding a route is absent.
- Implement missing endpoints in the existing customer module architecture (a `customers/portal/` submodule is a possible organization, not a mandatory design).
- Implement only the endpoints that the UI actually needs.
- Enforce that a customer can access only their own records, in the correct shop, through an authenticated customer portal session.
- Do not accept a customer ID, shop ID, application ID, or document ID from the client without verifying ownership and tenant membership.
- Use pagination, stable sorting, response schemas, and consistent error handling.
- Document the routes and add integration tests.

**Minimum portal endpoint coverage to verify**
- Dashboard summary.
- Paginated applications list.
- Application detail.
- Customer-owned document listing and secure download.
- Customer-owned payment history and receipt access, if supported by current product rules.
- Profile read/update with allowed-field restrictions.
- Password change requiring current password and strong validation.
- Logout/revocation and refresh behavior.

**Acceptance criteria**
- Every frontend portal request maps to a registered backend route.
- No portal page silently uses mock/static data in production.
- Cross-customer and cross-shop access tests return safe 403/404 responses.
- Documents are delivered only through short-lived signed URLs or the existing secure download mechanism.
- Full backend tests and frontend build pass.

### 2.2 Shop creation must create/assign the first Shop Owner

**Observed production UI issue:** Platform Shop creation currently asks only for Shop Name and Slug. Owner name, mobile, and email are not requested. A shop can therefore appear in the platform list without a clear owner onboarding flow.

**Tasks**
- Inspect the current shop creation schema, service, route, database relationships, and UI.
- Decide the intended onboarding model from existing documentation. If the shop owner is required at creation, add owner full name, mobile, email, and a secure initial-password or invitation flow.
- Prefer an invitation/set-password flow if the existing auth design supports it; do not email or display a permanent plaintext password.
- Create the shop, owner identity (or link an existing identity according to the current identity model), and `SHOP_OWNER` membership atomically in one database transaction.
- Roll back all related inserts if any step fails.
- Prevent duplicate owner memberships and duplicate email/mobile according to the existing identity and tenant uniqueness rules.
- Ensure the owner is assigned to the correct shop and can authenticate through the shop login flow.
- Add audit events for shop creation and owner assignment.
- Add tests for transaction rollback, duplicate identities, owner login, and tenant isolation.

**Acceptance criteria**
- No active shop is left ownerless if the business rules require an owner.
- Owner credentials are never stored or logged in plaintext.
- Repeated submissions do not create duplicate shops or owners.
- The new owner sees only the assigned shop.

### 2.3 Shop Staff management bugs

**Observed production UI issues**
1. The Create Staff form does not show `Shop Owner`, while Change Staff Role does show it.
2. Selecting `Shop Owner` in Change Staff Role returns “Failed to change role”.
3. Clicking the three-dot menu appears to deactivate the staff member rather than opening a menu.
4. The staff list and role-change behavior are inconsistent.

**Tasks**
- Trace the three-dot button event handler and ensure opening the menu has no mutation side effect.
- Add an explicit menu with View, Edit, Change Role, and Activate/Deactivate actions according to current product rules.
- Deactivation must require a separate explicit action and confirmation dialog.
- Activation must also be an explicit action with confirmation if appropriate.
- Centralize shop-role options. Do not maintain separate hard-coded role arrays in create and change-role components.
- Determine the actual intended role policy from `DEVELOPMENT_RULES.md`, RBAC definitions, permission matrix, and existing business rules. Do not assume every actor may assign every role.
- Fix the frontend/backend enum or validation mismatch for `SHOP_OWNER`.
- Enforce ownership invariants. Do not allow removal/deactivation/demotion of the last required owner. Do not add a database uniqueness constraint until the product rule (one owner vs multiple owners) is confirmed.
- Check whether the platform owner can assign a shop owner and whether shop owners can transfer ownership. Enforce these as explicit permissions.
- Ensure inactive staff cannot authenticate or use existing sessions/refresh tokens.
- Ensure role changes and membership status changes revoke or refresh authorization state where required.
- Record role change, activation, deactivation, and owner transfer in the audit log.
- Add frontend component tests and backend authorization tests.

**Acceptance criteria**
- Clicking the three-dot icon only opens/closes a menu.
- No mutation request is sent until a specific action is selected and confirmed where required.
- Create and Change Role forms use the same authoritative role source.
- Valid role changes work; unauthorized changes fail safely.
- Last-owner protections and cross-shop protections are tested.

### 2.4 Production source-control reconciliation

Production fixes were reportedly applied directly on the VPS. Verify the actual server and Git state before merging.

Potential server-only changes previously identified:
- `deploy/Caddyfile` — `/api/health` must route to Next.js; `/api/v1/*` must route to FastAPI.
- Alembic migration `61add31d7b16...` — safe handling of the old customer constraint/index.
- Alembic revision identifiers/dependencies for the billing/receipt migrations shortened to fit Alembic's default `version_num` width.
- `frontend/Dockerfile` — removal of a copy instruction for a missing `public` directory, if still applicable.
- `docker-compose.prod.yml` and related deployment files.
- Any other live fixes found by `git status`, `git diff`, and comparison with the deployed image/source.

**Tasks**
- Capture `git status`, tracked/untracked file lists, and diffs without exposing secrets.
- Compare VPS source with the intended GitHub branch and commit.
- Verify migration revision IDs are unique, within the DB column limit, and form one valid chain.
- Verify production DB's current Alembic head before any migration action.
- Bring verified source fixes into a reviewed commit.
- Never rewrite already-applied production migration history. If a migration has been applied, use a new forward migration for any further schema change.
- Do not commit `.env`, `secrets/`, MinIO license, backups, uploads, or credentials.
- Confirm `.gitignore` does not accidentally exclude required source files such as `frontend/next-env.d.ts`.
- Ensure the production deploy uses a known Git commit/tag, not untracked VPS-only source.

**Acceptance criteria**
- A clean clone of the release commit can build the production images.
- Migration chain can be checked from a clean database and safely upgraded from the current production head.
- No secret or production data appears in Git history.

---

## 3. P1 — Phase 12: Final polish and release preparation

Phase 12 is reported as planned. Execute it only after resolving P0 defects and confirming phase rules permit implementation.

### 3.1 End-to-end integration testing

Build a realistic test matrix across Platform Owner, Shop Owner, Shop Manager, Staff, Financial Staff, and Customer.

**Platform workflows**
- Platform owner login/logout/refresh.
- Create, view, edit, suspend/reactivate, and search shops.
- Assign/transfer shop ownership according to policy.
- Platform staff/manager permissions and shop assignment.
- Platform support workflows.

**Shop workflows**
- Owner login and initial setup.
- Staff creation, role changes, activation/deactivation.
- Customer creation/edit/archive/restore.
- Service creation/edit/archive and dynamic service fields.
- Application create/edit/assign/status transitions.
- Document upload, preview/download, replacement, archive/delete.
- Payment collection, partial payment, final payment, discount, refund/adjustment if supported.
- Receipt generation and communication.
- Reports and CSV export.
- Shop settings and profile.

**Customer portal workflows**
- Login, lockout, refresh, logout.
- View own applications/documents/payments.
- Update profile and password.
- Attempt to access another customer's IDs and another shop's resources.

**Test requirements**
- Use isolated test databases and object-storage buckets.
- Use synthetic data only.
- Cover happy paths, validation failures, authorization failures, concurrency, retries, and rollback.
- Add Playwright tests for the most important user journeys.
- Test at least two shops and multiple users per shop.
- Verify a request with a modified URL/query/body cannot cross tenant boundaries.

### 3.2 Performance and scalability

Measure before optimizing. Record a baseline and target.

- Add database indexes only from query-plan evidence; include tenant keys and common filters where justified.
- Review N+1 queries, unnecessary relationship loading, and large response payloads.
- Paginate all potentially large lists: customers, applications, documents, payments, staff, audit logs, reports.
- Enforce maximum page sizes and validated sort/filter fields.
- Review slow report queries and use aggregation/materialized views only if justified.
- Add caching only for safe, tenant-aware, non-sensitive data. Never cache private documents or authorization-sensitive responses without correct keys and invalidation.
- Review Redis usage, TTLs, memory policy, and failure behavior.
- Use background jobs for expensive report generation, exports, notifications, and document processing if current workload requires it.
- Add request timeouts, connection-pool limits, worker/concurrency limits, and graceful shutdown.
- Add upload size limits and streaming for large files.
- Run load tests against staging, not production initially.
- Record p50/p95/p99 latency, error rate, CPU, memory, DB connections, Redis memory, and storage growth.

### 3.3 Security audit

Perform a threat-model-led review. Do not claim “secure” from a checklist alone.

**Authentication and sessions**
- Verify Argon2id parameters and safe password verification.
- Enforce password policy and safe password-reset/change flows.
- Confirm access-token expiry, issuer, audience, algorithm allowlist, signing-key management, and clock-skew handling.
- Confirm refresh tokens are opaque or securely signed as designed, stored safely, rotated on use, revoked on logout, and protected against replay.
- Ensure refresh cookies use `HttpOnly`, `Secure`, appropriate `SameSite`, narrow `Path`/`Domain`, and CSRF protection where required.
- Ensure account lockout is resistant to brute force without enabling trivial denial of service.
- Add rate limits to login, refresh, password reset, invitation, and sensitive endpoints.
- Ensure inactive users/memberships and removed roles lose access promptly.
- Never log passwords, tokens, cookies, authorization headers, or password hashes.

**Authorization and multi-tenancy**
- Review every route for authentication and explicit permission checks.
- Review object-level authorization for every ID-based endpoint.
- Derive tenant context from verified identity/membership, not query/body/header values supplied by the browser.
- Test horizontal and vertical privilege escalation.
- Verify platform roles cannot accidentally inherit shop-level access without assignment/permission.
- Verify staff can access only permitted modules/actions.
- Verify customer portal identity cannot access staff/platform endpoints.
- Check exports, search, dashboards, reports, signed URLs, WebSockets, background jobs, and support tooling for tenant leakage.

**API and web security**
- Validate all request bodies, query parameters, headers, and uploaded files.
- Restrict CORS to exact trusted origins; do not use wildcard origins with credentials.
- Review CSRF protections for cookie-authenticated state-changing requests.
- Add security headers with one authoritative layer to avoid duplicates/conflicts.
- Use a deliberate Content-Security-Policy after testing Next.js requirements; do not blindly deploy a policy that breaks the app.
- Review clickjacking, MIME sniffing, referrer policy, permissions policy, HSTS, cache headers, and error disclosure.
- Disable or restrict production API docs/OpenAPI if not needed publicly.
- Ensure no debug mode, stack traces, SQL errors, internal hostnames, or secrets are exposed.
- Review HTTP method handling, request size limits, timeouts, and rate limiting.
- Review WebSocket origin/authentication/authorization if WebSockets are enabled.

**Database**
- Use a least-privilege application DB role; separate migration/admin credentials from runtime credentials if practical.
- Require TLS for remote DB connections where applicable.
- Confirm DB is not publicly exposed and is reachable only on private Docker/network interfaces.
- Review constraints, foreign keys, cascade behavior, uniqueness, soft-delete rules, and tenant-scoped uniqueness.
- Review transaction boundaries and race conditions for payments, ownership changes, staff membership, and application state transitions.
- Ensure financial amounts use exact decimal/numeric types, never floating-point.
- Ensure migration backups and rollback/forward-recovery plans exist.

**Files and object storage**
- Keep buckets private; disable anonymous/public access.
- Use short-lived signed URLs and verify object ownership before signing.
- Validate file size, extension, MIME type, actual file signature, and safe filename handling.
- Generate object keys server-side; do not trust user-supplied paths.
- Consider malware scanning/quarantine for customer uploads.
- Prevent path traversal, archive bombs, oversized files, and dangerous active content.
- Encrypt data in transit and at rest where supported.
- Define retention, archival, deletion, and backup policies.
- Ensure deleted/archived customer or shop data is treated consistently with legal and business retention requirements.

**Audit and privacy**
- Audit sensitive reads/downloads and all critical mutations where appropriate.
- Keep audit logs append-only and restrict access.
- Avoid putting passwords, tokens, full document contents, or unnecessary personal data in audit metadata.
- Define retention and access policy for audit logs.
- Document data export, correction, retention, and deletion procedures.
- Review privacy notices and consent requirements for customer communications.

**Dependencies and supply chain**
- Scan Python and npm dependencies for known vulnerabilities.
- Pin or constrain dependencies and review lockfiles.
- Use supported base images and rebuild regularly.
- Run image vulnerability scans.
- Avoid running containers as root where feasible.
- Use read-only filesystems/capabilities restrictions where compatible.
- Generate an SBOM for release if tooling is available.
- Review GitHub Actions/workflows for untrusted PR execution, token permissions, and secret exposure.

### 3.4 Documentation completion

Verify and update:
- README: overview, supported roles, features, requirements, local setup.
- Architecture: components, request flow, tenant resolution, auth/session flow.
- Database ERD/schema and migration workflow.
- API documentation and authentication examples.
- Role/permission matrix.
- Customer portal route and ownership model.
- File storage and document lifecycle.
- Billing/payment/receipt business rules.
- Environment variable reference with safe example placeholders only.
- Local development, test, build, and lint commands.
- Production deployment, update, rollback, backup, restore, and incident procedures.
- Troubleshooting guide.
- Known limitations and deferred features.

### 3.5 Deployment guides

Create a reproducible deployment guide for the actual stack:
- DNS and Cloudflare settings.
- AWS security group and UFW rules.
- SSH key-only access and administrative access policy.
- Docker/Compose installation and updates.
- Production `.env` creation with permissions and secret generation.
- MinIO license handling, if still required by the chosen image/product.
- TLS/Caddy configuration.
- Database initialization and migrations.
- Bootstrap Platform Owner command and safe one-time use.
- Health checks and smoke tests.
- Deployment from a tagged commit.
- Backup before migration/deployment.
- Rollback and forward-fix policy.
- Log inspection and service restart.
- Disaster recovery and restore drill.

### 3.6 Release notes

Prepare:
- Version number and release date.
- Features included.
- Security fixes.
- Database migration notes.
- Configuration changes.
- Known limitations.
- Upgrade steps.
- Rollback/forward-recovery notes.
- Breaking changes, if any.

---

## 4. P1 — Production infrastructure hardening

These tasks are especially important because the application is deployed on a public VPS.

### 4.1 Network and firewall
- Verify AWS Security Group inbound rules. Remove broad “all traffic”, broad TCP/UDP, and public database/storage rules.
- Keep only required public ports: SSH (22, ideally restricted to the owner's current trusted IP or VPN), HTTP (80), HTTPS (443).
- Confirm UFW and AWS Security Group rules agree.
- Confirm PostgreSQL, Redis, MinIO API/console, FastAPI, and Next.js are not directly published to the public host unless explicitly required.
- Confirm only Caddy is publicly exposed.
- Verify Docker networks and avoid accidental host port mappings.
- Document emergency access and recovery.

### 4.2 Secrets management and rotation
- Audit whether any production DB password, JWT secret, MinIO credentials, SMTP/API key, or other secret was pasted into chat, shell history, logs, screenshots, or Git.
- Rotate any secret that may have been exposed. Do this with a planned sequence that avoids locking out services.
- Generate independent high-entropy secrets for each service/environment.
- Set restrictive file permissions and ownership for `.env` and license files.
- Avoid secrets in command-line arguments where they may be visible in process listings/history.
- Use a secret manager when practical; otherwise document secure VPS file handling and rotation.
- Confirm no secrets are embedded in frontend `NEXT_PUBLIC_*` variables or built assets.

### 4.3 Backups and disaster recovery
- Automate encrypted PostgreSQL backups with retention and off-server storage.
- Back up MinIO/object data and required metadata consistently.
- Back up Caddy/Compose/deployment configuration and secret-recovery metadata securely.
- Define RPO/RTO targets with the owner.
- Test restore to a separate staging environment on a schedule.
- Verify backup integrity and alert on failed/missing backups.
- Never consider a backup valid until a restore test succeeds.
- Document recovery from total VPS loss.

### 4.4 Monitoring and incident response
- Add uptime checks for homepage, API health, and key dependencies.
- Monitor disk space, inode usage, memory, CPU, swap, Docker health, DB connections, Redis memory, object storage capacity, certificate expiry, and backup age.
- Configure alerting for repeated 5xx, health-check failure, disk threshold, failed backup, and service restart loops.
- Centralize structured logs with retention and restricted access.
- Add request IDs/correlation IDs and redact sensitive fields.
- Create an incident runbook: detect, contain, preserve evidence, recover, rotate credentials, notify affected parties if required, postmortem.

### 4.5 Container and host hardening
- Patch Ubuntu and Docker regularly with a maintenance window.
- Keep supported LTS/base images and rebuild dependencies.
- Run app containers as non-root where possible.
- Drop unnecessary Linux capabilities and avoid privileged mode.
- Use resource limits and health checks.
- Ensure Docker daemon/socket is not exposed remotely.
- Review SSH configuration, disable password login if key access is verified, and protect administrative accounts.
- Enable unattended security updates where appropriate, with controlled reboot policy.
- Check time synchronization and log rotation.

### 4.6 Reverse proxy and health routing
- Verify `/api/health` routes to the Next.js health proxy and `/api/v1/*` routes to FastAPI.
- Verify the homepage, Next.js health route, and FastAPI health route from both inside the Docker network and through Cloudflare.
- Ensure health responses reveal no credentials, internal addresses, stack traces, or unnecessary dependency detail to unauthenticated users.
- Remove duplicate security headers by choosing a single authoritative layer (Caddy or application middleware) after verifying behavior.
- Confirm `/docs`, `/redoc`, and `/openapi.json` are disabled or access-restricted in production according to policy.
- Verify Cloudflare SSL/TLS mode is Full (strict), origin certificate validity, DNS records, proxy behavior, and redirect behavior.
- Test origin directly as well as through Cloudflare.

---

## 5. P2 — Product readiness and business workflows

These are product decisions and enhancements. Do not invent business rules; confirm them with the owner and existing documentation.

### 5.1 Shop onboarding and lifecycle
- Complete owner invitation/activation and first-login flow.
- Shop profile, address, contact information, branding, logo, and custom domain.
- Plan assignment, 7-day trial, expiry, renewal, suspension, and reactivation.
- Coupon and plan offer rules (the known rule says coupon and plan offer are not stackable; verify current implementation).
- Shop service setup and staff onboarding wizard.
- Clear empty states and onboarding checklist.
- Shop suspension must block shop access without deleting data.
- Define shop deletion, export, retention, and recovery policy.

### 5.2 Staff and access administration
- Complete staff create/edit/view/invite flows.
- Role and permission matrix for Owner, Manager, Staff, Financial Staff.
- Ownership transfer and last-owner protection.
- Staff activation/deactivation and session revocation.
- Staff access history and audit view.
- Restrict financial actions according to role.
- Ensure staff offboarding does not delete historical actor/audit references.

### 5.3 Customer and application experience
- Customer search, duplicate detection within a shop, archive/restore, and safe merge policy if supported.
- Application status transitions and allowed transition matrix.
- Assignment, reassignment, due dates, notes, and activity timeline.
- Dynamic service-specific fields with validation and schema versioning.
- Customer notifications for status changes, missing documents, payment due, and completion.
- Bulk operations only with permission, confirmation, and audit.

### 5.4 Documents
- Upload progress, preview, replacement, download, archive/delete.
- Document categories and required-document templates per service.
- Missing/invalid/expired document tracking if required.
- Private storage, signed links, audit, retention, and deletion.
- Document access history and safe file previews.

### 5.5 Payments, receipts, and finance
- Verify partial-payment calculations, outstanding balance, discounts, extra charges, and overpayment protection.
- Confirm base service price snapshots remain immutable after application creation.
- Define refund, reversal, cancellation, void, and correction workflows before implementation.
- Ensure every adjustment has a reason and audit event.
- Verify receipt numbering uniqueness and concurrency safety.
- Verify receipt PDF correctness, currency formatting, tax fields only if legally/business required, and reprint behavior.
- Reconcile payment records and reports; exports must respect shop scope and role.
- Do not claim accounting/tax compliance without a qualified review.

### 5.6 Reports and exports
- Verify all reports against known test fixtures and independent calculations.
- Ensure CSV exports prevent spreadsheet formula injection.
- Apply tenant and role restrictions to every report/export.
- Use background jobs for large exports where appropriate.
- Add export audit records and expiry for generated files.

### 5.7 Communications
- Replace mock providers only after selecting and configuring real email/SMS/WhatsApp providers.
- Add provider timeout, retry, idempotency, failure tracking, delivery status, and dead-letter handling.
- Store provider credentials securely.
- Obtain required customer consent and provide opt-out where applicable.
- Never send sensitive documents or passwords through insecure channels.
- Keep communication templates tenant-aware and auditable.

### 5.8 Subscription and platform billing
- Finalize plan limits and entitlements with the owner.
- Implement subscription lifecycle and payment provider integration only after requirements are approved.
- Enforce limits on shops/users/storage/applications if these are part of the plans.
- Handle failed payments, grace periods, renewal, cancellation, and invoices.
- Keep platform billing separate from each shop's customer-payment ledger.
- Add reconciliation and audit coverage.

### 5.9 UX and accessibility
- Responsive layouts for desktop, tablet, and mobile.
- Keyboard navigation and visible focus states.
- Accessible labels, dialogs, tables, errors, and status indicators.
- Consistent loading, empty, success, and error states.
- Confirm destructive actions and prevent double submissions.
- Add unsaved-change warnings where appropriate.
- Ensure date/time and currency display use the intended locale/time zone.
- Review contrast and screen-reader behavior.

---

## 6. P2 — Quality engineering and CI/CD

- Establish CI for backend lint/type checks/tests and frontend lint/type checks/build.
- Add migration checks and a clean-database migration test.
- Add API contract tests to catch frontend/backend route drift.
- Add Playwright smoke tests for login, shop creation, staff, customer, application, payment, and portal.
- Add dependency and container vulnerability scanning.
- Add secret scanning and prevent secrets from entering Git.
- Use protected main branch, pull requests, required checks, and least-privilege CI tokens.
- Build immutable images tagged by commit SHA/release.
- Promote the same image from staging to production rather than rebuilding different artifacts.
- Add deployment approval, pre-deploy backup, health-check gate, and rollback/forward-fix instructions.
- Maintain a release checklist and known-issues register.
- Test against the supported Python, Node, PostgreSQL, Redis, and browser versions.

---

## 7. P3 — Future enhancements (not release blockers unless requirements say otherwise)

Treat these as a separate product backlog; do not start them during critical fixes or Phase 12 without approval.

- Custom shop domains and automated domain verification.
- Advanced service workflow builder.
- Configurable notification templates and language support.
- Multi-language interface.
- Advanced analytics and dashboards.
- Bulk customer/application import with validation and preview.
- Data export and migration tools for shops.
- Mobile/PWA improvements.
- Optional payment gateway integration.
- Advanced staff activity and productivity reports.
- Customer feedback/review collection.
- Appointment/queue management if demanded by target shops.
- Inventory/printing consumables module if demanded by target shops.
- Integrations with approved government/e-governance systems only where authorized and technically/legal requirements are confirmed.
- API/webhook integrations for third-party services.
- White-label branding and custom domain plans.
- Multi-region or high-availability architecture only when scale and budget justify it.

---

## 8. Recommended execution order

Claude should confirm dependencies and phase rules before adopting this sequence.

| Order | Work package | Priority | Exit gate |
|---|---|---|---|
| 0 | Repository/deployment audit and phase-rule reconciliation | P0 | Evidence-based backlog and safe plan approved |
| 1 | Customer Portal API route audit and missing endpoints | P0 | Every portal UI request has a tested backend route |
| 2 | Shop creation + owner onboarding transaction | P0 | Shop and owner created atomically; owner can sign in |
| 3 | Staff menu, role options, role changes, activation/deactivation | P0 | Regression tests prove no accidental mutation and correct RBAC |
| 4 | Production source reconciliation and migration verification | P0 | VPS and Git release source reconciled safely |
| 5 | End-to-end multi-role, multi-tenant testing | P1 | Critical journeys and isolation tests pass |
| 6 | Security audit and remediation | P1 | No unresolved critical/high findings without explicit acceptance |
| 7 | Backups, restore drill, monitoring, alerting | P1 | Verified recovery and operational visibility |
| 8 | Performance baseline and targeted optimization | P1 | Measured results and no regressions |
| 9 | Documentation and deployment guides | P1 | A new operator can deploy, update, restore, and troubleshoot |
| 10 | CI/CD, release notes, release candidate | P1 | Reproducible tagged build and release checklist pass |
| 11 | Product enhancements | P2/P3 | Individually approved scope and acceptance criteria |

---

## 9. Release acceptance checklist

A release candidate is not ready until all applicable checks are verified:

### Functionality
- [ ] Platform Owner authentication and platform management work.
- [ ] Shop creation creates/assigns the required owner correctly.
- [ ] Shop owner can log in and complete onboarding.
- [ ] Staff create/edit/role/activate/deactivate flows work.
- [ ] Three-dot menu has no mutation side effect.
- [ ] Customer, service, application, document, payment, receipt, and reports flows work.
- [ ] Customer portal backend endpoints exist and match frontend calls.
- [ ] Communication provider behavior is accurately represented (mock vs real).

### Security
- [ ] Tenant isolation tested across two or more shops.
- [ ] Object-level authorization tested for every sensitive resource.
- [ ] Inactive users/memberships lose access and sessions as designed.
- [ ] CSRF, CORS, rate limits, cookie flags, and token rotation reviewed.
- [ ] Private object storage and signed URL authorization verified.
- [ ] No secrets in Git, frontend bundles, logs, or public error responses.
- [ ] Production docs/debug endpoints restricted.
- [ ] Critical/high security findings fixed or explicitly accepted.

### Data and operations
- [ ] Production migrations verified against current DB head.
- [ ] Backups automated and restore drill completed.
- [ ] Database/Redis/MinIO are not publicly exposed.
- [ ] AWS Security Group and UFW rules reviewed.
- [ ] Monitoring and alerts configured.
- [ ] Logs are redacted and retained safely.
- [ ] Rollback/forward-recovery plan documented.

### Quality and release
- [ ] Full backend suite passes.
- [ ] Frontend lint/type checks/build pass.
- [ ] API contract and Playwright smoke tests pass.
- [ ] Clean production image build succeeds from a tagged commit.
- [ ] Documentation, environment examples, and release notes updated.
- [ ] Owner approves the release candidate.

---

## 10. Required final report from Claude

After the audit and each approved work package, report:

1. **Status:** DONE / PARTIAL / MISSING / BLOCKED / NOT APPLICABLE.
2. **Evidence:** exact source files, route registrations, tests, migration IDs, and deployment observations.
3. **Risk:** severity and realistic impact.
4. **Changes:** exact files and behavior changed.
5. **Database:** migrations, constraints, indexes, data impact, and rollback/forward-recovery strategy.
6. **Security:** authorization and tenant-isolation implications.
7. **Tests:** exact commands and pass/fail counts; do not fabricate results.
8. **Build/deployment:** exact build and smoke-test results.
9. **Remaining issues:** known gaps and accepted risks.
10. **Next step:** one dependency-ordered recommendation.

**Do not claim the portal, security audit, production deployment, or release is complete until the corresponding evidence and acceptance criteria above are satisfied.**
