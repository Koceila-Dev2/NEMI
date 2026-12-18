"""Django settings for NEMI.

Every value that changes between environments is read from environment variables.
See `.env.example` at the repository root for the full list.
"""

from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BASE_DIR.parent

env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1"]),
    CSRF_TRUSTED_ORIGINS=(list, []),
)
environ.Env.read_env(REPO_ROOT / ".env")

SECRET_KEY = env("SECRET_KEY")
DEBUG = env("DEBUG")
ALLOWED_HOSTS = env("ALLOWED_HOSTS")
CSRF_TRUSTED_ORIGINS = env("CSRF_TRUSTED_ORIGINS")

# On Railway: accept the service's public domain, and the host its healthchecks use.
RAILWAY_PUBLIC_DOMAIN = env.str("RAILWAY_PUBLIC_DOMAIN", default="")
if RAILWAY_PUBLIC_DOMAIN:
    ALLOWED_HOSTS += [RAILWAY_PUBLIC_DOMAIN, "healthcheck.railway.app"]
    CSRF_TRUSTED_ORIGINS += [f"https://{RAILWAY_PUBLIC_DOMAIN}"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "organizations",
    "dsr",
    "connectors",
    "proofs",
    "api",
    "dashboard",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # Serves the collected static files when DEBUG is off, right after SecurityMiddleware.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "nemi.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "nemi.wsgi.application"

# Database of the NEMI app: Supabase project `nemi-app`. Defaults to a local SQLite file.
# This is the only database Django knows about, and the only one it ever migrates.
_default_db = env.db_url_config(
    env.str("DATABASE_URL", default="") or f"sqlite:///{BASE_DIR / 'db.sqlite3'}"
)
if _default_db["ENGINE"] == "django.db.backends.postgresql":
    _default_db.setdefault("OPTIONS", {}).setdefault(
        "sslmode", env.str("DATABASE_SSLMODE", default="require")
    )
    _default_db["CONN_MAX_AGE"] = env.int("DATABASE_CONN_MAX_AGE", default=60)
    _default_db["CONN_HEALTH_CHECKS"] = True
DATABASES = {"default": _default_db}

# Client's fake CRM: Supabase project `client-demo`. Deliberately NOT in DATABASES, so Django
# never migrates it. Only the Supabase connector opens it, with a least-privilege role.
CLIENT_DEMO_DATABASE_URL = env.str("CLIENT_DEMO_DATABASE_URL", default="")
# SSL mode of the client database when its URL does not set one.
CLIENT_DEMO_DATABASE_SSLMODE = env.str("CLIENT_DEMO_DATABASE_SSLMODE", default="require")

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Europe/Paris"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
# Hashed, compressed copies, cached for a year by browsers. Needs `collectstatic`.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
# Locally, look files up on each request instead of scanning STATIC_ROOT at startup.
WHITENOISE_AUTOREFRESH = DEBUG

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "UNAUTHENTICATED_USER": None,
    "EXCEPTION_HANDLER": "api.exceptions.handler",
}

# Internal API (n8n -> Django) and webhooks (Django -> n8n). See docs/contract.md.
N8N_SERVICE_TOKEN = env("N8N_SERVICE_TOKEN", default="")

# Key of the HMAC-SHA256 that replaces the requester's email at closure. Keep it stable:
# changing it changes every hash in the registry. Required when DEBUG is off (system check
# proofs.E001, run by `migrate`); with DEBUG on, SECRET_KEY is used when it is empty.
NEMI_HASH_KEY = env("NEMI_HASH_KEY", default="")
DJANGO_TO_N8N_TOKEN = env("DJANGO_TO_N8N_TOKEN", default="")
N8N_WEBHOOK_BASE_URL = env("N8N_WEBHOOK_BASE_URL", default="")
# Lets n8n make DPO decisions (e.g. approve) through `transitions/`, to test its workflows
# without the dashboard. Keep it off in production and during the demo.
INTERNAL_API_ALLOW_DPO_TRANSITIONS = env.bool("INTERNAL_API_ALLOW_DPO_TRANSITIONS", default=False)

# Railway's healthcheck calls /healthz over plain HTTP: never redirect it to HTTPS.
SECURE_REDIRECT_EXEMPT = [r"^healthz$"]

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    # HTTPS only, except for the platform's healthchecks, which come over plain HTTP.
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 3600

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", default="INFO")},
}
