"""Carga colegios, estudiantes y gestiones ficticios para revisar Matrícula.

Crea los grupos de acceso y, con --usuarios-demo, una cuenta por grupo. Con
--borrar elimina antes TODA la matrícula, así que solo corre en desarrollo o demo.

Uso:  python manage.py cargar_matricula_ficticia [--borrar] [--usuarios-demo]
"""

import os
import random
import secrets
from datetime import date, timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from matricula.models import Carga, Colegio, Curso, Descarga, Etapa, Gestion, Registro
from matricula.permisos import asegurar_roles

T, V, E, D, C = Registro.Tipo, Registro.Via, Registro.Estado, Registro.Destino, Registro.Causa

NOMBRES = ["Emilia", "Martín", "Antonia", "Tomás", "Sofía", "Lucas", "Isidora", "Benjamín", "Josefa", "Mateo"]
APELLIDOS = ["Rojas", "Pérez", "Muñoz", "Vidal", "Lagos", "González", "Fuentes", "Mora", "Araya", "Soto"]
COLEGIOS = ["Alerce", "Arrayán", "Boldo", "Canelo", "Coihue", "Lenga", "Maitén", "Mañío", "Peumo", "Quillay"]
NIVELES = [1, 3, 6, 9, 11, 13]
ANIO = 2027
# Años anteriores inventados: salidas por colegio, y cuánto se aparta de la tendencia cada año y nivel.
SALIDAS = {2023: 22, 2024: 17, 2025: 20, 2026: 14}
AJUSTE_ANIO = {2023: 0, 2024: 1.5, 2025: -1, 2026: 0.5}
AJUSTE_NIVEL = {1: 3, 3: 2, 6: -1, 9: 0, 11: -3, 13: -1}

# (etapa, paso de la línea de tiempo, desde, hasta, oficial, qué toca hacer). Las oficiales son del
# calendario SAE 2027 (Diario Oficial, 19-03-2026), zona de O'Higgins a Los Lagos. Las internas
# siguen la propuesta del cliente; sus días exactos son de ejemplo.
P = Etapa.Paso
ETAPAS = [
    ("Reporte de cupos", P.CUPOS, date(2026, 5, 4), date(2026, 6, 11), True, "Informa a Mineduc los cupos por nivel."),
    ("Postulación principal", P.POSTULACION, date(2026, 8, 4), date(2026, 8, 27), True,
     "Orienta a las familias para que postulen en el SAE."),
    ("Resultados y respuesta de las familias", P.POSTULACION, date(2026, 10, 15), date(2026, 10, 21), True,
     "Llama a los asignados para que acepten su vacante."),
    ("Resultados de listas de espera", P.POSTULACION, date(2026, 10, 28), date(2026, 10, 29), True,
     "Llama a quienes obtuvieron vacante en la lista de espera."),
    ("Postulación complementaria", P.POSTULACION, date(2026, 11, 10), date(2026, 11, 17), True,
     "Avisa a las familias sin colegio que aún pueden postular."),
    ("Resultados complementarios", P.POSTULACION, date(2026, 12, 1), date(2026, 12, 3), True,
     "Recibe la lista de asignados y prepara la matrícula."),
    ("Matrícula de antiguos y asignados por SAE", P.MATRICULA, date(2026, 12, 9), date(2026, 12, 22), True,
     "Matricula a los asignados dentro del plazo: después pierden su vacante."),
    ("Anótate en la Lista: repitentes", P.ANOTATE, date(2026, 12, 9), date(2026, 12, 10), True,
     "Recibe a los repitentes que pidieron vacante."),
    ("Anótate en la Lista: estudiantes sin asignación", P.ANOTATE, date(2026, 12, 11), date(2026, 12, 15), True,
     "Recibe a los estudiantes sin asignación que pidieron vacante."),
    ("Anótate en la Lista: público general", P.ANOTATE, date(2026, 12, 16), None, True,
     "Llama a las familias anotadas: tienen 2 días hábiles para responder."),
    ("Solicitud de reducción de cupos", "", date(2026, 12, 21), date(2027, 1, 29), True,
     "Decide con el director si se pide reducir cupos."),
    ("Entrega de pendientes al nivel central", "", date(2026, 12, 28), date(2026, 12, 31), False,
     "Deja cada caso con situación, contacto y próxima acción."),
    ("Seguimiento de verano", "", date(2027, 1, 1), date(2027, 2, 28), False,
     "El nivel central contacta a las familias pendientes."),
    ("Retorno de pendientes al colegio", P.RETORNO, date(2027, 3, 1), date(2027, 3, 31), False,
     "Retoma los casos hasta matricular o cerrar con su motivo."),
]

