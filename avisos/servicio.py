"""Crear avisos y mandar los que van por correo.

Los correos no salen desde la pantalla que origina el aviso: quedan pendientes y
los manda `procesar_avisos`. Así una falla del correo no frena el trabajo de nadie
y se reintenta sola.
"""

import logging
from datetime import timedelta
from smtplib import SMTPDataError, SMTPRecipientsRefused

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db import transaction
from django.dispatch import Signal
from django.urls import reverse
from django.utils import timezone

from .models import Aviso

logger = logging.getLogger(__name__)

# La emite `procesar_avisos`. Cada módulo con plazos la escucha y crea sus avisos.
revisar_plazos = Signal()

# Un correo que no sale en este tiempo ya no se manda: el aviso sigue en la app.
VIGENCIA_CORREO = timedelta(hours=24)


def avisar(usuarios, *, clave, titulo, texto, destino, correo=False):
    """Crea el aviso para cada usuario que aún no lo tenga."""
    ya_avisados = set(Aviso.objects.filter(clave=clave).values_list("usuario_id", flat=True))
    Aviso.objects.bulk_create(
        [
            Aviso(
                usuario=u, clave=clave, titulo=titulo, texto=texto, destino=destino,
                correo=Aviso.Correo.PENDIENTE
                if correo and settings.CORREO_ACTIVO and u.email
                else Aviso.Correo.NO_APLICA,
            )
            for u in usuarios if u.pk not in ya_avisados
        ],
        ignore_conflicts=True,  # otro proceso pudo crearlo recién
    )


def avisar_cuenta_bloqueada(sender, username=None, **kwargs):
    usuario = get_user_model().objects.filter(username=username, is_active=True).first()
    if usuario is None:
        return
    avisar(
        [usuario],
        # Uno al día: quien insista en bloquear la cuenta no llena el correo.
        clave=f"cuenta-bloqueada:{timezone.localdate()}",
        titulo="Tu cuenta se bloqueó por claves incorrectas",
        texto="Hubo varios intentos con una clave incorrecta. El bloqueo dura 15 minutos. "
              "Si no fuiste tú, avísale a quien administra el sistema.",
        destino=reverse("avisos:lista"),
        correo=True,
    )


def enviar_pendientes() -> dict[str, int]:
    """Manda los correos pendientes. Si el servidor de correo no responde, lanza
    la excepción y lo que falta queda para la próxima vez."""
    resultado = {"enviados": 0, "por_reintentar": 0, "fallidos": 0}
    if not settings.CORREO_ACTIVO:
        return resultado
    pendientes = Aviso.objects.filter(correo=Aviso.Correo.PENDIENTE)
    resultado["fallidos"] = (
        pendientes.filter(creado__lt=timezone.now() - VIGENCIA_CORREO).update(correo=Aviso.Correo.FALLIDO)
    )
    for pk in list(pendientes.order_by("pk").values_list("pk", flat=True)):
        with transaction.atomic():
            # Toma la fila: si dos procesos corren a la vez, solo uno la manda. Se
            # marca después de enviar: si el proceso muere justo entremedio, el correo
            # se repite, que es preferible a perder el aviso de un plazo.
            aviso = (
                pendientes.select_for_update(skip_locked=True, of=("self",))
                .select_related("usuario").filter(pk=pk).first()
            )
            if aviso is None:
                continue
            if not aviso.usuario.is_active or not aviso.usuario.email:
                aviso.correo = Aviso.Correo.NO_APLICA
                aviso.save(update_fields=["correo"])
                continue
            try:
                _enviar(aviso)
            except (SMTPRecipientsRefused, SMTPDataError, ValueError) as error:
                # Problema de este mensaje, no del servidor. No se registra el
                # detalle porque puede traer la dirección de la persona.
                codigo = _codigo_smtp(error)
                logger.warning(
                    "No se pudo enviar el aviso %s: %s %s", aviso.pk, type(error).__name__, codigo or "",
                )
                if codigo is None or codigo >= 500:  # rechazo definitivo: reintentar no sirve
                    aviso.correo = Aviso.Correo.FALLIDO
                    aviso.save(update_fields=["correo"])
                    resultado["fallidos"] += 1
                else:
                    resultado["por_reintentar"] += 1
                continue
            aviso.correo = Aviso.Correo.ENVIADO
            aviso.save(update_fields=["correo"])
            resultado["enviados"] += 1
    return resultado


def _codigo_smtp(error):
    """Código de respuesta del servidor (4xx temporal, 5xx definitivo), si lo hay."""
    if isinstance(error, SMTPRecipientsRefused):
        return next((codigo for codigo, _ in error.recipients.values()), None)
    return getattr(error, "smtp_code", None)


def _enviar(aviso):
    enlace = f"{settings.URL_PUBLICA}{aviso.get_absolute_url()}"
    send_mail(
        subject=aviso.titulo,
        message=f"{aviso.texto}\n\nVer en la app: {enlace}\n\n{settings.BRAND['name']}\n"
                "Este es un correo automático. No lo respondas.",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[aviso.usuario.email],
    )
