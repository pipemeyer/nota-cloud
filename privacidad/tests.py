from datetime import date

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from . import plazos
from .models import DatoPersonal, EventoSolicitud, Feriado, Sistema, Solicitud


class PlazosTests(TestCase):
    def test_dias_habiles_saltan_fin_de_semana_y_feriados(self):
        # Viernes 4 dic 2026 + 2 hábiles: lunes 7 y (martes 8 es feriado) miércoles 9.
        feriados = {date(2026, 12, 8)}
        self.assertEqual(plazos.sumar_dias_habiles(date(2026, 12, 4), 2, feriados), date(2026, 12, 9))

    def test_dias_habiles_sin_feriados(self):
        self.assertEqual(plazos.sumar_dias_habiles(date(2026, 12, 4), 2, set()), date(2026, 12, 8))


class SolicitudTests(TestCase):
    def crear(self, **kwargs):
        datos = dict(
            derecho=Solicitud.Derecho.ACCESO, titular_nombre="Titular Ficticio",
            titular_contacto="t@ejemplo.invalid", canal=Solicitud.Canal.CORREO,
            detalle="Prueba", fecha_ingreso=date(2026, 12, 1),
        )
        datos.update(kwargs)
        return Solicitud.objects.create(**datos)

    def test_plazo_general_30_dias_corridos(self):
        s = self.crear()
        self.assertEqual(s.fecha_limite, date(2026, 12, 31))
        self.assertTrue(s.folio.startswith("SOL-2026-"))
        self.assertEqual(s.eventos.count(), 1)

    def test_folios_correlativos(self):
        self.assertEqual(self.crear().folio, "SOL-2026-0001")
        self.assertEqual(self.crear().folio, "SOL-2026-0002")

    def test_prorroga_suma_30_dias_y_exige_motivo(self):
        s = self.crear()
        s.cambiar_estado(Solicitud.Estado.EN_REVISION)
        with self.assertRaises(ValidationError):
            s.cambiar_estado(Solicitud.Estado.PRORROGADA, "")
        s.cambiar_estado(Solicitud.Estado.PRORROGADA, "Falta información del proveedor.")
        s.refresh_from_db()
        self.assertTrue(s.prorrogada)
        self.assertEqual(s.fecha_limite, date(2027, 1, 30))

    def test_prorroga_solo_una_vez(self):
        s = self.crear()
        s.cambiar_estado(Solicitud.Estado.EN_REVISION)
        s.cambiar_estado(Solicitud.Estado.PRORROGADA, "Motivo")
        with self.assertRaises(ValidationError):
            s.cambiar_estado(Solicitud.Estado.PRORROGADA, "Otra vez")

    def test_bloqueo_dos_dias_habiles_sin_prorroga(self):
        Feriado.objects.create(fecha=date(2026, 12, 8), nombre="Feriado de prueba")
        s = self.crear(derecho=Solicitud.Derecho.BLOQUEO, fecha_ingreso=date(2026, 12, 4))
        self.assertEqual(s.fecha_limite, date(2026, 12, 9))
        s.cambiar_estado(Solicitud.Estado.EN_REVISION)
        with self.assertRaises(ValidationError):
            s.cambiar_estado(Solicitud.Estado.PRORROGADA, "Motivo")

    def test_respondida_no_se_reabre(self):
        s = self.crear()
        s.cambiar_estado(Solicitud.Estado.ACOGIDA, "Listo", fecha=date(2026, 12, 10))
        self.assertEqual(s.fecha_respuesta, date(2026, 12, 10))
        with self.assertRaises(ValidationError):
            s.cambiar_estado(Solicitud.Estado.EN_REVISION)
        self.assertEqual(EventoSolicitud.objects.filter(solicitud=s).count(), 2)

    def test_semaforo(self):
        s = self.crear()  # vence el 31-12-2026
        self.assertEqual(s.semaforo(hoy=date(2026, 12, 10)), "en_plazo")
        self.assertEqual(s.semaforo(hoy=date(2026, 12, 27)), "por_vencer")
        self.assertEqual(s.semaforo(hoy=date(2027, 1, 2)), "vencida")
        self.assertEqual(s.dias_atraso(hoy=date(2027, 1, 2)), 2)
        s.cambiar_estado(Solicitud.Estado.DENEGADA, "No procede", fecha=date(2027, 1, 5))
        self.assertEqual(s.semaforo(), "fuera_de_plazo")


class DatoPersonalTests(TestCase):
    def test_reservado_nunca_permite_ia(self):
        sistema = Sistema.objects.create(nombre="Archivo", tipo=Sistema.Tipo.PAPEL, area_responsable="Personas")
        dato = DatoPersonal(
            nombre="Licencias", titular=DatoPersonal.Titular.TRABAJADORES, finalidad="Prueba",
            sistema=sistema, nivel_acceso=DatoPersonal.NivelAcceso.RESERVADO, permite_ia=True,
        )
        with self.assertRaises(ValidationError):
            dato.full_clean()
        dato.save()
        self.assertFalse(dato.permite_ia)


class PantallasTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("cargar_datos_ficticios", stdout=open("/dev/null", "w"))
        cls.usuario = get_user_model().objects.create_user("revisor", password="clave-de-prueba-123")

    def test_requiere_sesion(self):
        respuesta = self.client.get(reverse("privacidad:inventario"))
        self.assertEqual(respuesta.status_code, 302)

    def test_listados_y_detalles(self):
        self.client.force_login(self.usuario)
        dato = DatoPersonal.objects.first()
        solicitud = Solicitud.objects.first()
        for url in [
            reverse("privacidad:inventario"),
            reverse("privacidad:inventario") + "?sensible=1&q=licencia",
            dato.get_absolute_url(),
            reverse("privacidad:solicitudes"),
            reverse("privacidad:solicitudes") + "?estado=todas",
            solicitud.get_absolute_url(),
        ]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_cambio_de_estado_desde_detalle(self):
        self.client.force_login(self.usuario)
        s = Solicitud.objects.filter(estado=Solicitud.Estado.RECIBIDA).exclude(derecho=Solicitud.Derecho.BLOQUEO).first()
        respuesta = self.client.post(s.get_absolute_url(), {"estado": "en_revision", "nota": "Revisando"})
        self.assertRedirects(respuesta, s.get_absolute_url())
        s.refresh_from_db()
        self.assertEqual(s.estado, Solicitud.Estado.EN_REVISION)
