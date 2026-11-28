# Deploy the Academy to Render (free preview)

This package adds a root Dockerfile and render.yaml. React and FastAPI share one HTTPS origin; Render provisions PostgreSQL and generates the JWT secret. No AI API key is required for built-in tutor hints.

1. Create an empty private GitHub repository named `ai-engineering-academy` (no initial README, license or gitignore). Extract this archive and open its inner `ai-engineering-academy` directory in VS Code.
2. In the VS Code terminal run `git init`, `git add .`, `git commit -m "Initial academy deployment"`, `git branch -M main`, `git remote add origin https://github.com/AstroCodeJeeva/ai-engineering-academy.git`, and `git push -u origin main`. Sign in via Git Credential Manager if prompted. Never commit a real .env file or token.
3. Sign in to https://dashboard.render.com/ with GitHub. Choose New > Blueprint and authorize access to the repository. Select it, confirm both the web service and database are on free plans, then deploy. If a free database is unavailable in your workspace, stop rather than selecting a paid plan without approval.
4. Open the URL Render assigns to the web service. Check `/api/health`, register a test user, log in, submit a quiz and verify progress persists after signing out and back in. Export important progress regularly.

**Limitations:** Render's free web service sleeps when idle and its free database expires after 30 days. This is a temporary demonstration, not a permanent year-long learning platform. Before expiry, export your data and move to durable PostgreSQL hosting. No production security review, Docker image build, or deployed browser test has been completed here. The previous API tests used SQLite. Keep the app private in practice (do not distribute the demo link) until the security and abuse protections are reviewed; a private GitHub repository does not make the hosted site private.

Official docs: https://render.com/docs/free and https://render.com/docs/infrastructure-as-code
