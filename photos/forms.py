import os

from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError


def validate_image_content(image_file):
    """Проверяет содержимое файла (а не только расширение) через Pillow."""
    image_file.file.seek(0)
    try:
        with Image.open(image_file.file) as image:
            if image.format not in settings.IMAGE_ALLOWED_FORMATS:
                raise ValidationError("Допустимые форматы: JPEG, PNG, WebP.")
            # verify() проверяет, что файл действительно является
            # корректным изображением выбранного формата.
            image.verify()
    except (UnidentifiedImageError, OSError):
        raise ValidationError("Файл не является корректным изображением.") from None
    finally:
        # Сбрасываем указатель, чтобы файл сохранился как есть.
        image_file.file.seek(0)


class PhotoUploadForm(forms.Form):
    title = forms.CharField(
        label="Название фотографии",
        max_length=200,
        widget=forms.TextInput(attrs={"placeholder": "Введите название фотографии"}),
    )
    description = forms.CharField(
        label="Описание (необязательно)",
        max_length=1000,
        required=False,
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "Где и когда сделан снимок"}),
    )
    image = forms.FileField(
        label="Файл изображения",
        widget=forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
    )

    def clean_title(self):
        title = self.cleaned_data.get("title")
        return title.strip() if title else title

    def clean_description(self):
        return (self.cleaned_data.get("description") or "").strip()

    def clean_image(self):
        image_file = self.cleaned_data.get("image")
        if not image_file:
            return image_file

        max_size = settings.MAX_UPLOAD_SIZE
        if image_file.size and image_file.size > max_size:
            raise ValidationError("Размер файла превышает допустимый лимит.")

        # Расширение - только предварительная проверка,
        # настоящая проверка содержимого - в validate_image_content().
        extension = os.path.splitext(image_file.name)[1].lower()
        if extension not in settings.IMAGE_ALLOWED_EXTENSIONS:
            raise ValidationError("Допустимые форматы: JPEG, PNG, WebP.")

        validate_image_content(image_file)
        return image_file


class PhotoEditForm(forms.Form):
    """Изменение названия и описания уже загруженной фотографии (файл не меняется)."""

    title = forms.CharField(label="Название фотографии", max_length=200)
    description = forms.CharField(
        label="Описание",
        max_length=1000,
        required=False,
        widget=forms.Textarea(attrs={"rows": 4, "placeholder": "Где и когда сделан снимок"}),
    )

    def clean_title(self):
        title = (self.cleaned_data.get("title") or "").strip()
        if not title:
            raise ValidationError("Название не может быть пустым.")
        return title

    def clean_description(self):
        return (self.cleaned_data.get("description") or "").strip()


class GallerySearchForm(forms.Form):
    """Поиск по названию и описанию и порядок сортировки (GET-параметры)."""

    SORT_CHOICES = [
        ("new", "Сначала новые"),
        ("old", "Сначала старые"),
        ("title", "По названию (А–Я)"),
        ("size", "Сначала большие"),
    ]
    ORDERING = {
        "new": ["-created_at"],
        "old": ["created_at"],
        "title": ["title", "-created_at"],
        "size": ["-file_size", "-created_at"],
    }

    q = forms.CharField(
        label="Поиск по названию",
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={"type": "search", "placeholder": "Например, море"}),
    )
    sort = forms.ChoiceField(label="Сортировка", choices=SORT_CHOICES, required=False)

    def ordering(self):
        sort = self.cleaned_data.get("sort") if self.is_valid() else None
        return self.ORDERING.get(sort or "new", self.ORDERING["new"])

    def query(self):
        return (self.cleaned_data.get("q") or "").strip() if self.is_valid() else ""
