# GymFlow AI

- **Live Web App:** https://gymflowai-web.vercel.app
- **Live API (Demo/Ephemeral SQLite):** https://gymflowai-api.vercel.app
- **Swagger Docs:** https://gymflowai-api.vercel.app/docs
- **GitHub:** https://github.com/Codewizard1312/GymFlowAI

Multi-tenant AI Gym Management SaaS platform built with **FastAPI**, **Next.js App Router (TypeScript + Tailwind CSS)**, **scikit-learn**, **Pillow/NumPy**, and **Supabase PostgreSQL RLS**.

## Quick Start (Local)

### 1. Backend API
```bash
cd backend
python ml/train_churn_model.py
uvicorn app.main:app --reload --port 8000
```
- Swagger Docs: http://localhost:8000/docs
- Local/Vercel Demo Accounts (`AUTO_SEED_DEMO=true`, non-production): Owner `owner@gymflow.demo` / `DemoPass123!` | Member/Attendee `riya@example.com` / `MemberPass123!` (gym slug: `apex-strength-club`)

### 2. Frontend Web
```bash
cd frontend
npm install
npm run dev
```
- Web UI: http://localhost:3000

### 3. Tests
```bash
cd backend
python tests/run_tests.py   # zero-dependency stdlib runner
pytest -v                   # full pytest runner (when pytest is installed)
```

## Documentation Index
- [FINAL_VALIDATION_REPORT.md](./FINAL_VALIDATION_REPORT.md)
- [PRODUCTION_READINESS_REPORT.md](./PRODUCTION_READINESS_REPORT.md)
- [MANUAL_CONFIGURATION_GUIDE.md](./MANUAL_CONFIGURATION_GUIDE.md)
- [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md)
- [API_DOCUMENTATION.md](./API_DOCUMENTATION.md)
- [DATABASE_DOCUMENTATION.md](./DATABASE_DOCUMENTATION.md)
- [ML_MODEL_REPORT.md](./ML_MODEL_REPORT.md)
- [SECURITY_AUDIT.md](./SECURITY_AUDIT.md)
- [PORTFOLIO_DESCRIPTION.md](./PORTFOLIO_DESCRIPTION.md)