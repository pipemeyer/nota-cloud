"""Carga de la nómina de SIGE desde Excel, para partir la continuidad del año siguiente.

La nómina es del año en curso, así que cada estudiante queda en el nivel que sigue.
De las 24 columnas se guardan solo nombre, RUN, curso y contacto: el resto (domicilio,
etnia, género, promedio y demás) no hace falta para el seguimiento y no se conserva.
"""

import re
import unicodedata
from datetime import date, datetime
from io import BytesIO
from zipfile import BadZipFile, ZipFile

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.utils import timezone
from openpyxl import Workbook, load_workbook

from . import permisos
from .models import Carga, Colegio, Curso, Nivel, Registro

# Las 24 columnas de la nómina, en su orden.
COLUMNAS = [
    "Año", "RBD", "Código tipo de enseñanza", "Código de grado", "Descripción de grado", "Letra de curso", "RUN",
    "Dígito verificador", "Género", "Nombres", "Apellido paterno", "Apellido materno", "Dirección",
    "Comuna de residencia", "Código de comuna de residencia", "Correo electrónico", "Teléfono", "Celular",
    "Fecha de nacimiento", "Código de etnia", "Fecha de incorporación al curso", "Fecha de retiro",
    "Porcentaje de asistencia", "Promedio final",
]
USADAS = [
    "Año", "RBD", "Código tipo de enseñanza", "Código de grado", "Letra de curso", "RUN", "Dígito verificador",
    "Nombres", "Apellido paterno", "Apellido materno", "Correo electrónico", "Teléfono", "Celular", "Fecha de retiro",
]
MAX_FILAS = 5000
MAX_DESCOMPRIMIDO = 60 * 1024 * 1024

# Códigos del Ministerio (Esquema de registro de matrícula por estudiante, anexos II y V).
PARVULARIA, BASICA = 10, 110
MEDIA = {310, 410, 510, 610, 710, 810, 910}


def _nivel(ensenanza, grado):
    """El nivel que cursa hoy, o None si es de otra modalidad (sala cuna, especial, adultos)."""
    if ensenanza == PARVULARIA and grado in (4, 5):
        return Nivel.PREKINDER + grado - 4
    if ensenanza == BASICA and 1 <= grado <= 8:
        return Nivel.BASICO_1 + grado - 1
    if ensenanza in MEDIA and 1 <= grado <= 4:
        return Nivel.MEDIO_1 + grado - 1
    return None


