"""Django settings for the Essa Fitness backend.

Values come from environment variables, loaded from a .env file in
development (project root or backend directory) or injected by Docker.
"""

from pathlib import Path
import os

import dj_database_url
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = BASE_DIR.parent

# Root .env takes precedence, then backend/.env, then real environment variables.
load_dotenv(PROJECT_DIR / ".env")
load_dotenv(BASE_DIR / ".env")


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def env_bool(name: str, default: bool = False) -> bool:
    return env(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def env_list(name: str, default: str = "") -> list[str]:
    return [item.strip() for item in env(name, default).split(",") if item.strip()]


def env_clean(name: str, default: str = "") -> str:
    """Read an env value and strip accidental quotes/whitespace from .env."""
    return env(name, default).strip().strip('"').strip("'")


SECRET_KEY = env("DJANGO_SECRET_KEY", "unsafe-dev-key-change-me")
DEBUG = env_bool("DJANGO_DEBUG", True)

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
SITE_DOMAIN = env("SITE_DOMAIN", "localhost")
SITE_URL = env_clean("SITE_URL", f"http://{SITE_DOMAIN}:8090").rstrip("/")
# Public origin of the React frontend (www domain in production).
# FRONTEND_URL wins, then SITE_URL, then the local Vite dev server.
FRONTEND_URL = (
    env_clean("FRONTEND_URL")
    or env_clean("SITE_URL")
    or "http://localhost:5173"
).rstrip("/")
# Public origin of this Django API (api domain in production).
API_URL = env_clean("API_URL", SITE_URL).rstrip("/")

CSRF_TRUSTED_ORIGINS = env_list(
    "CSRF_TRUSTED_ORIGINS", f"http://{SITE_DOMAIN},https://{SITE_DOMAIN}"
)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework.authtoken",
    "rest_framework_simplejwt",
    "corsheaders",
    "accounts",
    "api",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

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

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# Supabase Postgres when DATABASE_URL / SUPABASE_DB_URL is set, SQLite otherwise.
# Supabase keys are exposed for server-side use; the database itself is reached
# through its Postgres connection string from the Supabase dashboard.
SUPABASE_URL = env("SUPABASE_URL")
SUPABASE_ANON_KEY = env("SUPABASE_ANON_KEY")
SUPABASE_SERVICE_ROLE_KEY = env("SUPABASE_SERVICE_ROLE_KEY")
DATABASE_URL = env("DATABASE_URL") or env("SUPABASE_DB_URL")

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": env("DJANGO_DB_PATH", str(BASE_DIR / "db.sqlite3")),
    }
}

if DATABASE_URL:
    DATABASES["default"] = dj_database_url.parse(DATABASE_URL, conn_max_age=600)
    if DATABASES["default"]["ENGINE"].endswith("postgresql"):
        DATABASES["default"].setdefault("OPTIONS", {}).setdefault("sslmode", "require")

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = env("DJANGO_TIME_ZONE", "UTC")
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

# The React build is served by Django in Docker (single container on 8090).
FRONTEND_DIST_DIR = Path(
    env("FRONTEND_DIST_DIR", str(PROJECT_DIR / "frontend" / "dist"))
)
if FRONTEND_DIST_DIR.exists():
    # Serves /assets/*, /logo.png and other built files at the site root.
    WHITENOISE_ROOT = str(FRONTEND_DIST_DIR)

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# S3 for uploaded media (blog cover images). Enabled when a bucket is configured.
USE_S3 = env_bool("USE_S3", bool(env("AWS_STORAGE_BUCKET_NAME")))
if USE_S3:
    AWS_ACCESS_KEY_ID = env("AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY = env("AWS_SECRET_ACCESS_KEY")
    AWS_STORAGE_BUCKET_NAME = env("AWS_STORAGE_BUCKET_NAME")
    AWS_S3_REGION_NAME = env("AWS_S3_REGION_NAME", "us-east-1")
    AWS_S3_ENDPOINT_URL = env("AWS_S3_ENDPOINT_URL") or None
    AWS_S3_CUSTOM_DOMAIN = env("AWS_S3_CUSTOM_DOMAIN") or None
    AWS_DEFAULT_ACL = None
    AWS_S3_FILE_OVERWRITE = False
    AWS_QUERYSTRING_AUTH = env_bool("AWS_QUERYSTRING_AUTH", True)
    AWS_S3_OBJECT_PARAMETERS = {"CacheControl": "max-age=86400"}

    STORAGES["default"] = {
        "BACKEND": "storages.backends.s3.S3Storage",
    }

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "accounts.User"

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# Email: SMTP settings come from .env only (nothing hardcoded).
# For Gmail use EMAIL_HOST=smtp.gmail.com, EMAIL_PORT=587, EMAIL_USE_TLS=True
# and a 16-character Google App Password as EMAIL_HOST_PASSWORD.
# Locally you can set EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend.
EMAIL_BACKEND = env_clean(
    "EMAIL_BACKEND", "django.core.mail.backends.smtp.EmailBackend"
)
EMAIL_HOST_USER = env_clean("EMAIL_HOST_USER")
# Google shows app passwords in groups of four (") and users often paste
# them with quotes or spaces; neither is part of the real password.
EMAIL_HOST_PASSWORD = "".join(env_clean("EMAIL_HOST_PASSWORD").split())
EMAIL_HOST = env_clean("EMAIL_HOST") or (
    "smtp.gmail.com" if EMAIL_HOST_USER.lower().endswith("@gmail.com") else "localhost"
)
EMAIL_PORT = int(env("EMAIL_PORT", "587"))
EMAIL_USE_SSL = env_bool("EMAIL_USE_SSL", False)
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", not EMAIL_USE_SSL)
if EMAIL_USE_SSL:
    EMAIL_USE_TLS = False
EMAIL_TIMEOUT = int(env("EMAIL_TIMEOUT", "10"))
DEFAULT_FROM_EMAIL = env(
    "DEFAULT_FROM_EMAIL", f"Essa Fitness <no-reply@{SITE_DOMAIN}>"
)
ADMIN_EMAIL = env("ADMIN_EMAIL", DEFAULT_FROM_EMAIL)

REST_FRAMEWORK = {
    # Accept both Django token auth ("Token <key>") and JWT
    # ("Bearer <jwt>"). TokenAuthentication is tried first, so existing
    # tokens keep working; JWTAuthentication handles Bearer tokens.
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ],
}

# CORS: allow the frontend origins (comma separated). In Docker, nginx proxies
# /api so requests are same-origin, but this keeps local dev working too.
CORS_ALLOWED_ORIGINS = env_list(
    "CORS_ALLOWED_ORIGINS",
    f"http://localhost:5173,http://localhost:8090,{FRONTEND_URL}",
)
# Token/session auth sends no cross-site cookies, so keep credentials off.
CORS_ALLOW_CREDENTIALS = env_bool("CORS_ALLOW_CREDENTIALS", False)

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = env_bool("DJANGO_SECURE_COOKIES", True)
    CSRF_COOKIE_SECURE = env_bool("DJANGO_SECURE_COOKIES", True)
