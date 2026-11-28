# Setup AI Engineering Academy in VS Code (Windows)

## Prerequisites

You already have Python and VS Code. Install Node.js LTS from https://nodejs.org/ (choose Node 22 if available). For PostgreSQL, install Docker Desktop from https://www.docker.com/products/docker-desktop/ and start it, or use an existing PostgreSQL installation. Docker Desktop may require WSL 2 and a restart. Internet access is required to install packages and use the coding lab runtime. Use a personal development machine; check any Docker licensing requirements that apply to you.

Extract the ZIP, open VS Code, select **File > Open Folder** and select the extracted `ai-engineering-academy` folder. Open **Terminal > New Terminal** and select PowerShell.

Check your tools:

```powershell
python --version
node --version
npm.cmd --version
docker --version
```

If `python` does not work, try `py -3 --version`. If `docker` does not work and you want to try the app immediately, follow Option B below.

## Step 1 — Create your backend configuration

In the terminal, from the project root:

```powershell
Copy-Item backend\.env.example backend\.env
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Open `backend/.env` in VS Code. Replace `replace-with-random-secret-at-least-32-characters` with the generated random string. Save the file. Do not share or commit it. Keep the AI configuration commented out initially. If the file already exists, do not overwrite it unless you intend to reset its configuration.

## Step 2 — Choose database

### Option A (recommended): PostgreSQL via Docker

Start Docker Desktop. In the project root terminal:

```powershell
docker compose up -d db
docker compose ps
```

Wait until `db` shows healthy. The default `DATABASE_URL` in `backend/.env` is already correct:

```text
DATABASE_URL=postgresql+psycopg://academy:academy@localhost:5432/academy
```

The database persists in a Docker volume. Never run `docker compose down -v` unless you want to delete all learning progress.

If you use installed PostgreSQL instead of Docker, create a database and a login role using pgAdmin (or psql) and replace `DATABASE_URL` with the correct role, password, host, port and database. URL-encode special password characters. No need to run the Docker database.

### Option B (quick trial without Docker/PostgreSQL)

Change the DATABASE_URL line in `backend/.env` to:

```text
DATABASE_URL=sqlite:///./academy.db
```

The same app runs using a local SQLite file. This is for development only; PostgreSQL is the requested main stack. Switching the connection later does not migrate your old data automatically. Export your progress first if needed.

## Step 3 — Start FastAPI

Open terminal 1 from the project root:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

If you use the Python launcher, replace `python -m venv .venv` with `py -3 -m venv .venv`. The commands call the virtual environment directly, so PowerShell script activation is not required.

Leave the terminal running. Open http://127.0.0.1:8000/docs in your browser. You should see Swagger API documentation. You can also check http://127.0.0.1:8000/api/health.

## Step 4 — Start React

In VS Code, open **a second terminal** (the plus icon). From the project root:

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Leave this terminal running too. Open http://localhost:5173 (or http://127.0.0.1:5173) in your browser. You do not need Live Server. Vite proxies requests to the FastAPI backend.

## Step 5 — Start learning

1. Click **New learner? Create an account**. Enter your name, a valid email format, and a unique password of at least eight characters. Local registration does not send email; you need not use your real email.
2. Open **Assessments** and finish the 18-question foundation diagnostic.
3. Return to **Overview**, click **Continue Day 1**, and read the lesson.
4. Open **Coding lab**. Enter a simple program such as `print("Hello World")`, then click **Run code**. The first run downloads Pyodide; it may be slower. For input() exercises, enter one input value per line in the standard input box.
5. Complete the lesson quiz and write your practical attempt in the lesson notes. Mark the lesson complete.
6. Open **Weekly progress** and save your study session. Use the JSON export to keep a portable record. An exported file is a reference/backup of progress data, not an automatic import feature.
7. Open **Portfolio projects**, **Certifications** and **Freelancing**, then click **Add suggested items** to initialize their trackers.

## Alternative — Start the full stack using Docker

From the root, after creating `backend/.env` and setting a random JWT secret:

```powershell
docker compose --profile full up --build
```

Open http://localhost:8080 for the app, http://127.0.0.1:8000/docs for the API. This runs the database, API and web frontend together. Do not run the manual API on port 8000 simultaneously. Use Ctrl+C to stop the foreground process, then `docker compose --profile full down` to remove containers while retaining the database volume. The full profile overrides the connection URL to its PostgreSQL container.

## Troubleshooting

| Issue | What to do |
|---|---|
| npm not recognized | Reopen VS Code after installing Node.js, then try `npm.cmd --version`. |
| PowerShell script execution disabled | Use `npm.cmd` and the direct `.venv\Scripts\python.exe` commands above. |
| npm/pip download fails | Check internet, DNS, proxy and college network policies. Do not disable TLS verification. |
| Backend cannot connect to PostgreSQL | Check `docker compose ps`, database credentials, port 5432 and `DATABASE_URL`. |
| Port 5432 already in use | Stop conflicting local PostgreSQL or use that server with its correct URL. |
| Port 8000 or 5173 occupied | Stop the old process using the port before starting. Vite intentionally uses a fixed port. |
| JWT_SECRET error | Ensure `backend/.env` exists, the secret is random and at least 32 characters. Restart FastAPI. |
| Cannot create account / API error | Make sure backend terminal is still running; inspect the FastAPI logs. |
| Session expired | Sign out and sign in again. |
| Progress changed in another tab | Reload before saving; avoid editing progress in several tabs at once. |
| Python runner unavailable | Check internet/CDN access or run the downloaded .py file directly with VS Code. |
| AI mentor only provides hints | Expected until you configure your own model API key; you can use ChatGPT separately for personalized review. |

## Daily start and stop

After the first setup, you do not need to reinstall dependencies every day. Start Docker database if using it (`docker compose up -d db`), start FastAPI in terminal 1 and Vite in terminal 2 using the same commands. Ctrl+C in each terminal stops the servers. `docker compose stop db` stops the database without removing the stored data.

## Run tests

From the root in PowerShell:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
cd ..\frontend
npm.cmd run build
```

The backend tests use a separate temporary SQLite database and do not overwrite personal progress. The frontend build checks types and creates `frontend/dist`. Full browser testing and real PostgreSQL integration testing are still required; see README for verified scope and limitations.
