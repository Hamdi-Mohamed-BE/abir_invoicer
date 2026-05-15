"""Django settings for Invoicer (customer credits)."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY", "dev-only-change-me-in-production-invoicer-2026"
)

DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"

ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")

INSTALLED_APPS = [
    "unfold",
    "unfold.contrib.filters",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "customers",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "customers.middleware.ReminderSyncMiddleware",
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
                "django.template.context_processors.i18n",
                "customers.context_processors.active_notifications",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en"
TIME_ZONE = "Africa/Algiers"
# Translations off for now — set True and restore LocaleMiddleware, LANGUAGES, LOCALE_PATHS, i18n_patterns.
USE_I18N = False
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"] if (BASE_DIR / "static").exists() else []

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "admin:login"
LOGIN_REDIRECT_URL = "dashboard"

# Days before due date when we create in-app reminder notifications (plus due day & overdue).
CREDIT_REMINDER_DAYS_BEFORE = [7, 3, 1]

UNFOLD = {
    "SITE_TITLE": "Invoicer",
    "SITE_HEADER": "Invoicer",
    "SITE_SUBHEADER": "Customer credit management",
    "SITE_SYMBOL": "receipt_long",
    "SHOW_HISTORY": True,
    "SHOW_VIEW_ON_SITE": False,
    "ENVIRONMENT": "customers.utils.environment_callback",
    "COLORS": {
        "base": {
            "50": "oklch(98.5% 0 0)",
            "100": "oklch(96% 0 0)",
            "200": "oklch(90% 0 0)",
            "300": "oklch(83% 0 0)",
            "400": "oklch(64% 0 0)",
            "500": "oklch(45% 0 0)",
            "600": "oklch(35% 0 0)",
            "700": "oklch(28% 0 0)",
            "800": "oklch(21% 0 0)",
            "900": "oklch(15% 0 0)",
            "950": "oklch(10% 0 0)",
        },
        "primary": {
            "50": "oklch(97% 0.02 200)",
            "100": "oklch(93% 0.04 200)",
            "200": "oklch(88% 0.07 200)",
            "300": "oklch(80% 0.10 200)",
            "400": "oklch(72% 0.12 198)",
            "500": "oklch(62% 0.14 196)",
            "600": "oklch(52% 0.13 195)",
            "700": "oklch(44% 0.11 194)",
            "800": "oklch(35% 0.08 193)",
            "900": "oklch(28% 0.06 192)",
            "950": "oklch(20% 0.04 191)",
        },
        "font": {
            "subtle-light": "var(--color-base-500)",
            "subtle-dark": "var(--color-base-400)",
            "default-light": "var(--color-base-600)",
            "default-dark": "var(--color-base-300)",
            "important-light": "var(--color-base-900)",
            "important-dark": "var(--color-base-100)",
        },
    },
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": True,
        "navigation": [
            {
                "title": "Invoicer",
                "separator": True,
                "items": [
                    {"title": "Dashboard", "icon": "dashboard", "link": "/"},
                ],
            },
        ],
    },
}
