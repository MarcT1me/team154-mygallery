#!/bin/sh
# Перед запуском приложения применяем миграции БД, затем выполняем CMD.
set -e
python manage.py migrate --noinput
exec "$@"
