from datetime import timedelta
from io import StringIO
from smtplib import SMTPDataError, SMTPRecipientsRefused, SMTPServerDisconnected
from unittest import mock

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Aviso
from .servicio import avisar, revisar_plazos

CORREO = override_settings(
    CORREO_ACTIVO=True, URL_PUBLICA="https://nota.ejemplo.invalid",
    DEFAULT_FROM_EMAIL="Nota <avisos@ejemplo.invalid>",
)


def crear_usuario(nombre, email=""):
    return get_user_model().objects.create_user(nombre, email=email, password="clave-de-prueba-123")


def avisar_prueba(*usuarios, clave="prueba", correo=True):
    avisar(usuarios, clave=clave, titulo="Pasó algo", texto="Detalle.", destino="/privacidad/permisos/", correo=correo)


def procesar():
    call_command("procesar_avisos", stdout=StringIO())


class BandejaTests(TestCase):
    def setUp(self):
        self.ana, self.luis = crear_usuario("ana"), crear_usuario("luis")
        avisar_prueba(self.ana)
        self.aviso = Aviso.objects.get()

    def test_mismo_hecho_se_avisa_una_vez(self):
        avisar_prueba(self.ana, self.luis)
        self.assertEqual(Aviso.objects.filter(usuario=self.ana).count(), 1)
        self.assertEqual(Aviso.objects.filter(usuario=self.luis).count(), 1)

    def test_requiere_sesion(self):
        for url in [reverse("avisos:lista"), self.aviso.get_absolute_url()]:
            self.assertRedirects(self.client.get(url), f"{reverse('ingresar')}?next={url}")

    def test_abrir_marca_leido_y_lleva_al_destino(self):
        self.client.force_login(self.ana)
        self.assertContains(self.client.get(reverse("avisos:lista")), "sin leer")
        self.assertRedirects(self.client.get(self.aviso.get_absolute_url()), "/privacidad/permisos/")
        self.aviso.refresh_from_db()
        self.assertIsNotNone(self.aviso.leido)
        self.assertNotContains(self.client.get(reverse("avisos:lista")), "sin leer")

    def test_no_se_ven_ni_se_tocan_avisos_de_otros(self):
        self.client.force_login(self.luis)
        self.assertNotContains(self.client.get(reverse("avisos:lista")), "Pasó algo")
        self.assertEqual(self.client.get(self.aviso.get_absolute_url()).status_code, 404)
        self.client.post(reverse("avisos:leer_todos"))
        self.aviso.refresh_from_db()
        self.assertIsNone(self.aviso.leido)

    def test_leer_todos_solo_por_post(self):
        self.client.force_login(self.ana)
        self.assertEqual(self.client.get(reverse("avisos:leer_todos")).status_code, 405)
        self.client.post(reverse("avisos:leer_todos"))
        self.assertFalse(Aviso.objects.filter(leido=None).exists())


@CORREO
class CorreoTests(TestCase):
    def setUp(self):
        self.ana = crear_usuario("ana", "ana@ejemplo.invalid")

    def estado(self):
        return Aviso.objects.get(usuario=self.ana).correo

    def test_se_envia_una_sola_vez_y_con_enlace(self):
        avisar_prueba(self.ana)
        self.assertEqual(len(mail.outbox), 0)
        procesar()
        procesar()
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["ana@ejemplo.invalid"])
        enlace = f"https://nota.ejemplo.invalid{Aviso.objects.get().get_absolute_url()}"
        self.assertIn(enlace, mail.outbox[0].body)
        self.assertEqual(self.estado(), Aviso.Correo.ENVIADO)

    def test_no_se_envia_sin_direccion_ni_con_correo_apagado(self):
        avisar_prueba(crear_usuario("sin-correo"))
        with self.settings(CORREO_ACTIVO=False):
            avisar_prueba(self.ana)
        procesar()  # encenderlo después no manda lo acumulado
        self.assertEqual(len(mail.outbox), 0)

    def test_cuenta_desactivada_no_recibe_correo(self):
        avisar_prueba(self.ana)
        self.ana.is_active = False
        self.ana.save()
        procesar()
        self.assertEqual(len(mail.outbox), 0)

    def test_servidor_caido_se_reintenta(self):
        avisar_prueba(self.ana)
        with mock.patch("avisos.servicio.send_mail", side_effect=SMTPServerDisconnected):
            with self.assertRaises(CommandError):
                procesar()
        self.assertEqual(self.estado(), Aviso.Correo.PENDIENTE)
        procesar()
        self.assertEqual(self.estado(), Aviso.Correo.ENVIADO)

    def test_un_mensaje_rechazado_no_frena_al_resto_ni_registra_la_direccion(self):
        avisar_prueba(self.ana, crear_usuario("luis", "luis@ejemplo.invalid"))
        error = SMTPDataError(554, b"rechazado ana@ejemplo.invalid")
        with mock.patch("avisos.servicio.send_mail", side_effect=[error, 1]):
            with self.assertLogs("avisos.servicio", "WARNING") as registro:
                procesar()
        self.assertEqual(self.estado(), Aviso.Correo.FALLIDO)
        self.assertEqual(Aviso.objects.filter(correo=Aviso.Correo.ENVIADO).count(), 1)
        self.assertNotIn("ana@", "".join(registro.output))

    def test_rechazo_temporal_se_reintenta_y_definitivo_no(self):
        for codigo, esperado in [(450, Aviso.Correo.PENDIENTE), (550, Aviso.Correo.FALLIDO)]:
            for error in [SMTPDataError(codigo, b"x"), SMTPRecipientsRefused({"ana@ejemplo.invalid": (codigo, b"x")})]:
                with self.subTest(codigo=codigo, error=type(error).__name__):
                    Aviso.objects.all().delete()
                    avisar_prueba(self.ana)
                    with mock.patch("avisos.servicio.send_mail", side_effect=error):
                        with self.assertLogs("avisos.servicio", "WARNING"):
                            procesar()
                    self.assertEqual(self.estado(), esperado)

    def test_tras_24_horas_se_descarta(self):
        avisar_prueba(self.ana)
        Aviso.objects.update(creado=timezone.now() - timedelta(hours=25))
        procesar()
        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(self.estado(), Aviso.Correo.FALLIDO)

    def test_falla_de_un_modulo_no_frena_el_correo(self):
        def falla(**kwargs):
            raise RuntimeError("prueba")

        avisar_prueba(self.ana)
        revisar_plazos.connect(falla)
        self.addCleanup(revisar_plazos.disconnect, falla)
        with self.assertLogs("avisos", "ERROR"), self.assertRaises(CommandError):
            procesar()
        self.assertEqual(len(mail.outbox), 1)


class CuentaBloqueadaTests(TestCase):
    def test_avisa_al_dueno_una_vez_al_dia(self):
        ana = crear_usuario("ana", "ana@ejemplo.invalid")
        for usuario in ["ana", "no-existe"]:
            for _ in range(7):
                self.client.post(reverse("ingresar"), {"username": usuario, "password": "mala"})
        self.assertEqual(Aviso.objects.get().usuario, ana)
