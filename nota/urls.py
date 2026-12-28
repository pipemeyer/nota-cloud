from django.conf import settings
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from core.views import health, inicio, segundo_factor

admin.site.site_header = settings.BRAND["name"]
admin.site.site_title = settings.BRAND["name"]
admin.site.index_title = "Administración"

urlpatterns = [
    path("", inicio, name="inicio"),
    path("cuenta/ingresar/", auth_views.LoginView.as_view(template_name="core/ingresar.html"), name="ingresar"),
    path("cuenta/segundo-factor/", segundo_factor, name="segundo_factor"),
    path("cuenta/salir/", auth_views.LogoutView.as_view(), name="salir"),
    path("admin/", admin.site.urls),
    path("salud/", health, name="salud"),
    path("avisos/", include("avisos.urls")),
    path("privacidad/", include("privacidad.urls")),
    path("matricula/", include("matricula.urls")),
]
