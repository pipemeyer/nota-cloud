"""El aviso semanal a nivel central: el reporte de la semana pasada ya está completo."""

from datetime import timedelta
from urllib.parse import urlencode

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from avisos.servicio import avisar

from . import permisos
from .models import Gestion


def avisar_reporte_semanal(sender, **kwargs):
    """Sale una vez por semana, desde el lunes. Lleva solo cifras: el detalle se ve al ingresar."""
    hoy = timezone.localdate()
    lunes = hoy - timedelta(days=hoy.weekday() + 7)
    domingo = lunes + timedelta(days=6)
    gestiones = Gestion.objects.filter(fecha__gte=lunes, fecha__lte=domingo)
    total = gestiones.count()
    if not total:
        return
    casos = gestiones.order_by().values("registro").distinct().count()
    avisar(
        get_user_model().objects.with_perm(
            permisos.VER_TODOS, include_superusers=False, backend="django.contrib.auth.backends.ModelBackend",
        ),
        clave=f"matricula-reporte:{lunes}",
        titulo="Reporte semanal de matrícula",
        texto=f"Del {lunes:%d-%m} al {domingo:%d-%m} se anotaron {total} gestiones con {casos} estudiantes.",
        destino=f"{reverse('matricula:reporte')}?{urlencode({'desde': lunes, 'hasta': domingo})}",
        correo=True,
    )
