from pathlib import Path
import os
import sys
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name, default):
    return os.getenv(
        name, "1" if default else "0"
    ).strip().lower() in {"1", "true", "yes", "on"}


def env_list(name, default=""):
    return [
        x.strip()
        for x in os.getenv(name, default).split(",")
        if x.strip()
    ]


# ================= SECURITY =================

DEBUG = env_bool("DJANGO_DEBUG", False)

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "")

if not SECRET_KEY:
    if DEBUG or "test" in sys.argv:
        SECRET_KEY = "cdio-dev-key-not-for-production"
    else:
        raise ImproperlyConfigured(
            "Thiếu biến môi trường DJANGO_SECRET_KEY."
        )


ALLOWED_HOSTS = env_list(
    "DJANGO_ALLOWED_HOSTS",
    "127.0.0.1,localhost"
)

CSRF_TRUSTED_ORIGINS = env_list(
    "DJANGO_CSRF_TRUSTED_ORIGINS"
)


# ================= RENDER =================

_render_host = os.getenv("RENDER_EXTERNAL_HOSTNAME")

if _render_host:
    ALLOWED_HOSTS.append(_render_host)
    CSRF_TRUSTED_ORIGINS.append(f"https://{_render_host}")


# ================= RAILWAY =================

if os.getenv("RAILWAY_ENVIRONMENT"):
    ALLOWED_HOSTS.extend([
        "healthcheck.railway.app",
        "proctorai.up.railway.app",
    ])

    CSRF_TRUSTED_ORIGINS.append(
        "https://proctorai.up.railway.app"
    )

_railway_host = os.getenv("RAILWAY_PUBLIC_DOMAIN")

if _railway_host:
    ALLOWED_HOSTS.append(_railway_host)

    CSRF_TRUSTED_ORIGINS.append(
        f"https://{_railway_host}"
    )


# ================= HUGGING FACE =================

_space_host = os.getenv("SPACE_HOST")

if _space_host:
    ALLOWED_HOSTS.append(_space_host)
    CSRF_TRUSTED_ORIGINS.append(f"https://{_space_host}")


# Loại bỏ các giá trị trùng lặp
ALLOWED_HOSTS = list(dict.fromkeys(ALLOWED_HOSTS))

CSRF_TRUSTED_ORIGINS = list(
    dict.fromkeys(CSRF_TRUSTED_ORIGINS)
)


# ================= APPLICATIONS =================

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "core",
]


MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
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
            ]
        },
    }
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"


# ================= DATABASE =================

DATA_DIR = Path(
    os.getenv("DJANGO_DATA_DIR", BASE_DIR)
)

if os.getenv("DATABASE_URL"):
    import dj_database_url

    DATABASES = {
        "default": dj_database_url.parse(
            os.environ["DATABASE_URL"],
            conn_max_age=60
        )
    }

else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": DATA_DIR / "db.sqlite3",
        }
    }


# ================= PASSWORD =================

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"
    },
]


# ================= LANGUAGE =================

LANGUAGE_CODE = "vi"
TIME_ZONE = "Asia/Ho_Chi_Minh"

USE_I18N = True
USE_TZ = True


# ================= STATIC & MEDIA =================

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "media/"
MEDIA_ROOT = DATA_DIR / "media"

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage"
    },
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG
            else "whitenoise.storage.CompressedStaticFilesStorage"
        )
    },
}


# ================= USER =================

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "core.User"

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "dashboard"
LOGOUT_REDIRECT_URL = "login"


# ================= AI =================

AI_ENABLED = os.getenv(
    "PROCTORING_AI_ENABLED", "1"
) == "1"

DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024


# ================= HTTPS =================

if (
    not DEBUG
    and "test" not in sys.argv
    and env_bool("DJANGO_HTTPS", True)
):
    SECURE_SSL_REDIRECT = True

    SECURE_REDIRECT_EXEMPT = [
        r"^healthz/?$"
    ]

    SECURE_PROXY_SSL_HEADER = (
        "HTTP_X_FORWARDED_PROTO",
        "https"
    )

    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

    SECURE_HSTS_SECONDS = int(
        os.getenv("DJANGO_HSTS_SECONDS", "0")
    )

    SECURE_HSTS_INCLUDE_SUBDOMAINS = (
        SECURE_HSTS_SECONDS > 0
    )


# ================= LOGGING =================

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,

    "handlers": {
        "console": {
            "class": "logging.StreamHandler"
        }
    },

    "root": {
        "handlers": ["console"],
        "level": os.getenv(
            "DJANGO_LOG_LEVEL", "INFO"
        )
    }
}