import importlib
import os
from unittest import mock

from django.conf import settings
from django.test import TestCase, override_settings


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

    @override_settings(BRAND={"name": "Marca Prueba", "installation": "x", "primary_color": "#000", "logo_url": ""})
    def test_marca_disponible_en_plantillas(self):
        from django.template import RequestContext, Template
        from django.test import RequestFactory

        request = RequestFactory().get("/")
        html = Template("{{ brand.name }}").render(RequestContext(request))
        self.assertEqual(html, "Marca Prueba")


class IngresoTests(TestCase):
    def test_usuario_sin_admin_puede_ingresar(self):
        from django.contrib.auth import get_user_model

        get_user_model().objects.create_user("persona", password="clave-de-prueba-123")
        respuesta = self.client.post("/cuenta/ingresar/", {"username": "persona", "password": "clave-de-prueba-123"})
        self.assertRedirects(respuesta, "/", fetch_redirect_response=False)
        self.assertRedirects(self.client.get("/"), "/privacidad/permisos/")
        self.assertEqual(self.client.post("/cuenta/salir/").status_code, 302)

    def test_sin_sesion_redirige_al_ingreso(self):
        respuesta = self.client.get("/privacidad/inventario/")
        self.assertRedirects(respuesta, "/cuenta/ingresar/?next=/privacidad/inventario/", fetch_redirect_response=False)
