import importlib
import os
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django_otp.oath import totp
from django_otp.plugins.otp_totp.models import TOTPDevice


class SaludTests(TestCase):
    def test_salud_responde_ok(self):
        response = self.client.get("/salud/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
        self.assertEqual(response.json()["installation"], settings.BRAND["installation"])


class MarcaTests(TestCase):
    def _cargar_settings(self, **variables):
        with mock.patch.dict(os.environ, variables, clear=False):
            import nota.settings as modulo

            return importlib.reload(modulo)

    def tearDown(self):
        import nota.settings as modulo

        importlib.reload(modulo)

    def test_marca_desde_variables(self):
        s = self._cargar_settings(
            NOTA_BRAND_NAME="Marca Prueba",
            NOTA_BRAND_COLOR="#123456",
            NOTA_BRAND_LOGO_URL="https://ejemplo.invalid/logo.svg",
            NOTA_INSTALLATION="prueba",
        )
        self.assertEqual(
            s.BRAND,
            {
                "name": "Marca Prueba",
                "installation": "prueba",
                "primary_color": "#123456",
                "logo_url": "https://ejemplo.invalid/logo.svg",
            },
        )

    def test_variables_vacias_usan_valor_por_defecto(self):
        s = self._cargar_settings(NOTA_BRAND_NAME="", NOTA_BRAND_COLOR="")
        self.assertEqual(s.BRAND["name"], "Nota Cloud")
        self.assertEqual(s.BRAND["primary_color"], "#185FA5")

    def test_correo_apagado_sin_servidor_y_completo_al_activarlo(self):
        self.assertFalse(self._cargar_settings(NOTA_CORREO_HOST="").CORREO_ACTIVO)
        with self.assertRaises(RuntimeError):
            self._cargar_settings(NOTA_CORREO_HOST="smtp.ejemplo.invalid", NOTA_CORREO_USUARIO="")
        s = self._cargar_settings(
            NOTA_CORREO_HOST="smtp.ejemplo.invalid", NOTA_CORREO_USUARIO="u", NOTA_CORREO_CLAVE="c",
            NOTA_CORREO_REMITENTE="avisos@ejemplo.invalid", NOTA_URL_PUBLICA="https://nota.ejemplo.invalid/",
        )
        self.assertTrue(s.CORREO_ACTIVO)
        self.assertEqual(s.URL_PUBLICA, "https://nota.ejemplo.invalid")
        self.assertEqual((s.EMAIL_PORT, s.EMAIL_USE_TLS, s.EMAIL_USE_SSL), (587, True, False))
        s = self._cargar_settings(
            NOTA_CORREO_HOST="smtp.ejemplo.invalid", NOTA_CORREO_USUARIO="u", NOTA_CORREO_CLAVE="c",
            NOTA_CORREO_REMITENTE="avisos@ejemplo.invalid", NOTA_URL_PUBLICA="https://nota.ejemplo.invalid/",
            NOTA_CORREO_PUERTO="465",
        )
        self.assertEqual((s.EMAIL_USE_TLS, s.EMAIL_USE_SSL), (False, True))

    @override_settings(BRAND={"name": "Marca Prueba", "installation": "x", "primary_color": "#000", "logo_url": ""})
    def test_marca_disponible_en_plantillas(self):
        from django.template import RequestContext, Template
        from django.test import RequestFactory

        request = RequestFactory().get("/")
        html = Template("{{ brand.name }}").render(RequestContext(request))
        self.assertEqual(html, "Marca Prueba")


class IngresoTests(TestCase):
    def test_usuario_sin_admin_puede_ingresar(self):
        get_user_model().objects.create_user("persona", password="clave-de-prueba-123")
        respuesta = self.client.post("/cuenta/ingresar/", {"username": "persona", "password": "clave-de-prueba-123"})
        self.assertRedirects(respuesta, "/", fetch_redirect_response=False)
        self.assertRedirects(self.client.get("/"), "/privacidad/permisos/")
        self.assertEqual(self.client.post("/cuenta/salir/").status_code, 302)

    def test_sin_sesion_redirige_al_ingreso(self):
        respuesta = self.client.get("/privacidad/inventario/")
        self.assertRedirects(respuesta, "/cuenta/ingresar/?next=/privacidad/inventario/", fetch_redirect_response=False)


class LimiteDeIntentosTests(TestCase):
    def test_bloquea_tras_cinco_claves_malas(self):
        for url in ["/cuenta/ingresar/", "/admin/login/"]:
            with self.subTest(url=url):
                usuario = f"persona{url.count('admin')}"
                get_user_model().objects.create_user(usuario, password="clave-de-prueba-123", is_staff=True)
                for _ in range(4):
                    self.assertEqual(self.client.post(url, {"username": usuario, "password": "mala"}).status_code, 200)
                self.client.post(url, {"username": usuario, "password": "mala"})
                respuesta = self.client.post(url, {"username": usuario, "password": "clave-de-prueba-123"})
                self.assertContains(respuesta, "Ingreso bloqueado", status_code=429)
                self.assertNotIn("_auth_user_id", self.client.session)

    def test_bloqueo_no_afecta_a_otros(self):
        get_user_model().objects.create_user("otra", password="clave-de-prueba-123")
        for _ in range(6):
            self.client.post("/cuenta/ingresar/", {"username": "persona", "password": "mala"})
        respuesta = self.client.post("/cuenta/ingresar/", {"username": "otra", "password": "clave-de-prueba-123"})
        self.assertEqual(respuesta.status_code, 302)


@override_settings(SEGUNDO_FACTOR=True)
class SegundoFactorTests(TestCase):
    URL = "/cuenta/segundo-factor/"

    def setUp(self):
        self.usuario = get_user_model().objects.create_superuser("persona", password="clave-de-prueba-123")
        self.client.post("/cuenta/ingresar/", {"username": "persona", "password": "clave-de-prueba-123"})

    def codigo(self, dispositivo):
        return f"{totp(dispositivo.bin_key):06d}"

    def test_solo_con_clave_no_llega_a_ninguna_pantalla(self):
        for url in ["/", "/admin/", "/privacidad/permisos/"]:
            with self.subTest(url=url):
                respuesta = self.client.get(url)
                self.assertEqual(respuesta.status_code, 302)
                self.assertTrue(respuesta.url.startswith(self.URL))
        self.assertRedirects(self.client.post("/admin/"), self.URL)
        self.assertEqual(self.client.get("/salud/").status_code, 200)

    def test_registro_y_segundo_ingreso(self):
        self.assertContains(self.client.get(self.URL), "<svg")
        dispositivo = TOTPDevice.objects.get(user=self.usuario)
        self.assertFalse(dispositivo.confirmed)
        respuesta = self.client.post(self.URL, {"codigo": self.codigo(dispositivo), "next": "/admin/"})
        self.assertRedirects(respuesta, "/admin/")
        dispositivo.refresh_from_db()
        self.assertTrue(dispositivo.confirmed)

        self.client.post("/cuenta/salir/")
        self.client.post("/cuenta/ingresar/", {"username": "persona", "password": "clave-de-prueba-123"})
        respuesta = self.client.get(self.URL)
        self.assertNotContains(respuesta, "<svg")
        self.assertNotContains(respuesta, "clave-manual")
        self.assertEqual(self.client.get("/admin/").status_code, 302)

    def test_codigo_incorrecto_no_verifica(self):
        self.client.get(self.URL)
        dispositivo = TOTPDevice.objects.get(user=self.usuario)
        malo = f"{(int(self.codigo(dispositivo)) + 1) % 1000000:06d}"
        self.assertContains(self.client.post(self.URL, {"codigo": malo}), "Código incorrecto")
        self.assertEqual(self.client.get("/admin/").status_code, 302)

    def test_no_redirige_a_otro_sitio(self):
        self.client.get(self.URL)
        dispositivo = TOTPDevice.objects.get(user=self.usuario)
        respuesta = self.client.post(self.URL, {"codigo": self.codigo(dispositivo), "next": "https://ejemplo.invalid/"})
        self.assertRedirects(respuesta, "/", fetch_redirect_response=False)
