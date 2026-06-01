"""Development settings — supports SQLite and no Redis for local dev."""
from .base import *  # noqa
import os

DEBUG = True

# Use simple static files storage in dev/test — no manifest needed
STATICFILES_STORAGE = "django.contrib.staticfiles.storage.StaticFilesStorage"

# Allow SQLite for local dev without PostgreSQL
if env.bool("USE_SQLITE", default=False):  # noqa
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",  # noqa
        }
    }

# Use local memory cache if Redis isn't available
REDIS_URL = env("REDIS_URL", default="")  # noqa
if not REDIS_URL:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        }
    }
    SESSION_ENGINE = "django.contrib.sessions.backends.db"

# Relax CORS in dev
CORS_ALLOW_ALL_ORIGINS = True

# Show emails in console
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Disable rate limiting in dev
RATELIMIT_ENABLE = False
