"""Quién ve y hace qué en Matrícula. Hay dos capas:

1. **Qué puede hacer** (permisos del grupo): ver, ingresar, gestionar, resolver, exportar.
2. **De qué colegios** (`Colegio.usuarios`): cada persona ve solo los suyos, salvo
   que tenga `ver_todos_los_colegios`.

Los grupos por defecto siguen la propuesta de pantallas del cliente y están por validar.
"""

from django.contrib.auth.models import Group, Permission
from django.db import transaction

APP = "matricula"

VER = f"{APP}.view_registro"
INGRESAR = f"{APP}.add_registro"
EDITAR = f"{APP}.change_registro"
GESTIONAR = f"{APP}.gestionar_registro"
RESOLVER = f"{APP}.resolver_registro"
EXPORTAR = f"{APP}.exportar_registro"
VER_TODOS = f"{APP}.ver_todos_los_colegios"

ROLES_POR_DEFECTO = {
    # Un solo grupo: falta que el cliente confirme si admisión y matrícula van separadas.
    "Encargado de admisión y matrícula": [
        "view_registro", "add_registro", "change_registro", "gestionar_registro", "exportar_registro",
    ],
    "Dirección de colegio": [
        "view_registro", "add_registro", "change_registro", "gestionar_registro", "resolver_registro",
        "exportar_registro",
    ],
    # Gestiona porque recibe la cartera de los colegios durante el verano.
    "Matrícula nivel central": [
        "view_registro", "gestionar_registro", "exportar_registro", "ver_todos_los_colegios",
    ],
}


@transaction.atomic  # si falta un permiso, no queda un grupo a medio crear
def asegurar_roles():
    """Crea los grupos que falten. Uno que ya existe no se toca."""
    for nombre, codenames in ROLES_POR_DEFECTO.items():
        grupo, creado = Group.objects.get_or_create(name=nombre)
        if creado:
            permisos = Permission.objects.filter(content_type__app_label=APP, codename__in=codenames)
            if permisos.count() != len(codenames):
                raise RuntimeError(f"Permisos inexistentes en {nombre}. ¿Faltan migraciones?")
            grupo.permissions.set(permisos)


def colegios_visibles(user):
    from .models import Colegio

    if not user.has_perm(VER):
        return Colegio.objects.none()
    if user.has_perm(VER_TODOS):
        return Colegio.objects.all()
    return Colegio.objects.filter(usuarios=user)


def cursos_visibles(user):
    from .models import Curso

    return Curso.objects.filter(colegio__in=colegios_visibles(user)).select_related("colegio")


def registros_visibles(user):
    from .models import Registro

    return Registro.objects.filter(curso__colegio__in=colegios_visibles(user)).select_related("curso__colegio")
