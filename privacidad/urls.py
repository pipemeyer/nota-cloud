from django.urls import path

from . import views

app_name = "privacidad"

urlpatterns = [
    path("inventario/", views.inventario_lista, name="inventario"),
    path("inventario/<int:pk>/", views.dato_detalle, name="dato_detalle"),
    path("solicitudes/", views.solicitudes_lista, name="solicitudes"),
    path("solicitudes/<int:pk>/", views.solicitud_detalle, name="solicitud_detalle"),
    path("permisos/", views.matriz_permisos, name="matriz_permisos"),
]
