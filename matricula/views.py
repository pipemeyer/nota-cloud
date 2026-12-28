from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, F, Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import permisos, planilla
from .forms import GestionForm, RegistroForm, VacantesForm
from .models import Colegio, Curso, Descarga, Etapa, Nivel, Registro

# Situaciones del listado: las nóminas que pide el nivel central y las demás.
SITUACIONES = {
    "renovar": ("Antiguos sin renovar", Registro.q_por_renovar()),
    "sae": ("SAE sin formalizar", Registro.q_sae_pendiente()),
    "direccion": ("Derivados a Dirección", Registro.q_derivado()),
    "captacion": ("Interesados en captación", Registro.q_captacion()),
    "listos": ("Matriculados y renovados", Q(estado__in=Registro.ESTADOS_LOGRADOS)),
    "no_siguen": ("No siguen", Q(estado__in=Registro.ESTADOS_PERDIDOS)),
}


def requiere(*perms):
    """Exige sesión (redirige al login) y los permisos (403 si falta alguno)."""
    def decorador(vista):
        return login_required(permission_required(perms, raise_exception=True)(vista))
    return decorador


def _entero(texto):
    return int(texto) if texto and texto.isascii() and texto.isdigit() and len(texto) < 10 else None


def _alcance(request, parametros):
    """Colegio y año elegidos, siempre dentro de lo que la persona puede ver."""
    colegios = permisos.colegios_visibles(request.user)
    colegio = colegios.filter(pk=_entero(parametros.get("colegio"))).first()
    cursos = permisos.cursos_visibles(request.user)
    registros = permisos.registros_visibles(request.user)
    if colegio:
        cursos, registros = cursos.filter(colegio=colegio), registros.filter(curso__colegio=colegio)
    anios = list(
        permisos.cursos_visibles(request.user).order_by("-anio").values_list("anio", flat=True).distinct()
    )
    anio = _entero(parametros.get("anio"))
    if anio not in anios:
        anio = anios[0] if anios else timezone.localdate().year
    return {
        "colegios": colegios, "colegio": colegio, "anios": anios, "anio": anio,
        "cursos": cursos.filter(anio=anio), "registros": registros.filter(curso__anio=anio),
        "registros_todos": registros, "cursos_todos": cursos,
    }


def _barras(filas):
    """Agrega a cada (nombre, cantidad) su largo y su porcentaje, de mayor a menor."""
    filas = sorted((f for f in filas if f[1]), key=lambda f: -f[1])
    total = sum(n for _, n in filas)
    return [
        {"nombre": nombre, "n": n, "ancho": round(n / filas[0][1] * 85), "porcentaje": round(n / total * 100)}
        for nombre, n in filas
    ]


def _salidas_por_anio(registros):
    filas = list(
        registros.filter(Registro.q_salida()).values("curso__anio").annotate(
            no_renovaron=Count("pk", filter=Q(estado=Registro.Estado.NO_CONTINUA)),
            retiros=Count("pk", filter=Q(estado=Registro.Estado.RETIRADO)),
            total=Count("pk"),
        ).order_by("curso__anio")
    )
    mayor = max((f["total"] for f in filas), default=1)
    return [
        {
            "anio": f["curso__anio"], **f,
            "alto_no_renovaron": round(f["no_renovaron"] / mayor * 150),
            "alto_retiros": round(f["retiros"] / mayor * 150),
        }
        for f in filas
    ]


def _porcentaje(parte, total):
    return round(parte / total * 100) if total else 0


def _por_nivel(alcance):
    """Una fila por nivel, comparada con la matrícula del año anterior en el mismo nivel."""
    anteriores = dict(
        alcance["cursos_todos"].filter(anio=alcance["anio"] - 1, matricula_total__isnull=False)
        .order_by().values_list("nivel").annotate(Sum("matricula_total"))
    )
    filas = list(
        alcance["registros"].order_by().values(nivel=F("curso__nivel")).annotate(**Registro.conteos())
        .order_by("nivel")
    )
    for f in filas:
        anterior = anteriores.get(f["nivel"])
        f["nombre"] = Nivel(f["nivel"]).label
        f["avance"] = _porcentaje(f["matriculados"], f["potenciales"])
        f["diferencia"] = None if anterior is None else f["matriculados"] - anterior
        for grupo in ("antiguos", "sae"):
            f[f"clases_{grupo}"] = [f[grupo], *(f[f"{grupo}_{e}"] for e in Registro.CLASIFICACION)]
    return filas


