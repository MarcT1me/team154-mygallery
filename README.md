# MyGallery (команда 154)

Учебный проект команды 154 по курсу "Введение в DevOps", лабораторная работа 5.
За основу взяли MyGallery из examples/mygallery. Это фотоальбом на Django: пользователь входит
под своей учеткой, загружает фото и смотрит их. Мы его доработали и настроили CI/CD с деплоем
на ВМ команды vm154.

- сайт: https://team154.devops-stud.ru/mygallery/ (по IP: http://192.168.1.154/mygallery/)
- тестовый сервер (ветка dev): https://team154.devops-stud.ru/mygallery-test/
- проверка: https://team154.devops-stud.ru/mygallery/health/

## Команда

- Мороренко Дмитрий (mororenko.44071), тимлид
- nastyushenk.44011
- shestakov.44072
- WhiteVisnu (WhiteVisnuPirat)

## Что добавили

- поиск по названию и описанию, сортировка
- у фото есть описание, размер файла и своя страница
- удаление с подтверждением, удалить можно только свое фото
- статистика: сколько фото и сколько места они занимают
- `/health/` проверяет приложение и базу, в ответе версия
- версия (sha коммита) внизу страницы
- на тестовом сервере желтая плашка "Тестовый сервер"
- редактирование названия и описания фото, только своего (Шестаков Т.)
- тесты на все это, 30 штук (`photos/tests.py`)

Стек: Python 3.12, Django 5.2, PostgreSQL 16, gunicorn, whitenoise, Docker.

## Как запустить у себя

Нужны Docker и Docker Compose.

```
cp .env.example .env      # поменять пароли и DJANGO_SECRET_KEY
docker compose up -d --build
docker compose exec web python manage.py createsuperuser
```

Приложение будет на http://localhost:8000/. Регистрации нет, пользователей заводит админ в `/admin/`.

Тесты без PostgreSQL (на sqlite):

```
pip install -r requirements.txt
DJANGO_SETTINGS_MODULE=config.settings_test python manage.py test
```

## Что где лежит

- `config/` - настройки django
- `photos/` - само приложение: модель, формы, views, тесты
- `templates/`, `static/` - шаблоны и css
- `Dockerfile`, `docker-entrypoint.sh` - образ, при старте делает migrate
- `compose.yaml` - запуск у себя
- `deploy/compose.prod.yaml` - прод: web, web2 и db
- `deploy/compose.test.yaml` - тестовый сервер со своей базой
- `.gitlab-ci.yml` - пайплайн

## CI/CD

Этапы: lint (ruff), test, build, deploy.

- коммит в dev: сборка образа и сразу деплой на тестовый сервер
- коммит в main: сборка образа, деплой на прод запускаем вручную кнопкой в GitLab

Образы лежат в Container Registry проекта, тег = короткий sha коммита.
На проде два контейнера с приложением, web и web2. Деплой обновляет их по очереди,
nginx в это время отправляет запросы в тот, который работает, поэтому сайт не падает.

Ключ для входа на сервер лежит в переменной `RSA_PRIVATE_KEY_GITLAB_PROD` (File, Protected).
Пароли и секретный ключ django есть только в `.env` на сервере, в репозитории их нет.

## Копия на GitHub

Репозиторий на GitLab сейчас недоступен части команды, поэтому есть копия на GitHub
(MarcT1me/team154-mygallery). В ней тот же код и CI на GitHub Actions
(`.github/workflows/ci.yml`): ruff, тесты, сборка образа на каждый PR и push в main.
Отдельный стенд с этой веткой: https://team154.devops-stud.ru/mygallery8072/
(скрипт `deploy/deploy-shestakov.sh`).

## Как работаем

1. делаем изменения в ветке dev
2. проверяем на тестовом сервере
3. открываем Merge Request из dev в main, кто-то из команды смотрит и ставит approve
4. после мержа запускаем deploy-job