# Cuentas de revisión: (usuario, grupo, cuántos colegios ve por asignación).
USUARIOS_DEMO = [
    ("demo.admision", "Encargado de admisión", 1),
    ("demo.direccion", "Dirección de colegio", 1),
    ("demo.central", "Matrícula nivel central", 0),
]

NOTAS = {
    E.CONTACTADO: "Se explicó el proceso y los plazos. La familia responderá esta semana.",
    E.INDECISION: "Pide conversar antes de decidir.",
    E.VISITA: "Quiere conocer el colegio.",
    E.ORIENTADO_SAE: "Se le explicó cómo inscribirse en Anótate en la Lista.",
    E.RESERVA: "Confirma que sigue. Falta que venga a firmar.",
    E.FALTAN_DOCUMENTOS: "Se envió la lista de documentos que faltan.",
    E.MATRICULADO: "Entregó los documentos y firmó.",
    E.RENOVADO: "Firmó la renovación.",
    E.CASO_BORDE: "Antecedente de ejemplo que solo debe leer Dirección.",
    E.CIERRE_SOLICITADO: "La familia confirma que se cambia.",
    E.NO_CONTINUA: "Avisa que no seguirá.",
    E.DESISTIO: "Avisa que no tomará el cupo.",
    E.RETIRADO: "Firmó el retiro.",
}
ACCIONES = {
    E.CONTACTADO: "Volver a llamar", E.INDECISION: "Agendar entrevista", E.VISITA: "Recibir a la familia",
    E.ORIENTADO_SAE: "Revisar si se inscribió", E.RESERVA: "Citar a firmar", E.FALTAN_DOCUMENTOS: "Recibir documentos",
    E.CASO_BORDE: "Definir solución y plazo",
}


