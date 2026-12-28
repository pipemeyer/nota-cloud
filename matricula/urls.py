from django.urls import path

from . import views

app_name = "matricula"

urlpatterns = [
    path("", views.resumen, name="resumen"),
    path("trabajo/", views.trabajo, name="trabajo"),
    path("reporte/", views.reporte, name="reporte"),
    path("reporte/excel/", views.reporte_descargar, name="reporte_descargar"),
    path("tablas/", views.tablas, name="tablas"),
    path("registros/", views.registros_lista, name="registros"),
    path("registros/nuevo/", views.registro_nuevo, name="registro_nuevo"),
    path("registros/cargar/", views.nomina_cargar, name="nomina"),
    path("registros/cargar/ejemplo/", views.nomina_ejemplo, name="nomina_ejemplo"),
    path("registros/<int:pk>/", views.registro_detalle, name="registro_detalle"),
    path("registros/<int:pk>/editar/", views.registro_editar, name="registro_editar"),
    path("cursos/<int:pk>/vacantes/", views.vacantes, name="vacantes"),
    path("planilla/", views.descargar, name="descargar"),
]
