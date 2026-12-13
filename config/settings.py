"""Настройки MyGallery, читаемые из файла .env (через django-environ).

Файл .env не должен попадать в Git (он добавлен в .gitignore).
Скопируйте .env.example в .env и заполните реальные значения.
"""
import os
from pathlib import Path

import environ
from django.core.exceptions import ImproperlyConfigured

from .settings_base import *  # noqa: F401,F403

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DJANGO_DEBUG=(bool, False),
    MAX_UPLOAD_SIZE_MB=(int, 10),
    DJANGO_SCRIPT_NAME=(str, ""),
    DJANGO_CSRF_TRUSTED_ORIGINS=(list, []),
)
env.read_env(BASE_DIR / ".env")

required_variables = [
    "DJANGO_SECRET_KEY",
    "DJANGO_ALLOWED_HOSTS",
    "POSTGRES_DB",
    "POSTGRES_USER",
    "POSTGRES_PASSWORD",
    "POSTGRES_HOST",
    "POSTGRES_PORT",
]
missing_variables = [name for name in required_variables if not os.environ.get(name)]
if missing_variables:
    raise ImproperlyConfigured(
        "Отсутствуют обязательные переменные окружения: {}. "
        "Скопируйте .env.example в .env и заполните значения.".format(
            ", ".join(missing_variables)
        )
    )

SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]

# DEBUG=True допустим только для локальной разработки.
# Перед публикацией в Интернет установите DEBUG=False.
DEBUG = env.bool("DJANGO_DEBUG")

ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS")
if not ALLOWED_HOSTS:
    raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS не может быть пустым.")

# Приложение работает за Nginx, который терминирует TLS: реальный протокол
# запроса приходит в заголовке X-Forwarded-Proto (его задает nginx).
# Без этой настройки Django считает запрос http, и CSRF-проверка
# Origin/Referer (https) завершается 403. Локально без nginx заголовок
# отсутствует и настройка не влияет на поведение.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ["POSTGRES_DB"],
        "USER": os.environ["POSTGRES_USER"],
        "PASSWORD": os.environ["POSTGRES_PASSWORD"],
        "HOST": os.environ["POSTGRES_HOST"],
        "PORT": os.environ["POSTGRES_PORT"],
    }
}

MAX_UPLOAD_SIZE_MB = env.int("MAX_UPLOAD_SIZE_MB")
MAX_UPLOAD_SIZE = MAX_UPLOAD_SIZE_MB * 1024 * 1024

# Приложение опубликовано через nginx по префиксу (например, /mygallery):
# nginx отрезает префикс, а Django добавляет его во все ссылки и редиректы.
# Пустое значение - приложение работает в корне сайта.
SCRIPT_NAME = env("DJANGO_SCRIPT_NAME").rstrip("/")
if SCRIPT_NAME:
    FORCE_SCRIPT_NAME = SCRIPT_NAME
    # Задаем явно: Django кэширует STATIC_URL при первом обращении (еще до
    # запроса, при старте WhiteNoise), и префикс иначе не попадает в ссылки.
    STATIC_URL = SCRIPT_NAME + "/static/"
    SESSION_COOKIE_PATH = SCRIPT_NAME + "/"
    CSRF_COOKIE_PATH = SCRIPT_NAME + "/"

# Адреса, с которых разрешены POST-формы (https://домен), через запятую.
CSRF_TRUSTED_ORIGINS = env.list("DJANGO_CSRF_TRUSTED_ORIGINS")

# Статика собирается в образ (collectstatic) и отдается WhiteNoise со сжатием.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}