def _por_colegio(alcance):
    """La red: una fila por colegio, de menor a mayor avance."""
    casos = {
        f["colegio"]: f for f in alcance["registros"].order_by().values(colegio=F("curso__colegio")).annotate(
            **Registro.conteos(),
            direccion=Count("pk", filter=Registro.q_derivado()),
            vencidos=Count("pk", filter=Registro.q_vencido()),
        )
    }
    cupos = dict(alcance["cursos"].exclude(letra="").order_by().values_list("colegio").annotate(Sum("cupo")))
    en_cursos = dict(
        alcance["registros"].exclude(curso__letra="").filter(estado__in=Registro.ESTADOS_LOGRADOS)
        .order_by().values_list("curso__colegio").annotate(Count("pk"))
    )
    filas = []
    for colegio in alcance["colegios"]:
        f = casos.get(colegio.pk, {})
        filas.append({
            **f, "colegio": colegio,
            "avance": _porcentaje(f["matriculados"], f["potenciales"]) if f.get("potenciales") else None,
            "ocupacion": _porcentaje(en_cursos.get(colegio.pk, 0), cupos[colegio.pk]) if cupos.get(colegio.pk) else None,
        })
    # Sin estudiantes registrados va primero: también hay que mirarlo.
    return sorted(filas, key=lambda f: -1 if f["avance"] is None else f["avance"])


@requiere(permisos.VER)
def resumen(request):
    """Lo importante del proceso y los motivos. El detalle va en tablas()."""
    alcance = _alcance(request, request.GET)
    registros = alcance["registros"]
    niveles = _por_nivel(alcance)
    con_cupo = [c for c in alcance["cursos"].con_conteo() if c.ocupacion is not None]

    # Motivos: de los que ya eran estudiantes o de los asignados por SAE que no llegaron.
    grupo = "sae" if request.GET.get("grupo") == "sae" else "salidas"
    destino = request.GET.get("destino", "")
    if destino not in Registro.Destino.values:
        destino = ""
    motivos = registros.filter(Registro.q_sae_desistio() if grupo == "sae" else Registro.q_salida())
    if destino:
        motivos = motivos.filter(destino=destino)
    causas = motivos.order_by().values_list("causa").annotate(n=Count("pk"))
    nombres = dict(Registro.Causa.choices)

    totales = {
        cifra: sum(f[cifra] for f in niveles) for cifra in ("potenciales", "matriculados", "antiguos", "sae")
    }
    return render(request, "matricula/resumen.html", {
        **alcance,
        "etapas": Etapa.situacion(alcance["anio"]),
        "totales": {
            **totales,
            "direccion": registros.filter(Registro.q_derivado()).count(),
            "vencidos": registros.filter(Registro.q_vencido()).count(),
            "vacantes": alcance["cursos"].aggregate(n=Sum("vacantes"))["n"],
            "sin_consultas": registros.exclude(estado__in=Registro.ESTADOS_CERRADOS).filter(gestiones=None).count(),
        },
        "red": _por_colegio(alcance) if not alcance["colegio"] and len(alcance["colegios"]) > 1 else None,
        "avance": _porcentaje(totales["matriculados"], totales["potenciales"]),
        "ocupacion": _porcentaje(sum(c.matriculados for c in con_cupo), sum(c.cupo for c in con_cupo)),
        "prioridades": sorted((f for f in niveles if f["pendientes"]), key=lambda f: -f["pendientes"])[:4],
        "salidas": _salidas_por_anio(alcance["registros_todos"]),
        "causas": _barras([(nombres.get(c, c), n) for c, n in causas]),
        "grupo": grupo,
        "destino": destino,
        "destinos": Registro.Destino.choices,
    })


@requiere(permisos.VER)
def tablas(request):
    alcance = _alcance(request, request.GET)
    return render(request, "matricula/tablas.html", {
        **alcance,
        "cursos": alcance["cursos"].con_conteo(),
        "niveles": _por_nivel(alcance),
        "clasificacion": [e.label for e in Registro.CLASIFICACION],
        "salidas": _salidas_por_anio(alcance["registros_todos"]),
    })


@requiere(permisos.VER)
def registros_lista(request):
    alcance = _alcance(request, request.GET)
    situacion = request.GET.get("situacion", "")
    if situacion not in SITUACIONES:
        situacion = ""
    registros = alcance["registros"].con_ultima_consulta()
    if situacion:
        registros = registros.filter(SITUACIONES[situacion][1])
    solo_vencidos = request.GET.get("vencidos") == "1"
    if solo_vencidos:
        registros = registros.filter(Registro.q_vencido())
    curso = alcance["cursos"].filter(pk=_entero(request.GET.get("curso"))).first()
    if curso:
        registros = registros.filter(curso=curso)
    # Primero a quienes nadie ha contactado y después los contactos más antiguos.
    registros = registros.order_by(F("ultima_consulta").asc(nulls_first=True), "estudiante", "pk")
    return render(request, "matricula/registros_lista.html", {
        **alcance,
        "etapas": Etapa.situacion(alcance["anio"]),
        "registros": Paginator(registros, 100).get_page(request.GET.get("pagina")),
        "curso": curso,
        "situacion": situacion,
        "solo_vencidos": solo_vencidos,
        "filtros": urlencode({
            "anio": alcance["anio"], "colegio": alcance["colegio"].pk if alcance["colegio"] else "",
            "situacion": situacion, "curso": curso.pk if curso else "", "vencidos": "1" if solo_vencidos else "",
        }),
        "situaciones": [(clave, nombre) for clave, (nombre, _) in SITUACIONES.items()],
    })


