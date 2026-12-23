from urllib.parse import urlencode

from django.conf import settings
from django.shortcuts import redirect
from django.urls import reverse


class SegundoFactorMiddleware:
    """Con SEGUNDO_FACTOR activo, una sesión que solo pasó la clave no llega a
    ninguna pantalla (tampoco al admin) hasta ingresar el código."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if (
            settings.SEGUNDO_FACTOR
            and request.user.is_authenticated
            and not request.user.is_verified()
            and request.path not in (reverse("segundo_factor"), reverse("salir"), reverse("salud"))
        ):
            parametros = urlencode({"next": request.get_full_path()}) if request.method == "GET" else ""
            return redirect(f"{reverse('segundo_factor')}?{parametros}" if parametros else "segundo_factor")
        return self.get_response(request)
