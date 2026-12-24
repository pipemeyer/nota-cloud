from django.utils.functional import SimpleLazyObject


def avisos(request):
    """Cantidad de avisos sin leer, para el menú. Solo consulta si la plantilla la usa."""
    usuario = getattr(request, "user", None)
    if usuario is None or not usuario.is_authenticated:
        return {}
    return {"avisos_sin_leer": SimpleLazyObject(lambda: usuario.avisos.filter(leido=None).count())}
