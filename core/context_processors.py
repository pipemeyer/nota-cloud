from django.conf import settings


def brand(request):
    """Expone la marca de la instalación a todas las plantillas."""
    return {"brand": settings.BRAND}