class Command(BaseCommand):
    help = "Carga matrícula ficticia para revisión."

    def add_arguments(self, parser):
        parser.add_argument("--borrar", action="store_true", help="Borra toda la matrícula antes de cargar.")
        parser.add_argument("--usuarios-demo", action="store_true", help="Crea una cuenta ficticia por grupo.")

    @transaction.atomic
    def handle(self, *args, borrar=False, usuarios_demo=False, **options):
        if settings.BRAND["installation"] not in ("dev", "demo"):
            raise CommandError("Solo corre con NOTA_INSTALLATION=dev o demo: carga y borra datos de prueba.")
        if usuarios_demo and settings.BRAND["installation"] == "demo" and not os.environ.get("NOTA_DEMO_CLAVE"):
            # Las claves al azar se muestran en pantalla: en un servidor quedarían en sus registros.
            raise CommandError("En la demo publicada, define NOTA_DEMO_CLAVE para crear las cuentas.")
        asegurar_roles()
        if borrar:
            for modelo in (Gestion, Registro, Curso, Colegio, Descarga, Carga, Etapa):
                modelo.objects.all().delete()
            get_user_model().objects.filter(username="demo.matricula").delete()  # hoy es demo.admision
        elif Colegio.objects.exists():
            raise CommandError("Ya hay datos. Usa --borrar para reemplazarlos.")

        self.azar = random.Random(2027)  # siempre los mismos datos
        self.hoy = timezone.localdate()
        colegios = [
            Colegio.objects.create(nombre=f"Colegio Ficticio {x}", rbd=90001 + i) for i, x in enumerate(COLEGIOS)
        ]
        Etapa.objects.bulk_create(
            Etapa(anio=ANIO, nombre=nombre, paso=paso, desde=desde, hasta=hasta, que_hacer=que_hacer, oficial=oficial)
            for nombre, paso, desde, hasta, oficial, que_hacer in ETAPAS
        )
        self.registros, self.gestiones = [], []
        for n, colegio in enumerate(colegios):
            # Quien anotó las gestiones de ejemplo de este colegio; no puede ingresar.
            self.autor, _ = get_user_model().objects.get_or_create(
                username=f"admision.{COLEGIOS[n].lower()}", defaults={"password": "!", "is_active": False},
            )
            self.por_curso = self.azar.randint(18, 34)  # para que los colegios no se vean iguales
            self.tendencia = self.azar.uniform(-1.2, 2.2)  # estudiantes por curso que gana (o pierde) cada año
            for anio in range(ANIO - 4, ANIO):
                self._anio_cerrado(colegio, anio, salidas=SALIDAS[anio] - n)
            self._proceso_actual(colegio)
        Registro.objects.bulk_create(self.registros)
        Gestion.objects.bulk_create(self.gestiones)
        self.stdout.write(self.style.SUCCESS(
            f"Cargados {len(colegios)} colegios, {len(self.registros)} registros y {len(self.gestiones)} gestiones ficticias."
        ))
        if usuarios_demo:
            self._cuentas(colegios)

    def _registro(self, curso, tipo, via, estado, dias=None, destino="", causa=""):
        """dias: hace cuánto fue el último contacto. Sin dias, no hay gestiones."""
        apellido = self.azar.choice(APELLIDOS)
        n = len(self.registros) + 1
        registro = Registro(
            curso=curso, tipo=tipo, via=via, estado=estado, destino=destino, causa=causa,
            estudiante=f"{self.azar.choice(NOMBRES)} {apellido} {self.azar.choice(APELLIDOS)}",
            apoderado=f"Apoderado {apellido} {n:03d}", telefono="+56 9 0000 0000",
            correo=f"apoderado{n:03d}@ejemplo.invalid", rut=f"99{n:06d}-0",
            proxima_accion=ACCIONES.get(estado, ""),
            compromiso=self.hoy + timedelta(days=self.azar.randint(-2, 9)) if estado in ACCIONES else None,
            responsable=(
                Registro.Responsable.DIRECCION if estado in (E.CASO_BORDE, E.CIERRE_SOLICITADO)
                else Registro.Responsable.ADMISION
            ),
        )
        if estado in Registro.ESTADOS_LOGRADOS:
            registro.respaldo = f"MAT-{curso.anio}-{n:04d}"
            registro.fecha_matricula = self.hoy - timedelta(days=dias)
        self.registros.append(registro)
        if dias is not None:
            if curso.anio == ANIO:
                self._contactos_previos(registro, dias)
            self.gestiones.append(Gestion(
                registro=registro, usuario=self.autor, fecha=self.hoy - timedelta(days=dias),
                medio=self.azar.choice(Gestion.Medio.values), nota=NOTAS[estado], estado=estado,
            ))

    def _contactos_previos(self, registro, dias):
        """Entre cero y dos gestiones antes de la última, para que el historial cuente algo."""
        for i in range(self.azar.randint(0, 2), 0, -1):
            contesto = self.azar.random() < 0.6
            self.gestiones.append(Gestion(
                registro=registro, usuario=self.autor, fecha=self.hoy - timedelta(days=dias + i * 2),
                medio=self.azar.choice(Gestion.Medio.values) if contesto else Gestion.Medio.TELEFONO,
                nota=NOTAS[E.CONTACTADO] if contesto else "No contestó el teléfono.",
                estado=E.CONTACTADO if contesto else E.POR_CONTACTAR,
                detalle="" if contesto else Gestion.SIN_RESPUESTA,
            ))

    def _salida(self, curso, tipo, via, estado, dias):
        destino, causa = self.azar.choices([
            (D.OTRO_COLEGIO, C.DOMICILIO), (D.OTRO_COLEGIO, C.PROYECTO), (D.OTRO_COLEGIO, C.ECONOMICA),
            (D.OTRO_COLEGIO, C.DISTANCIA), (D.OTRO_COLEGIO, C.CONVIVENCIA), (D.EXAMENES_LIBRES, C.MODALIDAD),
            (D.SIN_INFORMAR, C.SIN_INFORMAR),
        ], weights=[6, 4, 4, 3, 2, 3, 1])[0]
        self._registro(curso, tipo, via, estado, dias, destino, causa)

    def _anio_cerrado(self, colegio, anio, salidas):
        """De los años anteriores se cargan la matrícula final por curso y las salidas, para los gráficos."""
        base = self.por_curso + 4 - self.tendencia * (ANIO - anio)
        cursos = [
            Curso.objects.create(
                colegio=colegio, anio=anio, nivel=n, letra="A",
                matricula_total=max(10, min(45, round(base + AJUSTE_ANIO[anio] + AJUSTE_NIVEL[n] + self.azar.randint(-2, 2)))),
            )
            for n in NIVELES
        ]
        for i in range(salidas):
            estado = E.RETIRADO if i % 5 in (1, 3) else E.NO_CONTINUA
            self._salida(self.azar.choice(cursos), T.CONTINUIDAD, V.VIGENTE, estado, (ANIO - anio) * 365)

    def _proceso_actual(self, colegio):
        for i, nivel in enumerate(NIVELES):
            curso = Curso.objects.create(
                colegio=colegio, anio=ANIO, nivel=nivel, letra="A",
                vacantes=None if i == 4 else self.azar.randint(0, 8),
                vacantes_fecha=None if i == 4 else self.hoy - timedelta(days=4),
            )
            for _ in range(self.por_curso + self.azar.randint(-3, 3)):
                self._registro(curso, T.CONTINUIDAD, V.VIGENTE, E.RENOVADO, self.azar.randint(5, 30))
            for _ in range(self.azar.randint(2, 5)):
                self._registro(curso, T.NUEVO, V.SAE, E.MATRICULADO, self.azar.randint(5, 20))
            for estado in (E.INDECISION, E.RESERVA, E.FALTAN_DOCUMENTOS):
                for _ in range(self.azar.randint(0, 2)):
                    self._registro(curso, T.CONTINUIDAD, V.VIGENTE, estado, self.azar.randint(1, 25))
            self._registro(curso, T.CONTINUIDAD, V.VIGENTE, E.POR_CONTACTAR)
            self._registro(curso, T.NUEVO, V.SAE, E.POR_CONTACTAR)
            self._registro(curso, T.NUEVO, V.SAE, E.FALTAN_DOCUMENTOS, self.azar.randint(1, 15))
            self._registro(curso, T.NUEVO, V.ANOTATE, E.VISITA, self.azar.randint(1, 10))
            self._registro(curso, T.NUEVO, self.azar.choice([V.WEB, V.WEB, V.REDES, V.PUERTAS, V.RECOMENDACION]), E.ORIENTADO_SAE, self.azar.randint(1, 10))
            if i % 2:
                self._registro(curso, T.CONTINUIDAD, V.VIGENTE, E.CASO_BORDE, self.azar.randint(1, 10))
            else:
                self._salida(curso, T.NUEVO, V.SAE, E.CIERRE_SOLICITADO, self.azar.randint(1, 5))
            for _ in range(self.azar.randint(1, 3)):
                self._salida(curso, T.CONTINUIDAD, V.VIGENTE, E.NO_CONTINUA, self.azar.randint(3, 25))
            self._salida(curso, T.NUEVO, V.SAE, E.DESISTIO, self.azar.randint(3, 15))

    def _cuentas(self, colegios):
        fija = os.environ.get("NOTA_DEMO_CLAVE")
        for usuario, grupo, cuantos in USUARIOS_DEMO:
            clave = fija or secrets.token_urlsafe(12)
            cuenta, _ = get_user_model().objects.get_or_create(username=usuario)
            cuenta.set_password(clave)
            cuenta.save()
            cuenta.groups.set([Group.objects.get(name=grupo)])
            cuenta.colegios.set(colegios[:cuantos])
            self.stdout.write(f"  {usuario} ({grupo}) · clave: {'la de NOTA_DEMO_CLAVE' if fija else clave}")
