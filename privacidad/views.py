from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from . import permisos
from .forms import CambioEstadoForm
from .models import DatoPersonal, Sistema, Solicitud


def requiere(perm):
    """Exige sesión (redirige al login) y el permiso (403 si no lo tiene)."""
    def decorador(vista):
        return login_required(permission_required(perm, raise_exception=True)(vista))
    return decorador


@requiere(permisos.VER_INVENTARIO)
def inventario_lista(request):
    visibles = permisos.datos_visibles(request.user)
    datos = visibles.select_related("sistema").prefetch_related("roles_con_acceso")
    filtros = {
        "titular": request.GET.get("titular", ""),
        "sistema": request.GET.get("sistema", ""),
        "sensible": request.GET.get("sensible", ""),
        "q": request.GET.get("q", "").strip(),
    }
    if filtros["titular"]:
        datos = datos.filter(titular=filtros["titular"])
    if filtros["sistema"]:
        datos = datos.filter(sistema_id=filtros["sistema"])
    if filtros["sensible"] == "1":
        datos = datos.filter(es_sensible=True)
    if filtros["q"]:
        datos = datos.filter(Q(nombre__icontains=filtros["q"]) | Q(finalidad__icontains=filtros["q"]))

    total = visibles.aggregate(
        total=Count("pk"),
        sensibles=Count("pk", filter=Q(es_sensible=True)),
        reservados=Count("pk", filter=Q(nivel_acceso=DatoPersonal.NivelAcceso.RESERVADO)),
    )
    total["ocultos"] = DatoPersonal.objects.count() - total["total"]
    return render(request, "privacidad/inventario_lista.html", {
        "datos": datos,
        "filtros": filtros,
        "resumen": total,
        "titulares": DatoPersonal.Titular.choices,
        "sistemas": Sistema.objects.all(),
    })


@requiere(permisos.VER_INVENTARIO)
def dato_detalle(request, pk):
    # Un dato restringido que el usuario no puede ver responde 404, no 403,
    # para no confirmar que existe.
    dato = get_object_or_404(
        permisos.datos_visibles(request.user).select_related("sistema").prefetch_related("roles_con_acceso"),
        pk=pk,
    )
    puede_ver_solicitudes = request.user.has_perm(permisos.VER_SOLICITUDES)
    return render(request, "privacidad/dato_detalle.html", {
        "dato": dato,
        "solicitudes": dato.solicitudes.all() if puede_ver_solicitudes else None,
    })


@requiere(permisos.VER_SOLICITUDES)
def solicitudes_lista(request):
    solicitudes = Solicitud.objects.all()
    filtros = {
        "estado": request.GET.get("estado", "abiertas"),
        "derecho": request.GET.get("derecho", ""),
    }
    if filtros["estado"] == "abiertas":
        solicitudes = solicitudes.filter(estado__in=Solicitud.ESTADOS_ABIERTOS)
    elif filtros["estado"] == "cerradas":
        solicitudes = solicitudes.filter(estado__in=Solicitud.ESTADOS_CERRADOS)
    if filtros["derecho"]:
        solicitudes = solicitudes.filter(derecho=filtros["derecho"])

    abiertas = list(Solicitud.objects.filter(estado__in=Solicitud.ESTADOS_ABIERTOS))
    semaforos = [s.semaforo() for s in abiertas]
    return render(request, "privacidad/solicitudes_lista.html", {
        "solicitudes": solicitudes,
        "filtros": filtros,
        "derechos": Solicitud.Derecho.choices,
        "resumen": {
            "abiertas": len(abiertas),
            "vencidas": semaforos.count("vencida"),
            "por_vencer": semaforos.count("por_vencer"),
        },
    })


@requiere(permisos.VER_SOLICITUDES)
def solicitud_detalle(request, pk):
    solicitud = get_object_or_404(Solicitud, pk=pk)
    puede_gestionar = permisos.puede_gestionar(request.user, solicitud)
    if request.method == "POST" and not puede_gestionar:
        raise PermissionDenied
    form = None
    if solicitud.esta_abierta and puede_gestionar:
        form = CambioEstadoForm(request.POST or None, solicitud=solicitud)
        if request.method == "POST" and form.is_valid():
            try:
                solicitud.cambiar_estado(
                    form.cleaned_data["estado"], form.cleaned_data["nota"], usuario=request.user,
                )
            except ValidationError as error:
                form.add_error(None, error)
            else:
                messages.success(request, f"Solicitud {solicitud.folio}: {solicitud.get_estado_display()}.")
                return redirect(solicitud)
    involucrados = solicitud.datos.all()
    datos = permisos.datos_visibles(request.user, involucrados).select_related("sistema")
    return render(request, "privacidad/solicitud_detalle.html", {
        "solicitud": solicitud,
        "datos": datos,
        "datos_ocultos": involucrados.count() - datos.count(),
        "eventos": solicitud.eventos.select_related("usuario"),
        "form": form,
        "puede_gestionar": puede_gestionar,
    })


@login_required
def matriz_permisos(request):
    """Muestra qué puede hacer cada grupo. No muestra personas ni datos."""
    grupos = list(
        Group.objects.filter(permissions__content_type__app_label=permisos.APP)
        .distinct().order_by("name").prefetch_related("permissions__content_type")
        .annotate(personas=Count("user", distinct=True))
    )
    descripciones = {n: d for n, (d, _) in permisos.ROLES_POR_DEFECTO.items()}
    for g in grupos:
        g.descripcion = descripciones.get(g.name, "Grupo configurado en esta instalación.")
    tiene = {
        g.pk: {f"{p.content_type.app_label}.{p.codename}" for p in g.permissions.all()}
        for g in grupos
    }
    filas = [
        (etiqueta, [perm in tiene[g.pk] for g in grupos])
        for perm, etiqueta in permisos.CAPACIDADES
    ]
    return render(request, "privacidad/matriz_permisos.html", {
        "grupos": grupos,
        "filas": filas,
    })
