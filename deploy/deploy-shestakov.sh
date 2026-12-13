#!/bin/sh
# Деплой личного стенда: сборка образа из текущего каталога и перезапуск compose.
# Запуск на ВМ из корня проекта: sh deploy/deploy-shestakov.sh <версия>
# Секреты лежат только в deploy/.env на ВМ (создается один раз, в Git не попадает).
set -eu
VERSION="${1:-dev}"
cd "$(dirname "$0")/.."

if [ ! -f deploy/.env ]; then
    umask 077
    cat > deploy/.env <<ENV
DJANGO_SECRET_KEY=$(head -c 48 /dev/urandom | base64 | tr -d '\n/+=')
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=team154.devops-stud.ru,192.168.1.154,127.0.0.1,localhost
DJANGO_CSRF_TRUSTED_ORIGINS=https://team154.devops-stud.ru
POSTGRES_DB=mygallery
POSTGRES_USER=mygallery
POSTGRES_PASSWORD=$(head -c 24 /dev/urandom | base64 | tr -d '\n/+=')
ENV
fi

docker build -q --build-arg APP_VERSION="$VERSION" -t "shestakov-mygallery:$VERSION" .
APP_VERSION="$VERSION" docker compose -f deploy/compose.shestakov.yaml --env-file deploy/.env up -d
docker compose -f deploy/compose.shestakov.yaml --env-file deploy/.env ps
