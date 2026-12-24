"""Carga datos ficticios para revisar el módulo con el equipo.

Ningún nombre, correo ni registro corresponde a personas reales. Los sistemas y
roles son genéricos: se reemplazan por los reales cuando termine el levantamiento.

Además crea los grupos de acceso por defecto (ver permisos.py). Con
--usuarios-demo crea una cuenta ficticia por grupo, con clave aleatoria que se
muestra una sola vez, para recorrer el módulo con cada rol.

Uso:  python manage.py cargar_datos_ficticios [--borrar] [--usuarios-demo]
"""

import os
import secrets
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from avisos.models import Aviso
from privacidad import avisos
from privacidad.permisos import asegurar_roles
from privacidad.models import (
    DatoPersonal, EventoSolicitud, Feriado, Rol, Sistema, Solicitud,
)

SISTEMAS = [
    ("Planilla de personal", Sistema.Tipo.PLANILLA, "Personas", "Carpeta compartida del área"),
    ("Software de remuneraciones", Sistema.Tipo.SOFTWARE, "Personas", "Proveedor externo (por confirmar)"),
    ("Archivo físico de personal", Sistema.Tipo.PAPEL, "Personas", "Oficina central, mueble con llave"),
    ("Correo corporativo", Sistema.Tipo.CORREO, "Tecnología", "Proveedor de correo en la nube"),
    ("Registro de clientes", Sistema.Tipo.SOFTWARE, "Comercial", "Proveedor externo (por confirmar)"),
    ("Registro de transportistas", Sistema.Tipo.PLANILLA, "Operaciones", "Carpeta compartida del área"),
]

ROLES = [
    "Gerencia general", "Personas", "Prevención de riesgos", "Operaciones",
    "Comercial", "Finanzas", "Encargado de datos", "Abogado",
]

# (dato, titular, finalidad, base, sistema, roles, sensible, nivel, ia, conservación)
T, B, N = DatoPersonal.Titular, DatoPersonal.BaseLicitud, DatoPersonal.NivelAcceso
DATOS = [
    ("Nombre y RUT", T.TRABAJADORES, "Identificar al trabajador en contrato, remuneraciones y registros legales.",
     B.CONTRATO, "Planilla de personal", ["Personas", "Finanzas", "Gerencia general"], False, N.COMUN, True,
     "5 años desde el término del contrato"),
    ("Domicilio y teléfono", T.TRABAJADORES, "Contactar al trabajador y enviar comunicaciones laborales.",
     B.CONTRATO, "Planilla de personal", ["Personas"], False, N.COMUN, False,
     "Mientras dure la relación laboral"),
    ("Cuenta bancaria", T.TRABAJADORES, "Pagar remuneraciones.",
     B.CONTRATO, "Software de remuneraciones", ["Finanzas"], False, N.COMUN, False,
     "5 años desde el último pago"),
    ("Licencias médicas", T.TRABAJADORES, "Tramitar licencias y calcular remuneraciones del período.",
     B.OBLIGACION_LEGAL, "Archivo físico de personal", ["Personas"], True, N.RESERVADO, False,
     "Por definir con el abogado"),
    ("Exámenes preocupacionales", T.TRABAJADORES, "Verificar aptitud para cargos con exigencias de salud.",
     B.OBLIGACION_LEGAL, "Archivo físico de personal", ["Prevención de riesgos"], True, N.RESERVADO, False,
     "Por definir con el abogado"),
    ("Afiliación a AFP e isapre", T.TRABAJADORES, "Pagar cotizaciones previsionales y de salud.",
     B.OBLIGACION_LEGAL, "Software de remuneraciones", ["Finanzas", "Personas"], False, N.TERCEROS, False,
     "5 años desde el término del contrato"),
    ("Currículum y referencias", T.POSTULANTES, "Evaluar postulaciones a cargos abiertos.",
     B.CONSENTIMIENTO, "Correo corporativo", ["Personas", "Gerencia general"], False, N.COMUN, True,
     "6 meses desde el cierre del proceso"),
    ("Nombre, RUT y correo de contacto", T.CLIENTES, "Emitir facturas y coordinar servicios.",
     B.CONTRATO, "Registro de clientes", ["Comercial", "Finanzas"], False, N.COMUN, True,
     "6 años por obligaciones tributarias"),
    ("Historial de servicios contratados", T.CLIENTES, "Atender al cliente y preparar propuestas.",
     B.INTERES_LEGITIMO, "Registro de clientes", ["Comercial"], False, N.COMUN, True,
     "Por definir"),
    ("Licencia de conducir", T.TRANSPORTISTAS, "Verificar que el conductor está habilitado.",
     B.OBLIGACION_LEGAL, "Registro de transportistas", ["Operaciones", "Prevención de riesgos"], False, N.COMUN, False,
     "Mientras preste servicios"),
    ("Certificado de antecedentes", T.TRANSPORTISTAS, "Evaluar la contratación del servicio.",
     B.POR_DEFINIR, "Registro de transportistas", ["Operaciones"], True, N.RESERVADO, False,
     "Por definir con el abogado"),
    ("Datos de contacto del representante", T.PROVEEDORES, "Coordinar compras y pagos.",
     B.CONTRATO, "Correo corporativo", ["Finanzas", "Operaciones"], False, N.COMUN, True,
     "Mientras dure la relación comercial"),
]

