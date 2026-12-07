from django.conf import settings
from django.contrib import admin
from django.urls import include, path

from core.views import health

admin.site.site_header = settings.BRAND["name"]
admin.site.site_title = settings.BRAND["name"]
admin.site.index_title = "Administración"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("salud/", health, name="salud"),
    path("privacidad/", include("privacidad.urls")),
]
