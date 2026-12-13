"""Базовые настройки MyGallery, общие для всех окружений.

Реальные значения (ключи, подключение к БД) подставляются из .env
в config/settings.py. Для запуска тестов без PostgreSQL есть
config/settings_test.py (использует временную SQLite только для тестов).
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "photos",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # WhiteNoise отдает статику (CSS) самим приложением, без отдельного веб-сервера.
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
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "photos.context_processors.app_version",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

LANGUAGE_CODE = "ru-ru"
TIME_ZONE = "Asia/Barnaul"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "gallery"
LOGOUT_REDIRECT_URL = "login"

# Ограничение размера загружаемого файла (по умолчанию 10 МБ,
# может быть переопределено переменной окружения MAX_UPLOAD_SIZE_MB).
MAX_UPLOAD_SIZE_MB = 10
MAX_UPLOAD_SIZE = MAX_UPLOAD_SIZE_MB * 1024 * 1024

# Поддерживаемые форматы изображений: JPEG, PNG, WebP.
# Расширение используется только как предварительная проверка,
# содержимое файла дополнительно проверяется через Pillow.
IMAGE_ALLOWED_EXTENSIONS = [".jpg", ".jpeg", ".png", ".webp"]
IMAGE_ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}

DATABASES = {}

# Версия приложения: короткий SHA коммита, передается при сборке образа в CI
# (docker build --build-arg APP_VERSION=...). Показывается в подвале и в /health/.
APP_VERSION = os.environ.get("APP_VERSION", "dev")

# Надпись-предупреждение под шапкой. Задается только на тестовом сервере (в его .env).
ENV_LABEL = os.environ.get("MYGALLERY_ENV_LABEL", "")
