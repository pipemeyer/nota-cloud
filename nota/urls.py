from django.contrib import admin
from django.urls import include, path

from core.views import health

urlpatterns = [
    path("admin/", admin.site.urls),
    path("salud/", health, name="salud"),
    path("privacidad/", include("privacidad.urls")),
]
