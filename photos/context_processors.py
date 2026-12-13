from django.conf import settings


def app_version(request):
    """Версия приложения (короткий SHA коммита из CI) и метка тестового сервера."""
    return {"app_version": settings.APP_VERSION, "env_label": settings.ENV_LABEL}
