from django.urls import path

from . import views

urlpatterns = [
    path("", views.gallery, name="gallery"),
    path("upload/", views.photo_upload, name="upload_photo"),
    path("health/", views.health, name="health"),
    path("<int:pk>/", views.photo_detail, name="photo_detail"),
    path("<int:pk>/edit/", views.photo_edit, name="photo_edit"),
    path("<int:pk>/delete/", views.photo_delete, name="photo_delete"),
    path("<int:pk>/image/", views.photo_image, name="photo_image"),
]
