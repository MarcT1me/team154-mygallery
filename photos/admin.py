from django.contrib import admin
from django.template.defaultfilters import filesizeformat

from .models import Photo


@admin.register(Photo)
class PhotoAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "owner", "size", "created_at")
    list_filter = ("created_at",)
    date_hierarchy = "created_at"
    search_fields = ("title", "description", "owner__username")
    readonly_fields = ("created_at", "file_size")

    @admin.display(description="размер", ordering="file_size")
    def size(self, obj):
        return filesizeformat(obj.file_size)
