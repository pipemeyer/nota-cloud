from django.contrib import admin

from . import avisos, permisos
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
    readonly_fields = ["estado", "nota", "usuario", "fecha"]

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Solicitud)
class SolicitudAdmin(admin.ModelAdmin):
    """Para ingresar solicitudes. Los cambios de estado se hacen desde la pantalla
    de detalle, que valida las transiciones y deja historial. Una solicitud
    respondida queda solo de lectura, también para superusuarios."""

    list_display = ["folio", "derecho", "estado", "fecha_ingreso", "fecha_limite"]
    list_filter = ["derecho", "estado"]
    readonly_fields = [
        "folio", "estado", "fecha_limite", "prorrogada", "motivo_prorroga",
        "fecha_respuesta", "respuesta",
    ]
    filter_horizontal = ["datos"]
    inlines = [EventoInline]

    def get_object(self, request, object_id, from_field=None):
        # Al guardar, toma la fila antes de leerla (el admin ya abrió la
        # transacción): así no pisa una respuesta que llegó mientras se editaba.
        if request.method == "POST":
            self.model.objects.select_for_update().filter(pk=object_id).first()
        return super().get_object(request, object_id, from_field)

    def has_change_permission(self, request, obj=None):
        if obj is not None and not obj.esta_abierta:
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if obj is not None and not obj.esta_abierta:
            return False
        return super().has_delete_permission(request, obj)

    def save_model(self, request, obj, form, change):
        obj.save(usuario=request.user)
        if change and form.changed_data:
            campos = ", ".join(str(form.fields[c].label).lower() for c in form.changed_data)
            EventoSolicitud.objects.create(
                solicitud=obj, estado=obj.estado, usuario=request.user,
                nota=f"Datos corregidos: {campos}.",
            )

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        if not change:
            avisos.solicitud_nueva(form.instance, request.user)


@admin.register(Feriado)
class FeriadoAdmin(admin.ModelAdmin):
    list_display = ["fecha", "nombre"]