@requiere(permisos.VER)
def registro_detalle(request, pk):
    # Un registro de otro colegio responde 404, para no confirmar que existe.
    registro = get_object_or_404(permisos.registros_visibles(request.user), pk=pk)
    form = None
    if request.user.has_perm(permisos.GESTIONAR):
        form = GestionForm(request.POST or None, registro=registro, usuario=request.user)
        if request.method == "POST" and form.is_valid():
            try:
                registro.anotar(usuario=request.user, **form.cleaned_data)
            except ValidationError as error:
                form.add_error(None, error)
            else:
                messages.success(request, f"Se guardó el contacto. Quedó en «{registro.get_estado_display()}».")
                return redirect(registro)
    elif request.method == "POST":
        return HttpResponse(status=403)
    return render(request, "matricula/registro_detalle.html", {
        "registro": registro,
        "gestiones": [(g, g.puede_leer(request.user)) for g in registro.gestiones.select_related("usuario")],
        "form": form,
        "campos_por_estado": {
            "con_motivo": Registro.ESTADOS_CON_MOTIVO,
            "logrados": Registro.ESTADOS_LOGRADOS,
            "cerrados": Registro.ESTADOS_CERRADOS,
        },
    })


@transaction.atomic
def _guardar_registro(request, registro, titulo):
    if request.method == "POST":
        # De a uno por colegio: así dos personas a la vez no ingresan al mismo estudiante.
        list(Colegio.objects.select_for_update().filter(
            pk__in=Curso.objects.filter(pk=_entero(request.POST.get("curso"))).values("colegio"),
        ))
    form = RegistroForm(request.POST or None, instance=registro, cursos=permisos.cursos_visibles(request.user))
    if request.method == "POST" and form.is_valid():
        guardado = form.save(commit=False)
        guardado.actualizado_por = request.user
        if guardado.pk:
            # Solo los datos del formulario: el estado pudo cambiar mientras se editaba.
            guardado.save(update_fields=[*form.fields, "actualizado", "actualizado_por"])
        else:
            guardado.save()
        messages.success(request, "Se guardaron los datos.")
        return redirect(guardado)
    return render(request, "matricula/registro_form.html", {"form": form, "titulo": titulo, "registro": registro})


@requiere(permisos.VER, permisos.INGRESAR)
def registro_nuevo(request):
    return _guardar_registro(request, None, "Agregar al registro")


@requiere(permisos.VER, permisos.EDITAR)
def registro_editar(request, pk):
    registro = get_object_or_404(permisos.registros_visibles(request.user), pk=pk)
    return _guardar_registro(request, registro, "Corregir datos")


@requiere(permisos.VER, permisos.EDITAR)
def vacantes(request, pk):
    curso = get_object_or_404(permisos.cursos_visibles(request.user), pk=pk)
    form = VacantesForm(request.POST or None, instance=curso)
    if request.method == "POST" and form.is_valid():
        curso = form.save(commit=False)
        if form.changed_data != ["cupo"]:  # corregir solo el cupo no actualiza lo informado
            curso.vacantes_fecha = timezone.localdate() if curso.vacantes is not None else None
            curso.vacantes_usuario = request.user
        curso.save()
        messages.success(request, f"Se guardaron el cupo y las vacantes de {curso.nombre}.")
        return redirect("matricula:tablas")
    return render(request, "matricula/vacantes.html", {"form": form, "curso": curso})


@require_POST
@requiere(permisos.VER, permisos.EXPORTAR)
def descargar(request):
    alcance = _alcance(request, request.POST)
    contenido, personas = planilla.crear(alcance["cursos"], alcance["registros"])
    colegios = [alcance["colegio"]] if alcance["colegio"] else alcance["colegios"]
    Descarga.objects.create(
        usuario=request.user, anio=alcance["anio"], personas=personas,
        colegios=", ".join(c.nombre for c in colegios),
    )
    respuesta = HttpResponse(
        contenido, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    respuesta["Content-Disposition"] = f'attachment; filename="estado-matricula-{alcance["anio"]}.xlsx"'
    respuesta["Cache-Control"] = "no-store"
    return respuesta
