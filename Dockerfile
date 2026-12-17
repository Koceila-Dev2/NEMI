# Image of the NEMI web app, built by Railway (or any Docker host) from the repository root.
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /bin/uv

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /srv

# Dependencies first, so a code change does not reinstall them.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

COPY app ./app

# Static files are collected at build time; this throwaway key never reaches the running app.
RUN SECRET_KEY=collectstatic-only python app/manage.py collectstatic --noinput

RUN useradd --system --no-create-home nemi
USER nemi

# Migrate nemi-app, then serve. Several workers and threads, so a request that waits on n8n
# (up to 10 s for a webhook) never blocks the dashboard.
CMD ["sh", "-c", ": \"${DATABASE_URL:?DATABASE_URL is not set}\" && python app/manage.py migrate --noinput && exec gunicorn nemi.wsgi:application --chdir app --bind 0.0.0.0:${PORT:-8000} --workers 2 --threads 4 --timeout 30 --no-control-socket"]
