import os
import uuid

from django.conf import settings
from django.db import models


def photo_upload_path(instance, filename):
    """Безопасное имя файла: не используем имя, присланное пользователем.

    Имя генерируется случайно (uuid4), расширение проверяется по списку
    допустимых, файл хранится в подкаталоге по ID владельца:
    photos/<owner_id>/<uuid>.<ext>
    """
    extension = os.path.splitext(filename)[1].lower()
    if extension not in settings.IMAGE_ALLOWED_EXTENSIONS:
        extension = ".jpg"
    return "photos/%s/%s%s" % (instance.owner_id, uuid.uuid4().hex, extension)


class Photo(models.Model):
    title = models.CharField("название", max_length=200)
    description = models.TextField("описание", max_length=1000, blank=True)
    image = models.ImageField("изображение", upload_to=photo_upload_path)
    # Размер файла в байтах: сохраняется при загрузке, чтобы считать
    # статистику галереи запросом к БД, не обращаясь к диску.
    file_size = models.PositiveBigIntegerField("размер файла, байт", default=0)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="photos",
        verbose_name="владелец",
    )
    created_at = models.DateTimeField("дата загрузки", auto_now_add=True)

    class Meta:
        verbose_name = "Фотография"
        verbose_name_plural = "Фотографии"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self.image and not self.file_size:
            try:
                self.file_size = self.image.size
            except (OSError, ValueError):
                self.file_size = 0
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        """Удаляет вместе с записью и сам файл изображения."""
        storage, name = self.image.storage, self.image.name
        result = super().delete(*args, **kwargs)
        if name:
            storage.delete(name)
        return result
