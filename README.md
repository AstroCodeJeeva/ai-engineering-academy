# AI Engineering Academy

Personal learning platform for an MCA student preparing for AI software engineering. React + TypeScript, FastAPI and PostgreSQL. Local-first development edition (not a hosted SaaS or a security-certified production system).

## What you can use

- Register and sign in using a local account (Argon2 password hashing, signed JWT sessions).
- Dashboard with lesson completion, quiz averages, study time and project count.
- 12-month roadmap and 30 detailed introductory Python lessons, with examples, independent exercises, hints and notes.
- 18-question diagnostic, 30 server-graded lesson quizzes including weekly/monthly reviews, answer feedback and saved best scores.
- Python coding lab: actual client-side Python through Pyodide in a Web Worker; standard input, output, stop and .py download. Internet needed to download the runtime. Never runs submitted code on FastAPI.
- Mentor: curated hints by default; optional OpenAI-compatible API integration for personalized model responses.
- Five portfolio project outlines and editable progress trackers, certification budget/plan tracker, freelance project/revenue tracker, MCA and career task lists.
- Weekly study history, seven-day bar chart and JSON progress export.
- Responsive dark/light interface, SQLAlchemy models, API docs, Docker Compose and CI workflow.

**Scope:** Months 2–12 are roadmap milestones, not 335 additional authored lessons. Portfolio, career, academics, certification and freelance areas are planning trackers, not complete courses, job boards, exam registration services or client marketplaces. Diagnostic recommendations are basic score bands, not automatic personalized syllabus generation. Quiz completion and practical notes do not prove independent code mastery. The AI provider is optional and not configured; no ChatGPT subscription or API key is bundled. OAuth, production hosting and secure multi-tenant public deployment are not implemented.

## 1. Setup in VS Code (Windows)

See [SETUP-WINDOWS.md](SETUP-WINDOWS.md) for beginner-friendly step-by-step commands, including a no-Docker SQLite development option. PostgreSQL is the default and recommended database. Python 3.12 or 3.13 and Node.js 22 LTS are suitable for this project's chosen dependencies. Install Docker Desktop or an existing PostgreSQL server for the PostgreSQL path.

## 2. Architecture

```mermaid
flowchart LR
    U[Browser / React and TypeScript] -->|JSON REST + Bearer JWT| API[FastAPI]
    API --> ORM[SQLAlchemy]
    ORM --> DB[(PostgreSQL)]
    U --> W[Browser Web Worker / Pyodide]
    API -. optional .-> M[Compatible LLM API]
```

Database schema:
- `users`: id, unique email, name, password_hash.
- `progress`: user_id (primary key and foreign key to users), data (validated JSON document), revision (optimistic concurrency version).

The database is initialized at application startup. The JSON progress aggregate is intentional for the personal learning edition; normalized task/log/quiz tables and Alembic migrations would be appropriate for a larger multi-user product. The PostgreSQL dialect is configured by default; SQLite is supplied only for lightweight development and automated tests.

## 3. Repository layout

```
ai-engineering-academy/
  backend/
    app/main.py            FastAPI, authentication, persistence, tutor
    app/curriculum.json    lessons, quizzes, roadmap, starter entries
    tests/test_api.py      API regression tests
    requirements.txt
    .env.example
    Dockerfile
  frontend/
    src/main.tsx           React pages and components
    src/style.css          responsive visual design
    public/python-worker.js  browser Python runtime
    package.json
    vite.config.ts
    Dockerfile
    nginx.conf
  .github/workflows/ci.yml
  .vscode/extensions.json
  compose.yaml
  SETUP-WINDOWS.md
  README.md
```

## 4. API reference

Interactive Swagger: `http://127.0.0.1:8000/docs` while the API is running.

| Method | Route | Purpose |
|---|---|---|
| GET | /api/health | Liveness check |
| POST | /api/auth/register | Create account |
| POST | /api/auth/login | Obtain JWT |
| GET | /api/me | Current identity |
| GET | /api/curriculum | Public lesson content (authenticated; no answer key) |
| GET | /api/state | Get own progress and revision |
| PUT | /api/state | Update own progress (server protects quiz scores) |
| POST | /api/quiz/{quiz_id} | Grade a lesson or diagnostic |
| POST | /api/tutor | Lesson hint or optional model response |

The frontend uses the Vite development proxy, so no frontend API configuration is needed for local use. `VITE_API_URL` may be set to an API origin without the `/api` suffix for a separate deployment. Browser authentication is stored in sessionStorage for this development edition; closing a tab ends that tab's session. Tokens expire after eight hours. Sign out clears the browser session but does not revoke previously issued tokens.

## 5. Testing and verification

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
cd ..\frontend
npm run build
```

During creation: **7 backend regression tests passed**, using the installed FastAPI/SQLAlchemy libraries and temporary SQLite database. Tests cover health, auth, invalid login, duplicate email, curriculum example syntax, quiz grading, progress concurrency, server-controlled quiz scores, isolation, study/tracker data and tutor fallback. TS/TSX syntax transpilation and worker JavaScript syntax checks passed. Full npm installation was blocked by DNS/network access, so the full TypeScript build and browser UI/Pyodide runtime were not verified here. PostgreSQL, Docker images and the optional live model integration were not exercised in this environment. The pinned dependency set also needs installation and testing on your machine. CI is included but has not run here. No production-readiness claim is made.

## 6. Optional model provider

Edit `backend/.env` and restart the backend. Set `AI_API_KEY`, `AI_MODEL` and optionally `AI_BASE_URL` (an OpenAI-compatible API base URL, e.g. `https://api.openai.com/v1`). Use a model available in your own API account. This may cost money; set usage limits at the provider. The tutor transmits the submitted question and current lesson title to the configured provider. Do not submit passwords, personal information, proprietary code or confidential client data. With no key/model, the tutor returns the relevant curated hint rather than pretending to be a live model. Model output is unverified and may be wrong.

## 7. Security, deployment and limits

Run locally. The included Compose credentials are development-only, not public deployment credentials. Before hosting publicly, add HTTPS, secure HttpOnly authentication with CSRF defenses where applicable, token revocation, email verification, password recovery, rate limiting/quotas, request size controls, audit logs, dependency scans and migrations, backup/restore procedures, monitoring, stronger isolation for any code runner, explicit privacy policy and complete integration/end-to-end testing. The Python worker is not a hardened arbitrary-code sandbox: only run your own code; Python can access browser-worker APIs/network via JS interoperability. The worker timeout is a convenience, not a robust resource quota. The app uses an external CDN for Pyodide and optionally Google Fonts. Keep local secrets out of Git. Do not enable a publicly exposed paid AI endpoint without quotas and abuse controls.

Certificate prices and availability can change; use the official URLs in the tracker and check current eligibility before payment. Freelance quote ranges are planning estimates, not market-verified guaranteed earnings.
