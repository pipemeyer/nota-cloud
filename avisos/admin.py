from django.contrib import admin

from .models import Aviso


@admin.register(Aviso)
class AvisoAdmin(admin.ModelAdmin):
    """Para revisar qué se avisó y qué correos fallaron. Borrar se permite porque,
    si no, el admin tampoco dejaría borrar una cuenta que tenga avisos."""

    list_display = ["titulo", "usuario", "creado", "leido", "correo"]
    list_filter = ["correo"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
