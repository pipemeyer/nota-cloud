from django.conf import settings
from django.http import JsonResponse


def health(request):
    """Chequeo simple para balanceadores y monitoreo. No expone datos sensibles."""
    return JsonResponse(
        {
            "status": "ok",
            "installation": settings.BRAND["installation"],
        }
    )
