# GymFlow AI — Database Documentation

- **Local Development Engine:** SQLite (`backend/gymflow.db`, foreign keys enforced via `PRAGMA foreign_keys=ON`).
- **Production Target:** Supabase PostgreSQL 15/17 (`supabase/migrations/0001_initial_schema.sql`).
- **ORM:** SQLAlchemy 2.0 (`backend/app/models.py`).

## Tables (13 Multi-Tenant Entities)

| Table | Tenant Key | Key Constraints / Uniques | Purpose |
| --- | --- | --- | --- |
| `gyms` | `id` (PK) | `slug UNIQUE`, currency `CHECK` | Tenant root workspace |
| `users` | `gym_id` FK | `email UNIQUE`, role `CHECK (owner/admin/trainer/staff)` | Staff/owner auth accounts (`scrypt` hash) |
| `membership_plans` | `gym_id` FK | `price >= 0`, `duration_days > 0` | Pricing tiers per gym |
| `members` | `gym_id` FK | `UNIQUE (gym_id, email)`, status/goal `CHECK` | Roster, visit count, expiry, ML churn score |
| `attendance_logs` | `gym_id` FK | `source CHECK (front_desk/qr_mobile/kiosk)` | Member check-in events |
| `class_sessions` | `gym_id` FK | `capacity BETWEEN 1 AND 200` | Group fitness schedule |
| `class_bookings` | `gym_id` FK | `UNIQUE (class_id, member_id)` | Confirmed/waitlisted/cancelled bookings |
| `payments` | `gym_id` FK | `UNIQUE (gym_id, idempotency_key)`, `provider_payment_id UNIQUE` | Orders, receipts, HMAC verification flag |
| `notifications` | `gym_id` FK | `UNIQUE (gym_id, dedupe_key)` | Deduplicated alert center |
| `automation_job_runs` | `gym_id` FK | `status CHECK (running/completed/failed)` | Execution telemetry & duplicate counts |
| `workout_plans` | `gym_id` FK | `generator_source CHECK` | Saved AI/deterministic training plans |
| `form_analysis_logs` | `gym_id` FK | `form_score BETWEEN 0 AND 100` | CV joint-angle & frame telemetry logs |
| `audit_logs` | `gym_id` FK | indexed `(gym_id, created_at DESC)` | Security & mutation audit trail |

## Row Level Security (RLS)
Every table in `supabase/migrations/0001_initial_schema.sql` enables `ROW LEVEL SECURITY` and enforces a strict `FOR ALL` tenant policy using:
```sql
public.current_gym_id() -- resolves request.jwt.claims -> app_metadata -> gym_id (or app.current_gym_id)
```
- `gyms`: `USING (id = public.current_gym_id()) WITH CHECK (id = public.current_gym_id())`
- All 12 child tables: `USING (gym_id = public.current_gym_id()) WITH CHECK (gym_id = public.current_gym_id())`

> **Verification status:** Application-layer tenant isolation is verified by automated tests (`test_strict_cross_tenant_isolation`). Live PostgreSQL RLS execution is **unverified** until a Supabase project is provisioned and the migration is applied.