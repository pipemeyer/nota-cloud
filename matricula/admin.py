"""Solo la configuración. Los registros de estudiantes no van en el admin, porque
ahí no se aplica el límite por colegio ni queda el historial de gestiones."""

from django.contrib import admin

from .models import Carga, Colegio, Curso, Descarga, Etapa


@admin.register(Colegio)
class ColegioAdmin(admin.ModelAdmin):
    list_display = ["nombre", "rbd"]
    filter_horizontal = ["usuarios"]


@admin.register(Curso)
class CursoAdmin(admin.ModelAdmin):
    list_display = ["nombre", "anio", "colegio"]
    list_filter = ["colegio", "anio"]
    fields = ["colegio", "anio", "nivel", "letra", "cupo", "matricula_total"]


@admin.register(Etapa)
class EtapaAdmin(admin.ModelAdmin):
    list_display = ["nombre", "anio", "desde", "hasta", "paso", "oficial"]
    list_filter = ["anio"]


@admin.register(Descarga, Carga)
class MovimientoAdmin(admin.ModelAdmin):
    list_display = ["fecha", "usuario", "anio", "colegios", "personas"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
