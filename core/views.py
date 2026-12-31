from base64 import b32encode

import qrcode
import qrcode.image.svg
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.safestring import mark_safe
from django.views.decorators.cache import never_cache
from django_otp import login as otp_login
from django_otp.plugins.otp_totp.models import TOTPDevice

from .forms import CodigoForm


def health(request):
    """Chequeo simple para balanceadores y monitoreo. No expone datos sensibles."""
    return JsonResponse(
        {
            "status": "ok",
            "installation": settings.BRAND["installation"],
        }
    )


@login_required
def inicio(request):
    """Lleva a la primera sección que el usuario puede ver."""
    if request.user.has_perm("privacidad.view_solicitud"):
        return redirect("privacidad:solicitudes")
    if request.user.has_perm("privacidad.view_datopersonal"):
        return redirect("privacidad:inventario")
    if request.user.has_perm("matricula.view_registro"):
        # Quien hace el seguimiento parte por sus casos; nivel central, por el resumen de la red.
        gestiona = request.user.has_perm("matricula.gestionar_registro")
        ve_todos = request.user.has_perm("matricula.ver_todos_los_colegios")
        return redirect("matricula:trabajo" if gestiona and not ve_todos else "matricula:resumen")
    return redirect("privacidad:matriz_permisos")


def _codigo_qr(texto):
    imagen = qrcode.make(texto, image_factory=qrcode.image.svg.SvgPathImage, box_size=12)
    return mark_safe(imagen.to_string(encoding="unicode"))


@never_cache
@login_required
def segundo_factor(request):
    """Pide el código de la aplicación. La primera vez, muestra el QR para registrarla.

    Si alguien pierde su teléfono, un superusuario borra su dispositivo en el
    admin y la persona vuelve a registrarse en el próximo ingreso.
    """
    destino = request.POST.get("next") or request.GET.get("next", "")
    if not url_has_allowed_host_and_scheme(destino, {request.get_host()}, request.is_secure()):
        destino = "inicio"
    if not settings.SEGUNDO_FACTOR or request.user.is_verified():
        return redirect(destino)

    with transaction.atomic():
        # Dos pestañas a la vez no deben registrar dos dispositivos.
        get_user_model().objects.select_for_update().get(pk=request.user.pk)
        dispositivo = TOTPDevice.objects.filter(user=request.user, confirmed=True).first()
        registrando = dispositivo is None
        if registrando:
            dispositivo, _ = TOTPDevice.objects.get_or_create(
                user=request.user, confirmed=False, defaults={"name": "Aplicación de códigos"},
            )

    form = CodigoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        # verify_token rechaza códigos repetidos y espacia los intentos fallidos.
        if dispositivo.verify_token(form.cleaned_data["codigo"]):
            if registrando:
                dispositivo.confirmed = True
                dispositivo.save(update_fields=["confirmed"])
            otp_login(request, dispositivo)
            return redirect(destino)
        form.add_error("codigo", "Código incorrecto. Espera el siguiente código y vuelve a intentar.")

    return render(request, "core/segundo_factor.html", {
        "form": form,
        "next": destino if destino != "inicio" else "",
        "registrando": registrando,
        "qr": _codigo_qr(dispositivo.config_url) if registrando else None,
        "clave_manual": b32encode(dispositivo.bin_key).decode() if registrando else None,
    })
