"""Settings for the test suite.

Tests run on a local SQLite database by default, so they never touch Supabase and run in CI
without secrets. Set TEST_DATABASE_URL to run them against Postgres.
"""

from nemi.settings import *  # noqa: F403
from nemi.settings import BASE_DIR, env

DATABASES = {
    "default": env.db_url_config(
        env.str("TEST_DATABASE_URL", default="") or f"sqlite:///{BASE_DIR / 'test.sqlite3'}"
    ),
}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
