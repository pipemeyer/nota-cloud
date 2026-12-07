from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CambioEstadoForm
from .models import DatoPersonal, Sistema, Solicitud


@login_required
def inventario_lista(request):
    datos = DatoPersonal.objects.select_related("sistema").prefetch_related("roles_con_acceso")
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

    total = DatoPersonal.objects.aggregate(
        total=Count("pk"),
        sensibles=Count("pk", filter=Q(es_sensible=True)),
        reservados=Count("pk", filter=Q(nivel_acceso=DatoPersonal.NivelAcceso.RESERVADO)),
    )
    return render(request, "privacidad/inventario_lista.html", {
        "datos": datos,
        "filtros": filtros,
        "resumen": total,
        "titulares": DatoPersonal.Titular.choices,
        "sistemas": Sistema.objects.all(),
    })


@login_required
def dato_detalle(request, pk):
    dato = get_object_or_404(
        DatoPersonal.objects.select_related("sistema").prefetch_related("roles_con_acceso"), pk=pk
    )
    return render(request, "privacidad/dato_detalle.html", {
        "dato": dato,
        "solicitudes": dato.solicitudes.all(),
    })


@login_required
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


@login_required
def solicitud_detalle(request, pk):
    solicitud = get_object_or_404(Solicitud, pk=pk)
    form = None
    if solicitud.esta_abierta:
        form = CambioEstadoForm(request.POST or None, solicitud=solicitud)
        if request.method == "POST" and form.is_valid():
            try:
                solicitud.cambiar_estado(form.cleaned_data["estado"], form.cleaned_data["nota"])
            except ValidationError as error:
                form.add_error(None, error)
            else:
                messages.success(request, f"Solicitud {solicitud.folio}: {solicitud.get_estado_display()}.")
                return redirect(solicitud)
    return render(request, "privacidad/solicitud_detalle.html", {
        "solicitud": solicitud,
        "datos": solicitud.datos.select_related("sistema"),
        "eventos": solicitud.eventos.all(),
        "form": form,
    })
