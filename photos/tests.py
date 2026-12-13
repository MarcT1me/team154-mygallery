"""Автоматические тесты MyGallery (стандартный Django TestCase).

Минимальный набор проверок:
1. Неавторизованный пользователь не может открыть галерею.
2. Авторизованный пользователь может открыть галерею.
3. Пользователь может загрузить допустимую фотографию.
4. Фотография сохраняется с правильным владельцем.
5. Пользователь не видит фотографии другого пользователя.
6. Недопустимый формат файла отклоняется.
7. Слишком большой файл отклоняется.
8. Выход из системы завершает авторизованную сессию.

Доработки команды 154:
9. Поиск по названию и описанию, сортировка.
10. Страница фотографии и удаление с подтверждением (только владельцем).
11. Статистика галереи и размер файла.
12. Проверка работоспособности /health/.
13. Редактирование названия и описания фотографии (только владельцем).
"""
from io import BytesIO

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import Photo


def create_image_bytes(fmt="PNG"):
    """Создает содержимое небольшого реального изображения."""
    buffer = BytesIO()
    image = Image.new("RGB", (20, 20), color="white")
    image.save(buffer, format=fmt)
    return buffer.getvalue()


def create_uploaded_image(name="photo.png", fmt="PNG"):
    """Создает объект загруженного файла с реальным изображением."""
    content_types = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}
    return SimpleUploadedFile(name, create_image_bytes(fmt), content_type=content_types[fmt])


class PhotoAppTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="owner", password="pass12345")
        cls.other_user = User.objects.create_user(username="other", password="pass12345")

    def login_user(self):
        self.assertTrue(self.client.login(username="owner", password="pass12345"))

    def test_unauthenticated_user_cannot_open_gallery(self):
        response = self.client.get(reverse("gallery"))
        self.assertRedirects(response, reverse("login") + "?next=/")

    def test_authenticated_user_can_open_gallery(self):
        self.login_user()
        response = self.client.get(reverse("gallery"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Моя галерея")

    def test_user_can_upload_allowed_photo(self):
        self.login_user()
        file = create_uploaded_image("allowed.png", "PNG")
        response = self.client.post(
            reverse("upload_photo"), {"title": "Первое фото", "image": file}
        )
        self.assertRedirects(response, reverse("gallery"))
        self.assertTrue(Photo.objects.filter(title="Первое фото").exists())

    def test_photo_is_saved_with_correct_owner(self):
        self.login_user()
        file = create_uploaded_image("owned.png", "PNG")
        self.client.post(reverse("upload_photo"), {"title": "Своё фото", "image": file})
        photo = Photo.objects.get(title="Своё фото")
        self.assertEqual(photo.owner, self.user)
        self.assertNotEqual(photo.owner, self.other_user)

    def test_user_does_not_see_other_users_photos(self):
        self.login_user()
        other_photo = Photo.objects.create(
            title="Чужое фото", image=create_uploaded_image("other.png", "PNG"), owner=self.other_user
        )
        response = self.client.get(reverse("gallery"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Чужое фото")
        # Прямой доступ к чужому оригиналу по URL запрещен.
        image_response = self.client.get(reverse("photo_image", args=[other_photo.pk]))
        self.assertEqual(image_response.status_code, 404)

    def test_user_can_view_own_photo_image(self):
        self.login_user()
        photo = Photo.objects.create(
            title="Своё изображение", image=create_uploaded_image("own.png", "PNG"), owner=self.user
        )
        response = self.client.get(reverse("photo_image", args=[photo.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")

    def test_disallowed_extension_is_rejected(self):
        self.login_user()
        file = SimpleUploadedFile("photo.txt", create_image_bytes("PNG"), content_type="image/png")
        response = self.client.post(
            reverse("upload_photo"), {"title": "Неверное расширение", "image": file}
        )
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertFormError(form, "image", "Допустимые форматы: JPEG, PNG, WebP.")
        self.assertFalse(Photo.objects.filter(title="Неверное расширение").exists())

    def test_invalid_image_content_is_rejected(self):
        """Файл с расширением .jpg, но не являющийся изображением, отклоняется."""
        self.login_user()
        file = SimpleUploadedFile("fake.jpg", b"not a real image", content_type="image/jpeg")
        response = self.client.post(
            reverse("upload_photo"), {"title": "Неверное содержимое", "image": file}
        )
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertFormError(form, "image", "Файл не является корректным изображением.")
        self.assertFalse(Photo.objects.filter(title="Неверное содержимое").exists())

    @override_settings(MAX_UPLOAD_SIZE=1024)
    def test_too_large_file_is_rejected(self):
        self.login_user()
        file = SimpleUploadedFile("large.jpg", b"a" * 2048, content_type="image/jpeg")
        response = self.client.post(
            reverse("upload_photo"), {"title": "Слишком большой файл", "image": file}
        )
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertFormError(form, "image", "Размер файла превышает допустимый лимит.")
        self.assertFalse(Photo.objects.filter(title="Слишком большой файл").exists())

    def test_logout_ends_authenticated_session(self):
        self.login_user()
        self.assertEqual(self.client.get(reverse("gallery")).status_code, 200)
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("login"))
        response = self.client.get(reverse("gallery"))
        self.assertRedirects(response, reverse("login") + "?next=/")


class Team154FeatureTests(TestCase):
    """Поиск, сортировка, страница фото, удаление, статистика, /health/."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="owner", password="pass12345")
        cls.other_user = User.objects.create_user(username="other", password="pass12345")

    def setUp(self):
        self.assertTrue(self.client.login(username="owner", password="pass12345"))

    def make_photo(self, title, owner=None, description=""):
        return Photo.objects.create(
            title=title,
            description=description,
            image=create_uploaded_image("%s.png" % title.replace(" ", "_"), "PNG"),
            owner=owner or self.user,
        )

    def test_search_filters_by_title_and_description(self):
        self.make_photo("Sea sunset")
        self.make_photo("Mountains", description="trip to the sea in July")
        self.make_photo("City night")
        response = self.client.get(reverse("gallery"), {"q": "sea"})
        titles = [p.title for p in response.context["photos"]]
        self.assertCountEqual(titles, ["Sea sunset", "Mountains"])
        self.assertContains(response, "Найдено по запросу")

    def test_search_without_results_shows_hint(self):
        self.make_photo("Forest")
        response = self.client.get(reverse("gallery"), {"q": "desert"})
        self.assertEqual(len(response.context["photos"]), 0)
        self.assertContains(response, "ничего не нашлось")

    def test_search_does_not_leak_other_users_photos(self):
        self.make_photo("Shared word", owner=self.other_user)
        response = self.client.get(reverse("gallery"), {"q": "Shared"})
        self.assertEqual(len(response.context["photos"]), 0)

    def test_sort_by_title(self):
        for title in ("Charlie", "Alpha", "Bravo"):
            self.make_photo(title)
        response = self.client.get(reverse("gallery"), {"sort": "title"})
        self.assertEqual([p.title for p in response.context["photos"]], ["Alpha", "Bravo", "Charlie"])

    def test_unknown_sort_falls_back_to_newest(self):
        self.make_photo("Old")
        self.make_photo("New")
        response = self.client.get(reverse("gallery"), {"sort": "drop table"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["photos"][0].title, "New")

    def test_upload_saves_description_and_size(self):
        file = create_uploaded_image("described.png", "PNG")
        self.client.post(
            reverse("upload_photo"),
            {"title": "С описанием", "description": "  Барнаул, зима  ", "image": file},
        )
        photo = Photo.objects.get(title="С описанием")
        self.assertEqual(photo.description, "Барнаул, зима")
        self.assertGreater(photo.file_size, 0)

    def test_gallery_shows_stats(self):
        first = self.make_photo("One")
        second = self.make_photo("Two")
        self.make_photo("Foreign", owner=self.other_user)
        response = self.client.get(reverse("gallery"))
        stats = response.context["stats"]
        self.assertEqual(stats["count"], 2)
        self.assertEqual(stats["total_size"], first.file_size + second.file_size)

    def test_owner_can_open_photo_detail(self):
        photo = self.make_photo("Detail", description="Описание снимка")
        response = self.client.get(reverse("photo_detail", args=[photo.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Описание снимка")
        self.assertContains(response, "20 × 20")

    def test_other_users_photo_detail_is_404(self):
        photo = self.make_photo("Private", owner=self.other_user)
        self.assertEqual(self.client.get(reverse("photo_detail", args=[photo.pk])).status_code, 404)

    def test_delete_get_shows_confirmation_and_keeps_photo(self):
        photo = self.make_photo("Keep me")
        response = self.client.get(reverse("photo_delete", args=[photo.pk]))
        self.assertContains(response, "Удалить фотографию")
        self.assertTrue(Photo.objects.filter(pk=photo.pk).exists())

    def test_delete_post_removes_record_and_file(self):
        photo = self.make_photo("Remove me")
        storage, name = photo.image.storage, photo.image.name
        self.assertTrue(storage.exists(name))
        response = self.client.post(reverse("photo_delete", args=[photo.pk]))
        self.assertRedirects(response, reverse("gallery"))
        self.assertFalse(Photo.objects.filter(pk=photo.pk).exists())
        self.assertFalse(storage.exists(name))

    def test_user_cannot_delete_other_users_photo(self):
        photo = self.make_photo("Not yours", owner=self.other_user)
        response = self.client.post(reverse("photo_delete", args=[photo.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Photo.objects.filter(pk=photo.pk).exists())

    def test_health_is_public_and_reports_database(self):
        self.client.logout()
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
        self.assertEqual(response.json()["database"], "ok")
        self.assertIn("version", response.json())

    def test_env_banner_only_on_test_server(self):
        response = self.client.get(reverse("gallery"))
        self.assertNotContains(response, "env-banner")
        with self.settings(ENV_LABEL="Тестовый сервер"):
            response = self.client.get(reverse("gallery"))
        self.assertContains(response, "Тестовый сервер")


class PhotoEditTests(TestCase):
    """Редактирование названия и описания фотографии (доработка Шестакова Т.)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="owner", password="pass12345")
        cls.other_user = User.objects.create_user(username="other", password="pass12345")

    def setUp(self):
        self.photo = Photo.objects.create(
            title="Старое название",
            description="Старое описание",
            image=create_uploaded_image("edit.png", "PNG"),
            owner=self.user,
        )
        self.url = reverse("photo_edit", args=[self.photo.pk])

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse("login") + "?next=" + self.url)

    def test_edit_form_shows_current_values(self):
        self.client.login(username="owner", password="pass12345")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Старое название")
        self.assertContains(response, "Старое описание")

    def test_owner_can_change_title_and_description(self):
        self.client.login(username="owner", password="pass12345")
        image_name = self.photo.image.name
        response = self.client.post(self.url, {"title": "  Новое название ", "description": "Новое описание"})
        self.assertRedirects(response, reverse("photo_detail", args=[self.photo.pk]))
        self.photo.refresh_from_db()
        self.assertEqual(self.photo.title, "Новое название")
        self.assertEqual(self.photo.description, "Новое описание")
        # Файл изображения при редактировании не меняется.
        self.assertEqual(self.photo.image.name, image_name)

    def test_empty_title_is_rejected(self):
        self.client.login(username="owner", password="pass12345")
        response = self.client.post(self.url, {"title": "   ", "description": ""})
        self.assertEqual(response.status_code, 200)
        self.photo.refresh_from_db()
        self.assertEqual(self.photo.title, "Старое название")

    def test_other_user_cannot_edit_photo(self):
        self.client.login(username="other", password="pass12345")
        self.assertEqual(self.client.get(self.url).status_code, 404)
        response = self.client.post(self.url, {"title": "Взлом", "description": ""})
        self.assertEqual(response.status_code, 404)
        self.photo.refresh_from_db()
        self.assertEqual(self.photo.title, "Старое название")

    def test_detail_page_has_edit_link(self):
        self.client.login(username="owner", password="pass12345")
        response = self.client.get(reverse("photo_detail", args=[self.photo.pk]))
        self.assertContains(response, self.url)
