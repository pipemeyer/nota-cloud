from collections import Counter
from datetime import date, timedelta
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core import signing
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, F, Q, Sum
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from . import nomina, permisos, planilla
from .forms import GestionForm, NominaForm, RegistroForm, VacantesForm
from .models import CICLOS, Colegio, Curso, Descarga, Etapa, Gestion, Nivel, Registro

# Situaciones del listado: las nóminas que pide el nivel central y las demás.
SITUACIONES = {
    "nuevos": ("Nuevos (admisión)", Q(tipo=Registro.Tipo.NUEVO)),
    "antiguos": ("Antiguos (renovación)", Q(tipo=Registro.Tipo.CONTINUIDAD)),
    "renovar": ("Antiguos sin renovar", Registro.q_por_renovar()),
    "sae": ("SAE sin formalizar", Registro.q_sae_pendiente()),
    "direccion": ("Derivados a Dirección", Registro.q_derivado()),
    "captacion": ("Interesados en captación", Registro.q_captacion()),
    "listos": ("Matriculados y renovados", Q(estado__in=Registro.ESTADOS_LOGRADOS)),
    "no_siguen": ("No siguen", Q(estado__in=Registro.ESTADOS_PERDIDOS)),
}


# Qué campos pide cada resultado al anotar una gestión.
CAMPOS_POR_ESTADO = {
    "con_motivo": Registro.ESTADOS_CON_MOTIVO,
    "logrados": Registro.ESTADOS_LOGRADOS,
    "cerrados": Registro.ESTADOS_CERRADOS,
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


def _filtrar_estado_y_nivel(registros, parametros):
    """Los filtros por estado y nivel educativo que comparten el registro y Mi trabajo."""
    estado, nivel = parametros.get("estado", ""), parametros.get("nivel", "")
    if estado in Registro.Estado.values:
        registros = registros.filter(estado=estado)
    else:
        estado = ""
    if nivel in CICLOS:
        registros = registros.filter(curso__nivel__in=CICLOS[nivel][1])
    elif _entero(nivel) in Nivel.values:
        registros = registros.filter(curso__nivel=_entero(nivel))
    else:
        nivel = ""
    return registros, {
        "estado": estado, "estados": Registro.Estado.choices, "nivel": nivel,
        "ciclos": [(clave, nombre, [(str(n.value), n.label) for n in niveles]) for clave, (nombre, niveles) in CICLOS.items()],
    }


def _barras(filas):
    """Agrega a cada (nombre, cantidad) su largo y su porcentaje, de mayor a menor."""
    filas = sorted((f for f in filas if f[1]), key=lambda f: -f[1])
    total = sum(n for _, n in filas)
    return [
        {"nombre": nombre, "n": n, "ancho": round(n / filas[0][1] * 85), "porcentaje": round(n / total * 100)}
        for nombre, n in filas
    ]


def _conversion(filas):
    """Cuántos de cada grupo terminaron en matrícula efectiva, siguen en gestión o no siguen."""
    filas = sorted(filas, key=lambda f: -f[1]["total"])
    mayor = filas[0][1]["total"] if filas else 1
    return [
        {
            "nombre": nombre, **f, "en_gestion": f["total"] - f["efectivas"] - f["no_siguen"],
            "porcentaje": _porcentaje(f["efectivas"], f["total"]),
            "ancho": max(round(f["total"] / mayor * 100), 1),
        }
        for nombre, f in filas
    ]


def _cambio(n, sube_es_malo=False):
    """Una diferencia con flecha y signo, para que el color no sea la única señal."""
    if not n:
        return {"texto": "= 0", "clase": ""}
    return {
        "texto": f"▲ +{n}" if n > 0 else f"▼ −{-n}",
        "clase": "negativo" if (n > 0) == sube_es_malo else "positivo",
    }


def _matricula_por_anio(alcance, matriculados):
    """Los cuatro años anteriores, con su matrícula final, y el proceso en curso."""
    anio = alcance["anio"]
    totales = dict(
        alcance["cursos_todos"].filter(anio__lt=anio, anio__gte=anio - 4, matricula_total__isnull=False)
        .order_by().values_list("anio").annotate(Sum("matricula_total"))
    )
    if not totales:
        return []
    totales[anio] = matriculados
    mayor = max(totales.values()) or 1
    return [
        {
            "anio": a, "total": n, "alto": round(n / mayor * 150), "en_curso": a == anio,
            "cambio": _cambio(n - totales[a - 1]) if a - 1 in totales else None,
        }
        for a, n in sorted(totales.items())
    ]


def _diferencias(niveles):
    """Barras que salen del centro: a la derecha lo que subió, a la izquierda lo que bajó."""
    filas = [f for f in niveles if f["diferencia"] is not None]
    mayor = max((abs(f["diferencia"]) for f in filas), default=0) or 1
    return [
        {"nombre": f["nombre"], "ancho": round(abs(f["diferencia"]) / mayor * 50), **_cambio(f["diferencia"])}
        for f in filas
    ]


def _ocupacion(cursos, por_nivel):
    """Porcentaje del cupo: por nivel si hay varios colegios, por curso si es uno."""
    grupos = {}
    for c in cursos:
        grupo = grupos.setdefault(c.nivel if por_nivel else (c.nivel, c.letra), {
            "nombre": c.get_nivel_display() if por_nivel else c.nombre, "matriculados": 0, "cupo": 0,
        })
        grupo["matriculados"] += c.matriculados
        grupo["cupo"] += c.cupo
    return [
        {**g, "porcentaje": _porcentaje(g["matriculados"], g["cupo"]),
         "ancho": min(_porcentaje(g["matriculados"], g["cupo"]), 100)}
        for _, g in sorted(grupos.items())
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
    por_anio = {f["curso__anio"]: f["total"] for f in filas}
    return [
        {
            "anio": f["curso__anio"], **f,
            "alto_no_renovaron": round(f["no_renovaron"] / mayor * 150),
            "alto_retiros": round(f["retiros"] / mayor * 150),
            "cambio": _cambio(f["total"] - por_anio[f["curso__anio"] - 1], sube_es_malo=True)
            if f["curso__anio"] - 1 in por_anio else None,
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
        f["cambio"] = None if anterior is None else _cambio(f["diferencia"])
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
    anteriores = dict(
        alcance["cursos_todos"].filter(anio=alcance["anio"] - 1, matricula_total__isnull=False)
        .order_by().values_list("colegio").annotate(Sum("matricula_total"))
    )
    mayor = max((f["matriculados"] + f["pendientes"] for f in casos.values()), default=0) or 1
    filas = []
    for colegio in alcance["colegios"]:
        f = casos.get(colegio.pk, {})
        if f:
            f["ancho_matriculados"] = round(f["matriculados"] / mayor * 100)
            f["ancho_pendientes"] = round(f["pendientes"] / mayor * 100)
            if colegio.pk in anteriores:
                f["cambio"] = _cambio(f["matriculados"] - anteriores[colegio.pk])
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

    pendientes = registros.filter(Registro.q_por_renovar() | Registro.q_sae_pendiente()).order_by()
    estados, vias = dict(Registro.Estado.choices), dict(Registro.Via.choices)
    nuevos = registros.filter(tipo=Registro.Tipo.NUEVO).order_by()
    es_red = not alcance["colegio"] and len(alcance["colegios"]) > 1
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
        "red": _por_colegio(alcance) if es_red else None,
        "por_anio": _matricula_por_anio(alcance, totales["matriculados"]),
        "diferencias": _diferencias(niveles),
        "ocupacion_detalle": _ocupacion(con_cupo, por_nivel=es_red),
        "situaciones": _barras(
            [(estados[e], n) for e, n in pendientes.values_list("estado").annotate(n=Count("pk"))]
        ),
        "vias": _conversion([(vias[f.pop("via")], f) for f in nuevos.values("via").annotate(
            total=Count("pk"),
            efectivas=Count("pk", filter=Q(estado__in=Registro.ESTADOS_LOGRADOS)),
            no_siguen=Count("pk", filter=Q(estado__in=Registro.ESTADOS_PERDIDOS)),
        )]),
        "avance": _porcentaje(totales["matriculados"], totales["potenciales"]),
        "ocupacion": _porcentaje(sum(c.matriculados for c in con_cupo), sum(c.cupo for c in con_cupo)),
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
        "red": _por_colegio(alcance) if not alcance["colegio"] and len(alcance["colegios"]) > 1 else None,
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
    registros, filtros = _filtrar_estado_y_nivel(registros, request.GET)
    curso = alcance["cursos"].filter(pk=_entero(request.GET.get("curso"))).first()
    if curso:
        registros = registros.filter(curso=curso)
    # Las cantidades respetan los demás filtros, para comparar por ejemplo un nivel con otro.
    base = registros.order_by().values("pk")
    alertas = [
        (a.value, a.label, Registro.objects.filter(Registro.q_alerta(a), pk__in=base).distinct().count())
        for a in Registro.Alerta
    ]
    alerta = request.GET.get("alerta", "")
    if alerta in Registro.Alerta.values:
        registros = registros.filter(pk__in=Registro.objects.filter(Registro.q_alerta(alerta)).values("pk"))
    else:
        alerta = ""
    # Primero a quienes nadie ha contactado y después los contactos más antiguos.
    registros = registros.order_by(F("ultima_consulta").asc(nulls_first=True), "estudiante", "pk")
    return render(request, "matricula/registros_lista.html", {
        **alcance,
        "etapas": Etapa.situacion(alcance["anio"]),
        "registros": Paginator(registros, 100).get_page(request.GET.get("pagina")),
        "curso": curso,
        "situacion": situacion,
        **filtros,
        "alerta": alerta,
        "alertas": alertas,
        "filtros": urlencode({
            "anio": alcance["anio"], "colegio": alcance["colegio"].pk if alcance["colegio"] else "",
            "situacion": situacion, "curso": curso.pk if curso else "", "estado": filtros["estado"], "nivel": filtros["nivel"], "alerta": alerta,
        }),
        "situaciones": [(clave, nombre) for clave, (nombre, _) in SITUACIONES.items()],
    })


@requiere(permisos.VER)
def registro_detalle(request, pk):
    # Un registro de otro colegio responde 404, para no confirmar que existe.
    registro = get_object_or_404(permisos.registros_visibles(request.user).con_ultima_consulta(), pk=pk)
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
        "campos_por_estado": CAMPOS_POR_ESTADO,
    })


def _colas():
    """Lo que espera cada caso abierto, en orden de urgencia. Se arma en cada visita porque depende de la fecha de hoy."""
    return {
        "vencidos": ("Atrasados", Registro.q_vencido()),
        "hoy": ("Para hoy", Registro.q_para_hoy()),
        "sin_contactar": ("Sin atender", Registro.q_sin_contactar()),
    }


def _responsable_propio(usuario):
    """De quién son los casos que cada persona ve primero. Vacío: los de todos."""
    if usuario.has_perm(permisos.VER_TODOS):
        return ""
    return Registro.Responsable.DIRECCION if usuario.has_perm(permisos.RESOLVER) else Registro.Responsable.ADMISION


@requiere(permisos.VER, permisos.GESTIONAR)
def trabajo(request):
    """La pantalla del día de quien hace el seguimiento: a quién contactar y anotarlo ahí mismo."""
    alcance = _alcance(request, request.GET)
    responsable = request.GET.get("de", _responsable_propio(request.user))
    if responsable not in Registro.Responsable.values:
        responsable = ""
    casos = alcance["registros"]
    if responsable:
        casos = casos.filter(responsable=responsable)
    casos, filtros_caso = _filtrar_estado_y_nivel(casos, request.GET)
    colas = _colas()
    cola = request.GET.get("cola", "")
    cola = cola if cola in colas else ""
    filtros = {
        "anio": alcance["anio"], "colegio": alcance["colegio"].pk if alcance["colegio"] else "",
        "de": responsable, "estado": filtros_caso["estado"], "nivel": filtros_caso["nivel"], "cola": cola,
    }
    volver = f"{reverse('matricula:trabajo')}?{urlencode(filtros)}"

    registro = form = None
    if _entero(request.GET.get("caso")):
        registro = get_object_or_404(alcance["registros"], pk=_entero(request.GET["caso"]))
        if request.method == "POST":
            sin_respuesta = "sin_respuesta" in request.POST
            form = GestionForm(None if sin_respuesta else request.POST, registro=registro, usuario=request.user)
            if sin_respuesta or form.is_valid():
                try:
                    if sin_respuesta:
                        registro.anotar_sin_respuesta(request.user)
                    else:
                        registro.anotar(usuario=request.user, **form.cleaned_data)
                except ValidationError as error:
                    if sin_respuesta:
                        messages.error(request, " ".join(error.messages))
                        return redirect(volver)
                    form.add_error(None, error)
                else:
                    messages.success(
                        request, f"{registro.estudiante}: no contestó. Queda para el {registro.compromiso:%d-%m-%Y}."
                        if sin_respuesta else f"{registro.estudiante}: quedó en «{registro.get_estado_display()}».",
                    )
                    return redirect(volver)
        else:
            form = GestionForm(registro=registro, usuario=request.user)

    pendiente = Q(pk__in=[])
    for _, filtro in colas.values():
        pendiente |= filtro
    if filtros_caso["estado"] and not cola:
        # Quien elige un estado quiere verlo completo, aunque hoy no toque contactar a nadie.
        pendiente = Q()
    lista = casos.filter(colas[cola][1] if cola else pendiente).con_ultima_consulta().annotate(
        # Primero lo comprometido, desde lo más atrasado; después, a quien nadie ha contactado.
        intentos=Count("gestiones"),
    ).order_by(F("compromiso").asc(nulls_last=True), "estudiante", "pk")
    pagina = Paginator(lista, 50).get_page(request.GET.get("pagina"))
    ultimas = {}
    for g in Gestion.objects.filter(registro__in=[r.pk for r in pagina]).order_by("fecha", "pk"):
        ultimas[g.registro_id] = g
    hoy = timezone.localdate()
    return render(request, "matricula/trabajo.html", {
        **alcance,
        **filtros_caso,
        "etapas": Etapa.situacion(alcance["anio"]),
        "pagina": pagina,
        "casos": [(r, ultimas.get(r.pk), _lee(ultimas.get(r.pk), request.user)) for r in pagina],
        "colas": [(clave, nombre, casos.filter(filtro).count()) for clave, (nombre, filtro) in colas.items()],
        "cola": cola,
        "hechas_hoy": Gestion.objects.filter(
            registro__in=alcance["registros"].values("pk"), usuario=request.user, fecha=hoy,
        ).count(),
        "proximas": casos.filter(
            compromiso__gt=hoy, compromiso__lte=hoy + timedelta(days=7),
        ).exclude(estado__in=Registro.ESTADOS_CERRADOS).count(),
        "de": responsable, "responsables": Registro.Responsable.choices,
        "filtros": urlencode(filtros), "volver": volver, "hoy": hoy,
        "registro": registro, "form": form, "campos_por_estado": CAMPOS_POR_ESTADO,
    })


def _lee(gestion, usuario):
    return gestion is not None and gestion.puede_leer(usuario)


def _periodo(parametros):
    """Desde y hasta, por defecto los últimos siete días."""
    hoy = timezone.localdate()
    fechas = []
    for campo, defecto in (("desde", hoy - timedelta(days=6)), ("hasta", hoy)):
        try:
            fechas.append(date.fromisoformat(parametros.get(campo, "")))
        except ValueError:
            fechas.append(defecto)
    return min(fechas), max(fechas)


def _datos_reporte(request, parametros):
    """Los estudiantes del alcance y lo que se hizo con ellos en el período."""
    alcance = _alcance(request, parametros)
    desde, hasta = _periodo(parametros)
    gestiones = Gestion.objects.filter(
        registro__in=alcance["registros"].values("pk"), fecha__gte=desde, fecha__lte=hasta,
    )
    sin_gestion = parametros.get("mostrar") == "sin"
    con_gestion = alcance["registros"].filter(pk__in=gestiones.values("registro"))
    if sin_gestion:
        registros = alcance["registros"].exclude(pk__in=gestiones.values("registro")).exclude(
            estado__in=Registro.ESTADOS_CERRADOS,
        )
    else:
        registros = con_gestion
    return {
        **alcance, "desde": desde, "hasta": hasta, "sin_gestion": sin_gestion, "gestiones": gestiones,
        "con_gestion": con_gestion,
        "registros": registros.con_ultima_consulta().order_by("curso__colegio__nombre", "estudiante", "pk"),
    }


@requiere(permisos.VER)
def reporte(request):
    """Todo lo que se hizo con cada estudiante o prospecto. Reemplaza la planilla que se mandaba."""
    datos = _datos_reporte(request, request.GET)
    gestiones = datos.pop("gestiones")
    pagina = Paginator(datos.pop("registros"), 50).get_page(request.GET.get("pagina"))
    por_registro = {}
    for g in gestiones.filter(registro__in=[r.pk for r in pagina]).select_related("usuario"):
        por_registro.setdefault(g.registro_id, []).append((g, g.puede_leer(request.user)))
    resultados = dict(Registro.Estado.choices)
    logradas = gestiones.filter(estado__in=Registro.ESTADOS_LOGRADOS).values("registro").distinct().count()
    return render(request, "matricula/reporte.html", {
        **datos,
        "pagina": pagina,
        "casos": [(r, por_registro.get(r.pk, [])) for r in pagina],
        "total": gestiones.count(),
        "trabajados": datos["con_gestion"].count(),
        "logradas": logradas,
        "sin_respuesta": gestiones.filter(detalle=Gestion.SIN_RESPUESTA).count(),
        "por_persona": _barras(gestiones.order_by().values_list("usuario__username").annotate(n=Count("pk"))),
        "por_resultado": _barras(
            [(resultados[e], n) for e, n in gestiones.order_by().values_list("estado").annotate(n=Count("pk"))]
        ),
        "filtros": urlencode({
            "anio": datos["anio"], "colegio": datos["colegio"].pk if datos["colegio"] else "",
            "desde": datos["desde"].isoformat(), "hasta": datos["hasta"].isoformat(),
            "mostrar": "sin" if datos["sin_gestion"] else "",
        }),
    })


@require_POST
@requiere(permisos.VER, permisos.EXPORTAR)
def reporte_descargar(request):
    datos = _datos_reporte(request, request.POST)
    contenido, personas = planilla.crear_reporte(datos["registros"], datos["gestiones"])
    colegios = [datos["colegio"]] if datos["colegio"] else datos["colegios"]
    Descarga.objects.create(
        usuario=request.user, anio=datos["anio"], personas=personas, colegios=", ".join(c.nombre for c in colegios),
    )
    return _excel(contenido, f"seguimiento-{datos['desde']:%Y-%m-%d}-al-{datos['hasta']:%Y-%m-%d}.xlsx")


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
    return _excel(contenido, f"estado-matricula-{alcance['anio']}.xlsx")


def _excel(contenido, nombre):
    respuesta = HttpResponse(
        contenido, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    respuesta["Content-Disposition"] = f'attachment; filename="{nombre}"'
    respuesta["Cache-Control"] = "no-store"
    return respuesta


def _hay_ejemplo():
    return settings.BRAND["installation"] in ("dev", "demo")


@never_cache
@requiere(permisos.VER, permisos.INGRESAR)
def nomina_cargar(request):
    """Primero se revisa el archivo y después se confirma.

    Entre un paso y otro, lo leído viaja firmado en la misma página: el archivo no
    se guarda, y los datos entran a la base solo si la persona confirma.
    """
    sello = f"matricula.nomina.{request.user.pk}"
    contexto = {"hay_ejemplo": _hay_ejemplo()}
    if request.method == "POST" and "confirmar" in request.POST:
        try:
            leido = signing.loads(request.POST["confirmar"], salt=sello, max_age=3600)
        except signing.BadSignature:
            messages.error(request, "La revisión venció. Vuelve a subir el archivo.")
            return redirect("matricula:nomina")
        cuantos = nomina.cargar(request.user, leido["anio"], leido["estudiantes"])
        messages.success(
            request, f"Se cargaron {cuantos} estudiantes." if cuantos else "No había estudiantes nuevos que cargar.",
        )
        return redirect(f"{reverse('matricula:registros')}?anio={leido['anio']}&situacion=renovar")
    form = NominaForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        try:
            leido = nomina.leer(form.cleaned_data["archivo"])
        except ValidationError as error:
            form.add_error("archivo", error)
        else:
            plan = nomina.comparar(request.user, leido["anio"], leido["estudiantes"])
            contexto.update(
                leido=leido, plan=plan, problemas=sorted(leido["problemas"] + plan["problemas"]),
                sin_contacto=sum(not (e["telefono"] or e["correo"]) for _, e in plan["nuevos"]),
                por_curso=_contar_por_curso(plan["nuevos"]),
                firmado=signing.dumps(
                    {"anio": leido["anio"], "estudiantes": [e for _, e in plan["nuevos"]]}, salt=sello, compress=True,
                ),
            )
    return render(request, "matricula/nomina.html", {**contexto, "form": form})


def _contar_por_curso(nuevos):
    cuenta = Counter((c.colegio.nombre, c.nivel, c.letra, c.nombre, c.pk is None) for c, _ in nuevos)
    return [
        {"colegio": colegio, "nombre": nombre, "es_nuevo": es_nuevo, "n": n}
        for (colegio, _, _, nombre, es_nuevo), n in sorted(cuenta.items())
    ]


@requiere(permisos.VER, permisos.INGRESAR)
def nomina_ejemplo(request):
    """Un archivo ficticio para probar la carga. No existe en la instalación de un cliente."""
    colegio = permisos.colegios_visibles(request.user).filter(rbd__isnull=False).first()
    if not _hay_ejemplo() or colegio is None:
        raise Http404
    return _excel(nomina.ejemplo(colegio.rbd, timezone.localdate().year), "nomina-sige-ficticia.xlsx")
