"""Settings for the test suite.

Tests run on a local SQLite database by default, so they never touch Supabase and run in CI
without secrets. Set TEST_DATABASE_URL to run them against Postgres.
"""

from nemi.settings import *  # noqa: F403
from nemi.settings import BASE_DIR, MIDDLEWARE, env

DATABASES = {
    "default": env.db_url_config(
        env.str("TEST_DATABASE_URL", default="") or f"sqlite:///{BASE_DIR / 'test.sqlite3'}"
    ),
}
NEMI_HASH_KEY = "test-hash-key"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
# Tests render templates without running `collectstatic` first, so WhiteNoise has nothing to
# serve.
MIDDLEWARE = [name for name in MIDDLEWARE if not name.startswith("whitenoise.")]
# The test client speaks plain HTTP.
SECURE_SSL_REDIRECT = False
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
