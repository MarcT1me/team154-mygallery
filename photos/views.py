from mimetypes import guess_type

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import connection
from django.db.models import Count, Q, Sum
from django.http import FileResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .forms import GallerySearchForm, PhotoEditForm, PhotoUploadForm
from .models import Photo


def gallery_context(request, form):
    """Фотографии текущего пользователя с учетом поиска и сортировки."""
    own_photos = Photo.objects.filter(owner=request.user)
    stats = own_photos.aggregate(count=Count("id"), total_size=Sum("file_size"))

    search_form = GallerySearchForm(request.GET or None)
    photos = own_photos
    query = search_form.query() if request.GET else ""
    if query:
        photos = photos.filter(Q(title__icontains=query) | Q(description__icontains=query))
    if request.GET:
        photos = photos.order_by(*search_form.ordering())

    return {
        "photos": photos,
        "form": form,
        "search_form": search_form,
        "query": query,
        "is_filtered": bool(query),
        "stats": {"count": stats["count"], "total_size": stats["total_size"] or 0},
    }


@login_required
def gallery(request):
    """Главная страница: фотографии только текущего пользователя."""
    return render(request, "photos/gallery.html", gallery_context(request, PhotoUploadForm()))


@login_required
@require_POST
def photo_upload(request):
    """Загрузка фотографии: только авторизованным пользователям, только POST."""
    form = PhotoUploadForm(request.POST, request.FILES)
    if form.is_valid():
        photo = Photo(
            title=form.cleaned_data["title"],
            description=form.cleaned_data["description"],
            image=form.cleaned_data["image"],
            owner=request.user,
        )
        photo.save()
        messages.success(request, "Фотография «%s» загружена." % photo.title)
        return redirect("gallery")

    return render(request, "photos/gallery.html", gallery_context(request, form))


@login_required
def photo_detail(request, pk):
    """Страница фотографии: крупный просмотр, описание, размер, действия."""
    photo = get_object_or_404(Photo, pk=pk, owner=request.user)
    return render(request, "photos/photo_detail.html", {"photo": photo})


@login_required
@require_http_methods(["GET", "POST"])
def photo_edit(request, pk):
    """GET - форма с текущими значениями, POST - сохранение названия и описания.

    Изменять можно только свою фотографию: для чужой get_object_or_404 дает 404.
    """
    photo = get_object_or_404(Photo, pk=pk, owner=request.user)
    if request.method == "POST":
        form = PhotoEditForm(request.POST)
        if form.is_valid():
            photo.title = form.cleaned_data["title"]
            photo.description = form.cleaned_data["description"]
            photo.save(update_fields=["title", "description"])
            messages.success(request, "Изменения сохранены.")
            return redirect("photo_detail", pk=photo.pk)
    else:
        form = PhotoEditForm(initial={"title": photo.title, "description": photo.description})
    return render(request, "photos/photo_edit.html", {"photo": photo, "form": form})


@login_required
@require_http_methods(["GET", "POST"])
def photo_delete(request, pk):
    """GET - страница подтверждения, POST - удаление записи и файла."""
    photo = get_object_or_404(Photo, pk=pk, owner=request.user)
    if request.method == "POST":
        title = photo.title
        photo.delete()
        messages.success(request, "Фотография «%s» удалена." % title)
        return redirect("gallery")
    return render(request, "photos/photo_confirm_delete.html", {"photo": photo})


@login_required
def photo_image(request, pk):
    """Показывает оригинал фотографии только ее владельцу."""
    photo = get_object_or_404(Photo, pk=pk, owner=request.user)
    content_type, _ = guess_type(photo.image.name)
    if not content_type:
        content_type = "application/octet-stream"
    return FileResponse(photo.image.open("rb"), content_type=content_type)


@never_cache
@require_GET
def health(request):
    """Проверка работоспособности для Docker HEALTHCHECK, CI и мониторинга.

    Отвечает 200, если приложение запущено и база данных доступна,
    иначе 503. Авторизация не требуется, данные пользователей не выдаются.
    """
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        database = "ok"
    except Exception:  # noqa: BLE001 — любой сбой БД означает «не готов»
        database = "error"
    status = 200 if database == "ok" else 503
    return JsonResponse(
        {"status": "ok" if status == 200 else "error", "database": database, "version": settings.APP_VERSION},
        status=status,
    )