def _clave(titulo):
    sin_tildes = unicodedata.normalize("NFKD", str(titulo or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z]", "", sin_tildes.lower())


def _texto(valor):
    if isinstance(valor, float) and valor.is_integer():
        valor = int(valor)
    return "" if valor is None else " ".join(str(valor).split())


def _entero(valor):
    texto = _texto(valor)
    return int(texto) if texto.isascii() and texto.isdigit() and len(texto) < 10 else None


def digito_verificador(numero):
    suma = sum(int(d) * (2 + i % 6) for i, d in enumerate(reversed(str(numero))))
    return {10: "K", 11: "0"}.get(11 - suma % 11, str(11 - suma % 11))


def _fecha_retiro(valor):
    """None si no hay retiro. SIGE usa 01-01-1900 como marcador de «sin fecha»."""
    if isinstance(valor, datetime):
        fecha = valor.date()
    elif isinstance(valor, date):
        fecha = valor
    else:
        texto = _texto(valor)
        if texto in ("", "-", "0", "00:00:00"):
            return None
        for formato in ("%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d"):
            try:
                fecha = datetime.strptime(texto.split(" ")[0], formato).date()
                break
            except ValueError:
                continue
        else:
            raise ValueError("la fecha de retiro no se entiende")
    return fecha if fecha.year > 1900 else None


def _correo(valor):
    correo = _texto(valor)
    try:
        validate_email(correo)
    except ValidationError:
        return ""
    return correo if len(correo) <= 254 else ""


def _filas(archivo):
    """Las filas del archivo como (número, {columna: valor}). Lee solo la primera hoja."""
    libro = None
    try:
        with ZipFile(archivo) as comprimido:
            if sum(parte.file_size for parte in comprimido.infolist()) > MAX_DESCOMPRIMIDO:
                raise ValidationError("El archivo es demasiado grande.")
        archivo.seek(0)
        libro = load_workbook(archivo, read_only=True, data_only=True)
        hoja = libro.worksheets[0]
        hoja.reset_dimensions()  # algunos sistemas exportan mal el tamaño de la hoja
        filas = hoja.iter_rows(values_only=True)
        titulos = [_clave(t) for t in next(filas, [])]
        faltan = [c for c in USADAS if _clave(c) not in titulos]
        if faltan:
            raise ValidationError(f"Faltan columnas en la primera fila: {', '.join(faltan)}.")
        posicion = {c: titulos.index(_clave(c)) for c in USADAS}
        resultado = []
        for numero, fila in enumerate(filas, start=2):
            if not any(_texto(v) for v in fila):
                continue
            if len(resultado) == MAX_FILAS:
                raise ValidationError(f"El archivo tiene más de {MAX_FILAS} estudiantes. Divídelo en partes.")
            resultado.append((numero, {c: fila[i] if i < len(fila) else None for c, i in posicion.items()}))
        return resultado
    except ValidationError:
        raise
    except (BadZipFile, KeyError, ValueError, IndexError, AttributeError, TypeError, OSError, SyntaxError):
        # SyntaxError incluye el XML mal formado.
        raise ValidationError("No se pudo leer. Tiene que ser un Excel (.xlsx) con la nómina en la primera hoja.")
    finally:
        if libro:
            libro.close()


def _leer_fila(fila, anio):
    """Devuelve (datos, motivo): los datos a cargar, o por qué no sigue. ValueError si algo está mal."""
    if _entero(fila["Año"]) != anio:
        raise ValueError(f"el año no es {anio}, como en el resto del archivo")
    numero, digito = _entero(_texto(fila["RUN"]).replace(".", "")), _texto(fila["Dígito verificador"]).upper()
    if not numero or digito_verificador(numero) != digito:
        raise ValueError("el RUN no calza con su dígito verificador")
    nombre = " ".join(filter(None, (_texto(fila[c]) for c in ("Nombres", "Apellido paterno", "Apellido materno"))))
    if not _texto(fila["Nombres"]) or not _texto(fila["Apellido paterno"]):
        raise ValueError("falta el nombre o el apellido paterno")
    if len(nombre) > 160:
        raise ValueError("el nombre es demasiado largo")
    letra = _texto(fila["Letra de curso"]).upper()
    if len(letra) > 2:
        raise ValueError("la letra del curso no es válida")
    if _fecha_retiro(fila["Fecha de retiro"]):
        return None, "retirados"
    nivel = _nivel(_entero(fila["Código tipo de enseñanza"]), _entero(fila["Código de grado"]) or 0)
    if nivel is None:
        raise ValueError("el tipo de enseñanza y el grado no son de prekínder a IV medio")
    if nivel == Nivel.MEDIO_4:
        return None, "egresan"
    telefonos = dict.fromkeys(filter(None, (_texto(fila["Celular"]), _texto(fila["Teléfono"]))))
    return {
        "rbd": _entero(fila["RBD"]), "nivel": int(nivel) + 1, "letra": letra, "estudiante": nombre,
        "rut": f"{numero}-{digito}", "telefono": " / ".join(telefonos)[:40],
        "correo": _correo(fila["Correo electrónico"]),
    }, None


def leer(archivo):
    """Interpreta el archivo, sin mirar la base ni guardar nada."""
    filas = _filas(archivo)
    if not filas:
        raise ValidationError("La nómina está vacía.")
    anio = _entero(filas[0][1]["Año"])
    este = timezone.localdate().year
    if anio not in (este - 1, este):
        raise ValidationError(f"La nómina tiene que ser del año {este - 1} o {este}.")
    leido = {"anio": anio + 1, "estudiantes": [], "problemas": [], "retirados": 0, "egresan": 0}
    vistos = set()
    for numero, fila in filas:
        try:
            datos, motivo = _leer_fila(fila, anio)
            if motivo:
                leido[motivo] += 1
                continue
            if (datos["rbd"], datos["rut"]) in vistos:
                raise ValueError("el estudiante está repetido en el archivo")
        except ValueError as error:
            leido["problemas"].append((numero, str(error)))
            continue
        vistos.add((datos["rbd"], datos["rut"]))
        leido["estudiantes"].append({"fila": numero, **datos})
    return leido


def comparar(usuario, anio, estudiantes):
    """Separa lo que se puede cargar de lo que ya está o no corresponde a esta persona."""
    colegios = {c.rbd: c for c in permisos.colegios_visibles(usuario).filter(rbd__isnull=False)}
    ruts, sin_rut = set(), set()
    registrados = Registro.objects.filter(curso__colegio__in=colegios.values(), curso__anio=anio)
    for colegio, rut, nombre in registrados.order_by().values_list("curso__colegio", "rut", "estudiante"):
        if rut:
            ruts.add((colegio, rut))
        else:
            sin_rut.add((colegio, nombre.casefold()))
    cursos = {
        (c.colegio_id, c.nivel, c.letra): c for c in Curso.objects.filter(colegio__in=colegios.values(), anio=anio)
    }
    plan = {"nuevos": [], "ya_estaban": 0, "problemas": [], "cursos_nuevos": {}}
    for e in estudiantes:
        colegio = colegios.get(e["rbd"])
        if colegio is None:
            plan["problemas"].append((e["fila"], f"el RBD {e['rbd'] or 'vacío'} no es de un colegio tuyo"))
        elif (colegio.pk, e["rut"]) in ruts:
            plan["ya_estaban"] += 1
        elif (colegio.pk, e["estudiante"].casefold()) in sin_rut:
            plan["problemas"].append(
                (e["fila"], "ya hay un caso sin RUN con ese nombre; agrégale el RUN y vuelve a cargar")
            )
        else:
            clave = (colegio.pk, e["nivel"], e["letra"])
            curso = cursos.get(clave) or plan["cursos_nuevos"].setdefault(
                clave, Curso(colegio=colegio, anio=anio, nivel=e["nivel"], letra=e["letra"]),
            )
            plan["nuevos"].append((curso, e))
    return plan


@transaction.atomic
def cargar(usuario, anio, estudiantes):
    """Guarda lo que corresponda y devuelve cuántos. Compara de nuevo, por si algo cambió tras la revisión."""
    # De a uno por colegio, igual que al agregar a mano: así nadie queda dos veces.
    list(Colegio.objects.select_for_update().filter(pk__in=permisos.colegios_visibles(usuario).values("pk")))
    plan = comparar(usuario, anio, estudiantes)
    if not plan["nuevos"]:
        return 0
    for curso in plan["cursos_nuevos"].values():
        curso.save()
    Registro.objects.bulk_create(
        Registro(
            curso=curso, tipo=Registro.Tipo.CONTINUIDAD, via=Registro.Via.VIGENTE, actualizado_por=usuario,
            **{campo: e[campo] for campo in ("estudiante", "rut", "telefono", "correo")},
        )
        for curso, e in plan["nuevos"]
    )
    Carga.objects.create(
        usuario=usuario, anio=anio, personas=len(plan["nuevos"]),
        colegios=", ".join(sorted({curso.colegio.nombre for curso, _ in plan["nuevos"]})),
    )
    return len(plan["nuevos"])


def ejemplo(rbd, anio):
    """Una nómina ficticia con los casos que la carga distingue. Solo para desarrollo y demo."""
    nombres = ["Emilia", "Martín", "Antonia", "Tomás", "Sofía", "Lucas", "Isidora", "Benjamín", "Josefa", "Mateo"]
    apellidos = ["Rojas", "Pérez", "Muñoz", "Vidal", "Lagos", "González", "Fuentes", "Mora", "Araya", "Soto", "Reyes"]
    grados = [  # (tipo de enseñanza, grado, descripción)
        (10, 5, "2° nivel de Transición (Kínder)"), (110, 1, "1° básico"), (110, 3, "3° básico"),
        (110, 6, "6° básico"), (110, 8, "8° básico"), (310, 2, "2° medio"), (310, 4, "4° medio"),
    ]
    sin_retiro = date(1900, 1, 1)
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Nómina"
    hoja.append(COLUMNAS)
    for n in range(42):
        ensenanza, grado, descripcion = grados[n % len(grados)]
        run = 99100001 + n
        digito = digito_verificador(run)
        retiro = sin_retiro
        if n == 10:
            digito = "K" if digito != "K" else "0"  # un RUN mal escrito
        elif n in (15, 30):
            retiro = date(anio, 9, 15)
        elif n == 40:  # el mismo estudiante dos veces
            run, digito = 99100001 + 5, digito_verificador(99100001 + 5)
        hoja.append([
            anio, rbd, ensenanza, grado, descripcion, "A", run, digito, "F" if n % 2 == 0 else "M",
            nombres[n % 10], apellidos[n % 11], apellidos[(n * 3 + 1) % 11], f"Pasaje Ejemplo {100 + n}",
            "Comuna Ejemplo", "00000", f"familia{n + 1:02d}@ejemplo.invalid", None, "+56 9 0000 0000",
            date(anio - 5 - n % 7, 5, 15), 0, date(anio, 3, 2), retiro, 90 + n % 10, None,
        ])
    for celdas in hoja.iter_rows(min_row=2):
        for celda in celdas:
            if isinstance(celda.value, date):
                celda.number_format = "DD-MM-YYYY"
    for letra in "EMP":
        hoja.column_dimensions[letra].width = 28
    hoja.freeze_panes = "A2"
    salida = BytesIO()
    libro.save(salida)
    return salida.getvalue()
