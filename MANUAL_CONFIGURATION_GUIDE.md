# GymFlow AI — Manual Configuration Guide

Follow these exact steps to move from local development to a fully configured cloud deployment.

## 1. Create GitHub Repository & Push
```bash
gh auth login
cd GymFlowAI
git init -b main
git add .
git commit -m "Initial GymFlow AI full-stack platform"
gh repo create gymflow-ai --public --source=. --remote=origin --push
```

## 2. Provision Supabase PostgreSQL Database
1. Create a new project in Supabase (e.g., `gymflow-ai`, region `ap-south-1`).
2. Open **SQL Editor** and run `supabase/migrations/0001_initial_schema.sql`.
3. Copy the **Transaction Pooler** or **Direct** connection string (`postgresql+psycopg2://...` with `sslmode=require`).
4. Set `DATABASE_URL` in your backend host environment variables.

## 3. Configure Backend Environment Variables (Render / Docker)
| Variable | Required | Value / Notes |
| --- | --- | --- |
| `ENVIRONMENT` | Yes | `production` |
| `AUTO_SEED_DEMO` | Yes | `false` |
| `JWT_SECRET_KEY` | Yes | Generate with `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `DATABASE_URL` | Yes | Supabase PostgreSQL connection string |
| `CORS_ORIGINS` | Yes | Comma-separated exact frontend HTTPS origins (no `*`) |
| `OPENAI_API_KEY` | Optional | Enables live LLM workout plan generation |
| `RAZORPAY_KEY_ID` | Optional | Razorpay API key ID |
| `RAZORPAY_KEY_SECRET` | Optional | Used for checkout HMAC-SHA256 verification |
| `RAZORPAY_WEBHOOK_SECRET` | Optional | Used for `/api/v1/payments/webhook/razorpay` |
| `RESEND_API_KEY` | Optional | Transactional email dispatch |
| `TWILIO_ACCOUNT_SID` / `TWILIO_AUTH_TOKEN` / `TWILIO_FROM_NUMBER` | Optional | WhatsApp dispatch |

## 4. Configure Frontend Environment Variables (Vercel)
| Variable | Required | Value |
| --- | --- | --- |
| `NEXT_PUBLIC_API_URL` | Yes | HTTPS URL of deployed FastAPI backend (e.g., `https://gymflow-ai-api.onrender.com`) |
| `NEXT_PUBLIC_DEMO_MODE` | Optional | `false` in production |

## 5. Build Mobile Companion App (Optional — Android APK)
```bash
cd mobile
npm install
npx eas-cli login
npx eas-cli build --platform android --profile preview
```
Set `EXPO_PUBLIC_API_URL` to your deployed backend URL before building.