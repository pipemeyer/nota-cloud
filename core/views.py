from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect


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
    return redirect("privacidad:matriz_permisos")
