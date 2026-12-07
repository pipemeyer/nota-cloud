from django.conf import settings


def brand(request):
    """Expone la marca de la instalación (NOTA_BRAND_*) a todas las plantillas como `brand`."""
    return {"brand": settings.BRAND}
