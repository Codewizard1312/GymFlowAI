# GymFlow AI — Portfolio Description

**GymFlow AI** is a full-stack, multi-tenant AI Gym Management SaaS platform designed to help fitness studios manage memberships, group classes, payments, attendance analytics, member retention, and coaching workflows in one responsive workspace.

## Key Engineering Highlights
- **Multi-Tenant Backend (`FastAPI`, `SQLAlchemy 2.0`, `PostgreSQL RLS`)**: Isolated `gym_id` tenant scoping on every API endpoint, 13-table normalized schema with Row Level Security policies, `scrypt` password hashing, JWT authentication, RBAC, and audit logging.
- **Machine Learning Churn Prediction (`scikit-learn`)**: Compared Logistic Regression, Random Forest, and Gradient Boosting using 5-fold stratified cross-validation; selected balanced Logistic Regression (`CV ROC-AUC 0.7827`, `recall 0.6768`) with risk tiering and transparent feature-driver explanations. *(Trained on a documented 2,500-row synthetic behavioral dataset.)*
- **AI Coaching & Biomechanical CV Module**: Evidence-based workout split generator (OpenAI API with transparent deterministic fallback), Mifflin-St Jeor macro calculator, vector-geometry joint-angle rep analyzer, and Pillow/NumPy frame quality telemetry.
- **Verified Payments & Idempotent Automations**: Duplicate-proof order creation, HMAC-SHA256 Razorpay payment/webhook verification, automatic class waitlist promotion, and deduplicated renewal/churn alert jobs.
- **Responsive Web & Mobile Architecture**: Next.js 15 App Router (TypeScript + Tailwind CSS) with 10 pages, desktop sidebar + scrollable mobile bottom navigation, plus an Expo React Native mobile companion scaffold.
- **Quality & CI**: Automated test suite covering auth, cross-tenant isolation, payments HMAC, idempotency, ML/AI/CV, and analytics (`8/8` passing), Ruff lint (`0` errors), Docker Compose, Render blueprint, Vercel config, and GitHub Actions CI.