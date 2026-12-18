# NEMI

[![CI](https://github.com/Koceila-Dev2/NEMI/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Koceila-Dev2/NEMI/actions/workflows/ci.yml)

NEMI handles GDPR erasure requests (Article 17) end to end for small B2C companies without a
technical team: it qualifies the request, finds the person in the company's tools, waits for the
DPO's approval, deletes, checks that nothing is left, and stores a timestamped proof.

## Stack

- Python 3.12, Django 5.2, Django REST Framework
- Postgres (Supabase project `nemi-app`) in production, SQLite locally by default
- [uv](https://docs.astral.sh/uv/) for dependencies, `ruff` for lint and format, `pytest-django` for tests

## Project layout

```
app/                    Django project (manage.py)
  nemi/                 settings, urls, wsgi
  organizations/        Organization, Membership
  dsr/                  deletion requests, events, mail log, business services
  connectors/           connectors to the client's systems
  proofs/               deletion proofs, registry, certificate
  api/                  internal API for n8n
  dashboard/            DPO pages
  templates/emails/     email copy
```

## Run locally

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/). It installs Python 3.12
if needed.

```bash
uv sync
cp .env.example .env
uv run python app/manage.py migrate
uv run python app/manage.py runserver
```

The app runs at http://127.0.0.1:8000 and `GET /healthz` returns `{"status": "ok"}`.
Without `DATABASE_URL`, data goes to `app/db.sqlite3`. To use the Supabase databases
(`nemi-app` for Django, `client-demo` for the connector), follow [docs/supabase.md](docs/supabase.md).

To use the admin, create a user with `uv run python app/manage.py createsuperuser`.

## Deploy

The app runs on Railway from the `Dockerfile`, with `nemi-app` as its database:
https://nemi-production-e1190edd.up.railway.app. Settings, variables and checks:
[docs/deploy.md](docs/deploy.md).

## Internal API

n8n talks to Django through `/api/internal/`, with a service token. Endpoints, idempotency
keys and `curl` examples: [docs/api.md](docs/api.md).

## Environment variables

All settings come from environment variables, documented in [`.env.example`](.env.example).
`SECRET_KEY` is required. Never commit `.env`.

## Tests and code quality

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Tests run on a throwaway SQLite database, so they never touch Supabase and need no secret.
Set `TEST_DATABASE_URL` to run them against Postgres instead.

Run `uv run ruff format .` to format the code before committing.

The [CI workflow](.github/workflows/ci.yml) runs the same three commands on every push and on every
pull request into `integration` or `main`. Its tests use a throwaway Postgres service, so the
row-lock and Supabase connector tests run there too. It also checks that the Docker image builds.
