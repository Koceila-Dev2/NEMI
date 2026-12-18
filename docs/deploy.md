# Deploying NEMI on Railway

The web app runs on [Railway](https://railway.com) from the `Dockerfile` at the repository root. Its database is the Supabase project `nemi-app`; Railway hosts no database.

Live at https://nemi-production-e1190edd.up.railway.app (project `surprising-enthusiasm`, service `NEMI`, environment `production`).

## What the image does

- Installs the locked dependencies with uv (no dev tools) and collects the static files at build time. WhiteNoise serves them compressed, with names that change with their content, so browsers cache them for a year.
- On start: stops if `DATABASE_URL` is missing, applies the migrations to `nemi-app`, then starts gunicorn on `$PORT` with 2 workers of 4 threads. A request that waits on n8n (a webhook can take up to 10 seconds) never blocks the dashboard.
- Runs as an unprivileged user.

To check it locally, with a throwaway SQLite database:

```bash
docker build -t nemi .
docker run --rm -p 8000:8000 -e SECRET_KEY=local -e DATABASE_URL=sqlite:////tmp/nemi.sqlite3 nemi
```

## Service settings

| Setting | Value |
| --- | --- |
| Source | GitHub repository `Koceila-Dev2/NEMI`, once its owner has installed the Railway GitHub app on it. Until then, the command line (below) |
| Branch | What is live: see below. Once Railway reads the repository: `integration` until the code freeze, then `main` |
| Builder | Dockerfile (found automatically) |
| Region | EU West (Amsterdam): the app and its data stay in the EU, next to `nemi-app` (eu-west-1) |
| Healthcheck path | `/healthz` |
| Replicas | 1 |
| Serverless (sleep when idle) | Off, so the first request of the demo does not wait for a cold start |
| Public networking | Generate a `*.up.railway.app` domain |

Keep **one replica**. The container runs `migrate` each time it starts (`Dockerfile`), and two replicas starting together would run the same migrations at the same time. Before adding replicas, move `migrate` to a release step (Railway's pre-deploy command) and take it out of the start command.

## Deploy from the command line

Until Railway can read the repository, deploy with the [Railway CLI](https://docs.railway.com/cli). Deploy an export of a commit rather than your working copy, so that local files such as `.env` never leave your machine:

```bash
railway login
rm -rf /tmp/nemi-deploy && mkdir /tmp/nemi-deploy
git archive frontend | tar -x -C /tmp/nemi-deploy
cd /tmp/nemi-deploy
railway up -p <project-id> -e production -s NEMI --ci
```

`--ci` streams the build logs and returns once the healthcheck has passed. Run it from inside the folder: `railway up .` fails with `prefix not found`.

**Which branch is live.** Deploy a reviewed branch: `integration` (then `main` after the freeze) whenever it holds the work to show, and replace `frontend` above with it. Until #55 is merged, the live URL runs `frontend`, whose pages already passed review on that PR. A branch that adds a migration is never deployed before its review: the container migrates `nemi-app` as it starts, and that database is shared by every deploy.

## Variables

Secrets are pasted by a team member into the service's Variables tab, never committed and never sent in a group chat.

| Variable | Value | Secret |
| --- | --- | --- |
| `SECRET_KEY` | A long random string: `uv run python -c "import secrets; print(secrets.token_urlsafe(50))"` | Yes |
| `DATABASE_URL` | `nemi-app` connection string, session pooler (port 5432). See [supabase.md](supabase.md) | Yes |
| `DEBUG` | `False` | No |
| `N8N_SERVICE_TOKEN` | Random string, the same as in n8n's credentials (n8n → Django) | Yes |
| `DJANGO_TO_N8N_TOKEN` | Random string, the same as in n8n's webhook check (Django → n8n) | Yes |
| `N8N_WEBHOOK_BASE_URL` | Base URL of the n8n instance, such as `https://n8n.example.com` | No |
| `CLIENT_DEMO_DATABASE_URL` | `client-demo` connection string with the `nemi_connector` role, once the Supabase connector (T8) is merged | Yes |
| `INTERNAL_API_ALLOW_DPO_TRANSITIONS` | `False`, or leave it unset. Never `True` here | No |

`ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` need no value on Railway: the settings add the service's domain (`RAILWAY_PUBLIC_DOMAIN`, set by Railway) and the host Railway's healthchecks use (`healthcheck.railway.app`). Set them only for a custom domain. Railway also sets `PORT`.

## After the first deploy

1. `https://<domain>/healthz` returns `{"status": "ok"}`, and `https://<domain>/` shows the dashboard.
2. `POST https://<domain>/api/internal/requests/` without a token returns 401.
3. Send the domain and the two n8n tokens to the n8n owner privately.

## Before the demo

- Open the URL 5 minutes before going on stage.
- A deploy restarts the app: freeze the branch that is live before the demo, and deploy `main` (tag `v1-demo`) for it.
