"""Настройки только для прогона тестов без PostgreSQL.

Используются с командой:
    DJANGO_SETTINGS_MODULE=config.settings_test python manage.py test

Основной БД проекта является PostgreSQL (config/settings.py).
Здесь используется временная SQLite-база только для изолированных тестов,
чтобы проверить логику приложения там, где PostgreSQL недоступен.
"""
import tempfile

from .settings_base import *  # noqa: F401,F403

SECRET_KEY = "test-secret-key-not-for-production"
DEBUG = True
ALLOWED_HOSTS = ["*"]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db_test.sqlite3",
        "TEST": {"NAME": None},
    }
}

# Файлы, загруженные в тестах, не должны попадать в реальный media/ каталог.
MEDIA_ROOT = Path(tempfile.gettempdir()) / "mygallery_test_media"
