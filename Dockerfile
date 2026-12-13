# MyGallery (Django) - образ для продуктового сервера команды 154.
# Приложение работает под Gunicorn, статику отдает WhiteNoise,
# миграции применяются при старте контейнера (docker-entrypoint.sh).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings

WORKDIR /app

# Сначала зависимости - слой кэшируется, пока requirements.txt не меняется.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Каталог для фотографий (MEDIA_ROOT), поверх него монтируется volume.
RUN mkdir -p /app/media

COPY . .

# Статику собираем при сборке образа: для collectstatic не нужны ни БД,
# ни секреты, поэтому используются тестовые настройки.
RUN DJANGO_SETTINGS_MODULE=config.settings_test python manage.py collectstatic --noinput -v 0

RUN adduser --disabled-password --gecos "" appuser \
    && chown -R appuser:appuser /app \
    && chmod +x /app/docker-entrypoint.sh

# Версия = короткий SHA коммита (передается из CI). Объявлена в конце,
# чтобы смена версии не сбрасывала кэш слоев с зависимостями.
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION}

# Не запускаем контейнер от root.
USER appuser

EXPOSE 8000

# Docker считает контейнер здоровым, только если /health/ отвечает 200
# (приложение запущено и PostgreSQL доступна).
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health/', timeout=4).status == 200 else 1)"

ENTRYPOINT ["/app/docker-entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--access-logfile", "-"]