# Cuentas de revisión: (usuario, grupo, roles del inventario que ejerce, acceso al admin).
# El revisor ejerce «Personas»: ve las licencias médicas, pero no los exámenes
# preocupacionales (Prevención de riesgos) ni los antecedentes (Operaciones).
USUARIOS_DEMO = [
    ("demo.encargado", "Encargado de datos", ["Encargado de datos"], True),
    ("demo.revisor", "Revisor de solicitudes", ["Personas"], False),
    ("demo.consulta", "Consulta", [], False),
]

FERIADOS_EJEMPLO = [
    (date(2026, 12, 8), "Inmaculada Concepción"),
    (date(2026, 12, 25), "Navidad"),
    (date(2027, 1, 1), "Año Nuevo"),
]


class Command(BaseCommand):
    help = "Carga datos ficticios del inventario y solicitudes para revisión."

    def add_arguments(self, parser):
        parser.add_argument("--borrar", action="store_true", help="Borra el inventario y las solicitudes antes de cargar.")
        parser.add_argument(
            "--usuarios-demo", action="store_true",
            help="Crea o actualiza una cuenta ficticia por grupo, con clave aleatoria. Solo para revisión.",
        )

    @transaction.atomic
    def handle(self, *args, borrar=False, usuarios_demo=False, **options):
        asegurar_roles()
        if borrar:
            Aviso.objects.filter(clave__startswith="privacidad:").delete()
            EventoSolicitud.objects.all().delete()
            Solicitud.objects.all().delete()
            DatoPersonal.objects.all().delete()
            Sistema.objects.all().delete()
            Rol.objects.all().delete()
        elif Solicitud.objects.exists() or DatoPersonal.objects.exists():
            self.stderr.write("Ya hay datos. Usa --borrar para reemplazarlos.")
            if usuarios_demo:
                self._crear_usuarios_demo({r.nombre: r for r in Rol.objects.all()})
            return

        for fecha, nombre in FERIADOS_EJEMPLO:
            Feriado.objects.get_or_create(fecha=fecha, defaults={"nombre": nombre})

        sistemas = {
            nombre: Sistema.objects.create(nombre=nombre, tipo=tipo, area_responsable=area, ubicacion=ubic)
            for nombre, tipo, area, ubic in SISTEMAS
        }
        roles = {nombre: Rol.objects.create(nombre=nombre) for nombre in ROLES}
        datos = []
        for nombre, titular, finalidad, base, sistema, con_acceso, sensible, nivel, ia, conservacion in DATOS:
            dato = DatoPersonal.objects.create(
                nombre=nombre, titular=titular, finalidad=finalidad, base_licitud=base,
                sistema=sistemas[sistema], es_sensible=sensible, nivel_acceso=nivel,
                permite_ia=ia, plazo_conservacion=conservacion,
            )
            dato.roles_con_acceso.set([roles[r] for r in con_acceso])
            datos.append(dato)

        # Antes de las solicitudes, para que las cuentas demo reciban sus avisos.
        if usuarios_demo:
            self._crear_usuarios_demo(roles)

        hoy = timezone.localdate()
        D, E = Solicitud.Derecho, Solicitud.Estado
        # (derecho, días atrás, datos, pasos [(estado, nota, días después del ingreso)])
        casos = [
            (D.ACCESO, 3, [0, 1, 2], [(E.EN_REVISION, "Se piden los registros al área de Personas.", 1)]),
            (D.RECTIFICACION, 27, [1], [(E.EN_REVISION, "Pendiente confirmar el nuevo domicilio.", 2)]),
            (D.SUPRESION, 34, [6], [(E.EN_REVISION, "", 3)]),
            (D.PORTABILIDAD, 40, [7, 8], [
                (E.EN_REVISION, "", 2),
                (E.PRORROGADA, "El proveedor del registro de clientes no ha entregado la exportación.", 25),
            ]),
            (D.BLOQUEO, 0, [3], []),
            (D.OPOSICION, 12, [8], []),
            (D.ACCESO, 50, [0, 2], [
                (E.EN_REVISION, "", 1),
                (E.ACOGIDA, "Se envió copia de los datos por correo.", 18),
            ]),
            (D.SUPRESION, 70, [9, 10], [
                (E.EN_REVISION, "", 4),
                (E.DENEGADA, "Los datos deben conservarse mientras el titular preste servicios.", 33),
            ]),
        ]
        for n, (derecho, atras, indices, pasos) in enumerate(casos, start=1):
            ingreso = hoy - timedelta(days=atras)
            solicitud = Solicitud.objects.create(
                derecho=derecho,
                titular_nombre=f"Titular Ficticio {n:02d}",
                titular_contacto=f"titular{n:02d}@ejemplo.invalid",
                canal=[Solicitud.Canal.CORREO, Solicitud.Canal.FORMULARIO, Solicitud.Canal.PRESENCIAL][n % 3],
                detalle=f"Solicitud de prueba de {derecho.label.lower()}.",
                fecha_ingreso=ingreso,
            )
            solicitud.datos.set([datos[i] for i in indices])
            if atras < 5:  # las antiguas ya no son novedad
                avisos.solicitud_nueva(solicitud)
            for estado, nota, dias in pasos:
                solicitud.cambiar_estado(estado, nota, fecha=ingreso + timedelta(days=dias))
        avisos.revisar_plazos()

        self.stdout.write(self.style.SUCCESS(
            f"Cargados {len(sistemas)} sistemas, {len(roles)} roles, {len(datos)} datos y {len(casos)} solicitudes ficticias."
        ))

    def _crear_usuarios_demo(self, roles):
        User = get_user_model()
        for usuario, grupo, roles_inventario, es_staff in USUARIOS_DEMO:
            # NOTA_DEMO_CLAVE fija una clave común para una demo publicada, así no
            # queda impresa en los registros del servidor.
            clave = os.environ.get("NOTA_DEMO_CLAVE") or secrets.token_urlsafe(12)
            cuenta, _ = User.objects.get_or_create(username=usuario)
            cuenta.set_password(clave)
            cuenta.is_staff = es_staff
            cuenta.save()
            cuenta.groups.set([Group.objects.get(name=grupo)])
            cuenta.roles_privacidad.set([roles[r] for r in roles_inventario if r in roles])
            if os.environ.get("NOTA_DEMO_CLAVE"):
                self.stdout.write(f"  {usuario} ({grupo}) · clave: la de NOTA_DEMO_CLAVE")
            else:
                self.stdout.write(f"  {usuario} ({grupo}) · clave: {clave}")
        if not os.environ.get("NOTA_DEMO_CLAVE"):
            self.stdout.write("Guarda estas claves: no se vuelven a mostrar.")
