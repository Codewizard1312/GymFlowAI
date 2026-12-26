# GymFlow AI — Security Audit

**Date:** 2026-12-26

## Controls Implemented & Verified
1. **Password Hashing:** Stdlib `hashlib.scrypt` (`N=16384, r=8, p=1`, random 16-byte salt per user, constant-time `hmac.compare_digest` verification). Replaced broken local `bcrypt._bcrypt` dependency.
2. **Authentication & RBAC:** HS256 JWT tokens carrying `sub`, `gym_id`, `role`, `iat`, `exp`. Every protected route validates active user status AND checks `user.gym_id == token_gym_id`. Role guards (`owner`, `admin`, `trainer`, `staff`) protect destructive/admin routes.
3. **Tenant Isolation (IDOR Prevention):** Every ORM query filters strictly by `gym_id == user.gym_id`. Cross-tenant read/update/delete/check-in/plan/payment attempts verified to return `404` in `test_strict_cross_tenant_isolation`.
4. **Database RLS:** All 13 tables in `supabase/migrations/0001_initial_schema.sql` enforce `ENABLE ROW LEVEL SECURITY` scoped by `current_gym_id()`. *(Unverified on live Postgres until provisioned.)*
5. **Payment Security:** Idempotency enforced per `(gym_id, idempotency_key)` and unique `provider_payment_id`. Razorpay checkout and webhook endpoints enforce constant-time HMAC-SHA256 verification and return `503` if gateway secrets are unset (never silently accept forged payments).
6. **Notification Deduplication:** Unique `(gym_id, dedupe_key)` prevents spam / duplicate alerts on repeated automation runs.
7. **HTTP Security Headers & CORS:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`. Production startup rejects wildcard CORS, SQLite, and weak/default JWT secrets.
8. **Secrets Hygiene:** `.gitignore` excludes `.env`, `.env.local`, keys, DB files, and caches. `.env.example` contains placeholders only; zero live secrets exist in source files.

## Open Security Items Before Production
- Add server-side **rate limiting** (e.g., Redis/Upstash or reverse-proxy WAF) on `/api/v1/auth/login` and `/api/v1/auth/register`.
- Migrate browser JWT storage from `localStorage` to `HttpOnly; Secure; SameSite=Lax` cookies to reduce XSS token exposure.
- Add token revocation / short-lived access + refresh token rotation for production sessions.
- Run live Supabase RLS negative test using two distinct JWT claims against PostgreSQL 17.
- Configure automated dependency scanning (`pip-audit`, `npm audit`, GitHub Dependabot) once pushed to GitHub.