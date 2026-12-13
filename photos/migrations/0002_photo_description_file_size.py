from django.db import migrations, models


def fill_file_sizes(apps, schema_editor):
    """Заполняет размер для фотографий, загруженных до этой миграции."""
    Photo = apps.get_model("photos", "Photo")
    for photo in Photo.objects.filter(file_size=0).iterator():
        try:
            photo.file_size = photo.image.size
        except (OSError, ValueError):
            continue
        photo.save(update_fields=["file_size"])


class Migration(migrations.Migration):

    dependencies = [
        ("photos", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="photo",
            name="description",
            field=models.TextField(blank=True, max_length=1000, verbose_name="описание"),
        ),
        migrations.AddField(
            model_name="photo",
            name="file_size",
            field=models.PositiveBigIntegerField(default=0, verbose_name="размер файла, байт"),
        ),
        migrations.RunPython(fill_file_sizes, migrations.RunPython.noop),
    ]
