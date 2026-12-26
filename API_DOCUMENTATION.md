# GymFlow AI — API Documentation

Interactive OpenAPI / Swagger UI is served automatically at `/docs` (ReDoc at `/redoc`) when the backend is running.

All `/api/v1/*` endpoints except `/api/v1/auth/register`, `/api/v1/auth/login`, and `/api/v1/payments/webhook/razorpay` require:
```http
Authorization: Bearer <jwt_access_token>
```

## Health
- `GET /health` — Service liveness probe.
- `GET /ready` — Checks DB connectivity (`SELECT 1`), ML artifact availability, and integration configuration flags (returns `503` if degraded).

## Auth & Tenant (`/api/v1/auth`)
- `POST /api/v1/auth/register` — Creates isolated `Gym`, owner `User`, starter `MembershipPlan`, returns JWT.
- `POST /api/v1/auth/login` — Authenticates via `scrypt`, returns JWT.
- `GET /api/v1/auth/me` — Returns current user, gym profile, and integration flags.
- `PATCH /api/v1/auth/gym` — Updates gym name/city/currency (`owner`/`admin`).

## Membership Plans (`/api/v1/plans`)
- `GET /api/v1/plans` — List tenant plans.
- `POST /api/v1/plans` — Create plan (`owner`/`admin`).
- `PATCH /api/v1/plans/{plan_id}` — Update plan (`owner`/`admin`).
- `DELETE /api/v1/plans/{plan_id}` — Delete plan (`owner`/`admin`).

## Members (`/api/v1/members`)
- `GET /api/v1/members?search=&status=&risk_tier=` — Filtered tenant roster.
- `GET /api/v1/members/{member_id}` — Single member (404 if cross-tenant).
- `POST /api/v1/members` — Create member + initial ML churn baseline.
- `PATCH /api/v1/members/{member_id}` — Update member details/status/complaints.
- `DELETE /api/v1/members/{member_id}` — Delete member (`owner`/`admin`).
- `POST /api/v1/members/{member_id}/check-in` — Logs attendance & increments `total_visits`.

## Classes & Waitlists (`/api/v1/classes`)
- `GET /api/v1/classes` — Lists classes with confirmed/waitlisted counts and active bookings.
- `POST /api/v1/classes` — Create class (`owner`/`admin`/`trainer`).
- `POST /api/v1/classes/{class_id}/book` — Books seat (`confirmed` if under capacity, else `waitlisted`).
- `DELETE /api/v1/classes/{class_id}/bookings/{booking_id}` — Cancels booking; auto-promotes oldest waitlisted member & creates notification.

## Payments (`/api/v1/payments`)
- `GET /api/v1/payments/gateway-status` — Reports whether Razorpay live keys & webhook secret are set.
- `GET /api/v1/payments` — Lists tenant payment records.
- `POST /api/v1/payments/orders` — Idempotent order creation (`(gym_id, idempotency_key)`).
- `POST /api/v1/payments/verify` — Verifies manual receipt (`signature_verified=false`) or Razorpay HMAC-SHA256 signature (`signature_verified=true`), extends membership expiry, creates receipt notification.
- `POST /api/v1/payments/webhook/razorpay` — Verifies `X-Razorpay-Signature` HMAC-SHA256 on raw body (503 if secret unset, 400 if invalid).

## Analytics (`/api/v1/analytics`)
- `GET /api/v1/analytics/dashboard` — Live KPIs, 7d attendance trend, 6m revenue trend, revenue by plan, high-risk preview.
- `GET /api/v1/analytics/audit-logs` — Latest 50 tenant audit entries.

## AI & ML (`/api/v1/ai`)
- `POST /api/v1/ai/workout-plan` — Generates & persists workout split (`openai_live` or `deterministic_engine`).
- `GET /api/v1/ai/workout-plans` — Recent generated plans.
- `POST /api/v1/ai/nutrition-plan` — Mifflin-St Jeor BMR/TDEE/macros + hydration.
- `POST /api/v1/ai/retention-message` — Risk-tier outreach message draft.
- `POST /api/v1/ai/churn-predict` — Runs scikit-learn churn model and optionally updates member row.
- `GET /api/v1/ai/model-metrics` — Returns exact `model_metrics.json` evaluation report.

## Computer Vision (`/api/v1/cv`)
- `POST /api/v1/cv/analyze-angles` — Exact vector dot-product joint angle, stage detection, rep completion, cues.
- `POST /api/v1/cv/analyze-image` — Multipart image telemetry (Pillow/NumPy brightness, contrast, sharpness, resolution; max 6 MB).
- `GET /api/v1/cv/history` — Latest 25 form analysis logs.

## Automations & Notifications (`/api/v1/automations`)
- `POST /api/v1/automations/jobs/renewal-reminders?days_ahead=7` — Idempotent expiring-membership scan.
- `POST /api/v1/automations/jobs/churn-risk-scan` — Scores active members & alerts high-risk ones (idempotent).
- `GET /api/v1/automations/runs` — Job run history (`items_scanned`, `notifications_created`, `duplicates_skipped`).
- `GET /api/v1/automations/notifications` — Tenant notification feed.
- `PATCH /api/v1/automations/notifications/{id}/read` — Mark single read.
- `POST /api/v1/automations/notifications/read-all` — Mark all read.