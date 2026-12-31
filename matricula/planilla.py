"""Planilla Excel del estado de matrícula, con las cuatro partes que pide el nivel central."""

from io import BytesIO

from django.db.models import Q
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from .models import Gestion, Registro


def _hoja(libro, titulo, columnas, filas):
    hoja = libro.create_sheet(titulo)
    hoja.freeze_panes = "A2"
    for i, (_, ancho) in enumerate(columnas, start=1):
        hoja.column_dimensions[get_column_letter(i)].width = ancho

    def celda(valor, negrita=False):
        c = WriteOnlyCell(hoja, value=valor)
        if isinstance(valor, str):
            c.data_type = "s"  # un texto que empieza con «=» no debe quedar como fórmula
        if negrita:
            c.font = Font(bold=True)
        return c

    hoja.append([celda(nombre, negrita=True) for nombre, _ in columnas])
    for fila in filas:
        hoja.append([celda(valor) for valor in fila])


NOMINA = [
    ("Colegio", 26), ("Curso", 14), ("Estudiante", 28), ("RUT o IPE", 14), ("Apoderado", 28),
    ("Teléfono", 18), ("Correo", 30), ("Estado", 22), ("Responsable", 20), ("Próxima acción", 32),
    ("Fecha de cumplimiento", 22), ("Última consulta", 16),
]


def _nomina(registros):
    for r in registros:
        yield [
            r.curso.colegio.nombre, r.curso.nombre, r.estudiante, r.rut, r.apoderado, r.telefono, r.correo,
            r.get_estado_display(), r.get_responsable_display(), r.proxima_accion, r.compromiso, r.ultima_consulta or "Sin consultas",
        ]


def crear_reporte(registros, gestiones):
    """Lo que se hizo con cada estudiante en un período. Sin datos de contacto: es para informar, no para llamar."""
    registros = list(registros)
    por_registro = {}
    for g in gestiones.select_related("usuario").order_by("fecha", "pk"):
        por_registro.setdefault(g.registro_id, []).append(g)
    persona = [("Colegio", 26), ("Curso", 14), ("Estudiante", 28), ("RUT o IPE", 14), ("Tipo", 14), ("Vía", 22)]

    def datos(r):
        return [
            r.curso.colegio.nombre, r.curso.nombre, r.estudiante, r.rut, r.get_tipo_display(), r.get_via_display(),
        ]

    libro = Workbook(write_only=True)
    _hoja(
        libro, "Por estudiante",
        [*persona, ("Estado", 22), ("Gestiones del período", 20), ("Última consulta", 16), ("Responsable", 18),
         ("Próxima acción", 32), ("Fecha de cumplimiento", 22), ("A dónde va", 22), ("Motivo", 32)],
        ([*datos(r), r.get_estado_display(), len(por_registro.get(r.pk, [])), r.ultima_consulta or "Sin consultas",
          "" if r.esta_cerrado else r.get_responsable_display(), r.proxima_accion, r.compromiso,
          r.get_destino_display(), r.get_causa_display()] for r in registros),
    )
    _hoja(
        libro, "Gestiones",
        [*persona, ("Fecha", 14), ("Medio", 16), ("Resultado", 22), ("Detalle", 32), ("Qué se conversó", 60),
         ("Anotó", 20)],
        ([*datos(r), g.fecha, g.get_medio_display(), g.get_estado_display(), g.detalle,
          "Antecedente restringido" if g.es_reservada else g.nota, g.usuario.get_username()]
         for r in registros for g in por_registro.get(r.pk, [])),
    )
    archivo = BytesIO()
    libro.save(archivo)
    return archivo.getvalue(), len(registros)


def crear(cursos, registros):
    """Devuelve el archivo y cuántos estudiantes incluye. Recibe lo ya filtrado por permisos."""
    registros = registros.con_ultima_consulta()
    por_renovar = list(registros.filter(Registro.q_por_renovar()))
    sae = list(registros.filter(Registro.q_sae_pendiente()))
    gestiones = list(
        Gestion.objects.filter(registro__in=registros.values("pk"))
        .filter(Q(registro__tipo=Registro.Tipo.CONTINUIDAD) | Q(registro__via=Registro.Via.SAE))
        .exclude(registro__estado__in=Registro.ESTADOS_LOGRADOS)
        .select_related("registro__curso__colegio", "usuario")
        .order_by("registro__curso__colegio__nombre", "registro__curso__nivel", "registro__estudiante", "-fecha", "-pk")
    )

    libro = Workbook(write_only=True)
    _hoja(
        libro, "Estado por curso",
        [("Colegio", 26), ("Curso", 14), ("Potenciales", 12), ("Matriculados", 14), ("Pendientes", 12),
         *[(f"{grupo}: {e.label.lower()}", 26) for grupo in ("Antiguos", "SAE") for e in Registro.CLASIFICACION],
         ("No siguen", 12), ("Cupo", 8), ("% ocupado", 11), ("Vacantes informadas", 20),
         ("Vacantes informadas el", 22)],
        ([c.colegio.nombre, c.nombre, c.potenciales, c.matriculados, c.pendientes,
          *[getattr(c, f"{grupo}_{e}") for grupo in ("antiguos", "sae") for e in Registro.CLASIFICACION],
          c.no_siguen, c.cupo, "" if c.ocupacion is None else c.ocupacion,
          "Sin informar" if c.vacantes is None else c.vacantes, c.vacantes_fecha]
         for c in cursos.con_conteo()),
    )
    _hoja(libro, "Antiguos sin renovar", NOMINA, _nomina(por_renovar))
    _hoja(libro, "SAE sin formalizar", NOMINA, _nomina(sae))
    _hoja(
        libro, "Gestiones y motivos",
        [("Colegio", 26), ("Curso", 14), ("Estudiante", 28), ("Vía", 20), ("Estado actual", 22), ("A dónde va", 22),
         ("Motivo", 32), ("Fecha del contacto", 18), ("Medio", 16), ("Qué se conversó", 60), ("Anotó", 20)],
        ([g.registro.curso.colegio.nombre, g.registro.curso.nombre, g.registro.estudiante, g.registro.get_via_display(),
          g.registro.get_estado_display(), g.registro.get_destino_display(), g.registro.get_causa_display(),
          g.fecha, g.get_medio_display(), "Antecedente restringido" if g.es_reservada else g.nota, g.usuario.get_username()] for g in gestiones),
    )
    archivo = BytesIO()
    libro.save(archivo)
    personas = {r.pk for r in por_renovar + sae} | {g.registro_id for g in gestiones}
    return archivo.getvalue(), len(personas)
