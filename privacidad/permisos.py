"""Matriz de permisos por rol del módulo de privacidad.

Los roles de acceso son grupos de Django: se crean con valores por defecto
(`python manage.py crear_roles`) y después se ajustan en el admin, en
«Autenticación y autorización › Grupos», sin tocar código.

Hay dos capas:

1. **Qué puede hacer cada usuario** (permisos del grupo): ver el inventario,
   ver solicitudes, gestionarlas, administrar el inventario.
2. **Qué datos restringidos ve** (por dato). Un dato es restringido si es
   sensible o es un caso reservado. Lo ve quien tiene el permiso
   `ver_restringidos` o quien ejerce alguno de los roles del inventario
   listados en «quién lo ve» de ese dato (campo `Rol.usuarios`).

Los roles por defecto son supuestos para validar con el cliente: ver
privacidad/PERMISOS.md.
"""

from django.contrib.auth.models import Group, Permission
from django.db.models import Q

APP = "privacidad"

VER_INVENTARIO = f"{APP}.view_datopersonal"
VER_RESTRINGIDOS = f"{APP}.ver_restringidos"
VER_SOLICITUDES = f"{APP}.view_solicitud"
GESTIONAR_SOLICITUDES = f"{APP}.gestionar_solicitud"
ADMINISTRAR_SOLICITUDES = f"{APP}.change_solicitud"

# Capacidades que se muestran en la pantalla de la matriz, en orden.
CAPACIDADES = [
    (VER_INVENTARIO, "Ver el inventario (datos comunes)"),
    (VER_RESTRINGIDOS, "Ver todos los datos sensibles y casos reservados"),
    (f"{APP}.change_datopersonal", "Editar el inventario"),
    (f"{APP}.change_sistema", "Editar sistemas"),
    (f"{APP}.change_rol", "Editar roles del inventario y quién los ejerce"),
    (f"{APP}.change_feriado", "Editar feriados"),
    (VER_SOLICITUDES, "Ver solicitudes de derechos"),
    (f"{APP}.add_solicitud", "Ingresar solicitudes"),
    (GESTIONAR_SOLICITUDES, "Cambiar estado, prorrogar y responder solicitudes"),
]


def _crud(modelo, *acciones):
    return [f"{accion}_{modelo}" for accion in acciones]


# Matriz por defecto: nombre del grupo -> (descripción, codenames de privacidad).
# Supuestos a validar: ver privacidad/PERMISOS.md.
ROLES_POR_DEFECTO = {
    "Encargado de datos": (
        "Administra el inventario y las solicitudes. Ve todos los datos restringidos.",
        [
            *_crud("datopersonal", "view", "add", "change", "delete"),
            "ver_restringidos",
            *_crud("sistema", "view", "add", "change", "delete"),
            *_crud("rol", "view", "add", "change", "delete"),
            *_crud("feriado", "view", "add", "change", "delete"),
            *_crud("solicitud", "view", "add", "change"),
            "gestionar_solicitud",
            "view_eventosolicitud",
        ],
    ),
    "Revisor de solicitudes": (
        "Tramita solicitudes de derechos. Ve datos restringidos solo si ejerce un rol con acceso a ellos.",
        [
            "view_datopersonal", "view_sistema", "view_rol",
            "view_solicitud", "gestionar_solicitud", "view_eventosolicitud",
        ],
    ),
    "Consulta": (
        "Solo lectura de inventario y solicitudes. Ve datos restringidos solo si ejerce un rol con acceso a ellos.",
        ["view_datopersonal", "view_sistema", "view_rol", "view_solicitud", "view_eventosolicitud"],
    ),
}


def asegurar_roles(restablecer: bool = False) -> dict[str, str]:
    """Crea los grupos por defecto. Un grupo existente no se toca, salvo que se
    pida restablecer: ahí sus permisos de privacidad vuelven a los por defecto
    (los permisos de otras apps que tenga se conservan)."""
    resultado = {}
    for nombre, (_descripcion, codenames) in ROLES_POR_DEFECTO.items():
        grupo, creado = Group.objects.get_or_create(name=nombre)
        if not creado and not restablecer:
            resultado[nombre] = "sin cambios"
            continue
        permisos = list(Permission.objects.filter(content_type__app_label=APP, codename__in=codenames))
        faltantes = set(codenames) - {p.codename for p in permisos}
        if faltantes:
            raise RuntimeError(f"Permisos inexistentes en {nombre}: {sorted(faltantes)}. ¿Faltan migraciones?")
        otros = grupo.permissions.exclude(content_type__app_label=APP)
        grupo.permissions.set([*otros, *permisos])
        resultado[nombre] = "creado" if creado else "restablecido"
    return resultado


# --- Visibilidad de datos restringidos -----------------------------------

def q_restringido():
    from .models import DatoPersonal

    return Q(es_sensible=True) | Q(nivel_acceso=DatoPersonal.NivelAcceso.RESERVADO)


def datos_visibles(user, queryset=None):
    """Filtra un queryset de DatoPersonal a lo que el usuario puede ver."""
    from .models import DatoPersonal

    queryset = DatoPersonal.objects.all() if queryset is None else queryset
    if not user.is_authenticated or not user.has_perm(VER_INVENTARIO):
        return queryset.none()
    return filtrar_restringidos(user, queryset)


def filtrar_restringidos(user, queryset):
    """Quita los datos restringidos que el usuario no puede ver (sin mirar
    si puede ver el inventario; lo usa también el admin)."""
    from .models import DatoPersonal

    if user.has_perm(VER_RESTRINGIDOS):
        return queryset
    visibles_por_rol = DatoPersonal.objects.filter(roles_con_acceso__usuarios=user).values("pk")
    return queryset.filter(~q_restringido() | Q(pk__in=visibles_por_rol))


def puede_ver_dato(user, dato) -> bool:
    if not user.is_authenticated or not user.has_perm(VER_INVENTARIO):
        return False
    if not dato.es_restringido or user.has_perm(VER_RESTRINGIDOS):
        return True
    return dato.roles_con_acceso.filter(usuarios=user).exists()


def puede_gestionar(user, solicitud) -> bool:
    """Gestionar exige el permiso y poder ver todos los datos involucrados:
    quien no ve un dato reservado no puede responder sobre él."""
    if not user.has_perm(GESTIONAR_SOLICITUDES):
        return False
    involucrados = solicitud.datos.all()
    if not involucrados.exists() or user.has_perm(VER_RESTRINGIDOS):
        return True
    from .models import DatoPersonal

    visibles = datos_visibles(user, DatoPersonal.objects.filter(pk__in=involucrados.values("pk")))
    return visibles.count() == involucrados.count()
