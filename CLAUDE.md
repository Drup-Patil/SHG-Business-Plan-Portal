# CLAUDE.md — SHG Business Plan Portal (Lot L-01(b))

## What this project is
A web portal that helps Self-Help Groups (SHGs) of rural women in 10 Gram Panchayats of
Baramati taluka, Pune, prepare bank-ready business plans. It is a demo for the
Sant Gadge Baba Unnat Gram Yojana – Smart & Intelligent Village Project
(EOI/SGBUGY/PUNE/01/2026, Lot L-01(b)), to be shown at a taluka-level exhibition.

The full requirements are in `docs/BRD.md` (also `docs/BRD.pdf`). Always follow it.
When the BRD and this file disagree, ask me before choosing.

## Users
SHG member, SHG leader, CRP (Community Resource Person), bank officer, GP officer,
block/ZP officer, admin. Most end users have limited digital literacy and use cheap
Android phones. Marathi is their language.

## Tech stack (do not change without asking)
- Backend: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic
- Database: PostgreSQL 16
- PDF: Jinja2 HTML templates + WeasyPrint, font Noto Sans Devanagari
- Auth: mobile OTP (mock in demo mode, fixed OTP 123456) + JWT access/refresh tokens
- Frontend: React 18 + Vite + TypeScript, Tailwind CSS + shadcn/ui,
  React Router, TanStack Query, React Hook Form + Zod, react-i18next, Recharts
- Run everything with Docker Compose (db, backend, frontend)

## Repository layout
```
docs/          BRD and other documents
backend/
  app/api/       routers, one file per module
  app/core/      config, security, i18n, settings
  app/models/    SQLAlchemy models
  app/schemas/   Pydantic schemas
  app/services/  calculations, viability, scheme matching, pdf
  app/templates/ Jinja2 PDF templates (mr, en)
  alembic/       migrations
  seed/          seed data (GPs, users, templates, schemes, demo SHGs and plans)
  tests/
frontend/
  src/pages/ src/components/ src/features/ src/api/ src/i18n/mr.json src/i18n/en.json
docker-compose.yml
.env.example
```

## Rules to follow
1. **Marathi first.** Every user-facing text goes through i18n (frontend `mr.json` /
   `en.json`; backend error messages carry `message_mr` and `message_en`).
   Default language is Marathi. Never hard-code UI text.
2. **Money is stored as integer paise** (BIGINT). Never use float for money.
   Convert to rupees only for display. Format numbers Indian style (₹1,25,000).
3. **All calculations live in `backend/app/services/calculations.py`** as pure functions
   (no database access) with unit tests. Formulas and viability thresholds are in the
   BRD section "Business rules and calculations". Thresholds and defaults are read from
   the settings table, not hard-coded.
4. **Security:** role-based access and area scoping on every endpoint; encrypt mobile
   numbers and bank account numbers; no third-party analytics or external calls;
   write an audit_log entry for data changes and exports.
5. **API:** all routes under `/api/v1`; paginated lists return `items`, `total`, `page`;
   keep OpenAPI docs at `/docs` accurate; every list has a CSV export and JSON export.
6. **Plans are versioned.** Edits after submission create a new `plan_version`.
   Follow the status workflow in the BRD exactly.
7. **UI for low digital literacy:** big touch targets (min 44 px), icons with labels,
   one question per row, number keypad for numbers, works at 360 px width.
   Never show green/yellow/red without an icon and a word.
8. **Seed data is fake.** No real names, phone numbers or Aadhaar numbers.
9. **Never commit secrets.** Use `.env` (git-ignored) and keep `.env.example` updated.

## How to work
- Do one task at a time. Before writing code for a big task, show me a short plan.
- After each task: run the tests and linters, make sure `docker compose up` still works,
  then tell me what changed and how to check it.
- Write tests for every backend service and endpoint (pytest). Calculation tests must
  include a worked example checked by hand.
- Keep commits small, with clear messages. Do not push unless I ask.
- If something in the BRD is unclear or missing, ask me instead of guessing.

## Commands (fill in as the project grows)
- Start everything: `docker compose up --build`
- Backend tests: `docker compose exec backend pytest`
- New migration: `docker compose exec backend alembic revision --autogenerate -m "msg"`
- Apply migrations: `docker compose exec backend alembic upgrade head`
- Seed data: `docker compose exec backend python -m seed.run`
- Frontend dev: `cd frontend && npm run dev`
