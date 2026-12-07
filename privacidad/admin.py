from django.contrib import admin

from . import permisos
from .models import DatoPersonal, EventoSolicitud, Feriado, Rol, Sistema, Solicitud


@admin.register(Sistema)
class SistemaAdmin(admin.ModelAdmin):
    list_display = ["nombre", "tipo", "area_responsable"]
    list_filter = ["tipo"]


@admin.register(Rol)
class RolAdmin(admin.ModelAdmin):
    list_display = ["nombre", "personas"]
    filter_horizontal = ["usuarios"]

    @admin.display(description="personas que lo ejercen")
    def personas(self, obj):
        return obj.usuarios.count()


@admin.register(DatoPersonal)
class DatoPersonalAdmin(admin.ModelAdmin):
    list_display = ["nombre", "titular", "sistema", "es_sensible", "nivel_acceso", "permite_ia"]
    list_filter = ["titular", "sistema", "es_sensible", "nivel_acceso"]
    search_fields = ["nombre", "finalidad"]
    filter_horizontal = ["roles_con_acceso"]

    def get_queryset(self, request):
        return permisos.filtrar_restringidos(request.user, super().get_queryset(request))


class EventoInline(admin.TabularInline):
    model = EventoSolicitud
    extra = 0
    can_delete = False
    readonly_fields = ["estado", "nota", "fecha"]

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Solicitud)
class SolicitudAdmin(admin.ModelAdmin):
    """Para ingresar solicitudes. Los cambios de estado se hacen desde la pantalla
    de detalle, que valida las transiciones y deja historial."""

    list_display = ["folio", "derecho", "estado", "fecha_ingreso", "fecha_limite"]
    list_filter = ["derecho", "estado"]
    readonly_fields = ["folio", "estado", "fecha_limite", "prorrogada", "fecha_respuesta"]
    filter_horizontal = ["datos"]
    inlines = [EventoInline]


@admin.register(Feriado)
class FeriadoAdmin(admin.ModelAdmin):
    list_display = ["fecha", "nombre"]
