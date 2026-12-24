"""Qué hechos de las solicitudes de derechos se avisan y a quién.

El texto lleva solo el folio y la fecha: sale por correo, así que no nombra al
titular, ni qué pide, ni qué datos involucra.

| Hecho                         | Quién lo recibe                     | Correo |
|-------------------------------|-------------------------------------|--------|
| Solicitud nueva               | Quienes pueden gestionarla          | Sí     |
| Por vencer (5 días y 1 día)   | Quienes pueden gestionarla          | Sí     |
| Vencida                       | Quienes pueden gestionarla          | Sí     |
| Prorrogada o respondida       | Quienes administran las solicitudes | No     |

Nadie recibe el aviso de algo que hizo la misma persona. Los superusuarios solo
reciben avisos si además tienen el permiso por su grupo: suelen ser cuentas técnicas.
"""

import logging

from django.contrib.auth import get_user_model
from django.utils import timezone

from avisos.servicio import avisar

from . import permisos, plazos

logger = logging.getLogger(__name__)


def _con_permiso(permiso):
    return list(get_user_model().objects.with_perm(
        permiso, include_superusers=False, backend="django.contrib.auth.backends.ModelBackend",
    ))


def _avisar(solicitud, usuarios, hecho, titulo, texto, correo):
    avisar(
        usuarios, clave=f"privacidad:{solicitud.pk}:{hecho}", titulo=titulo, texto=texto,
        destino=solicitud.get_absolute_url(), correo=correo,
    )


def solicitud_nueva(solicitud, usuario=None):
    """Se llama cuando la solicitud ya tiene sus datos involucrados: de ellos
    depende quién puede gestionarla."""
    destinatarios = [
        u for u in _con_permiso(permisos.GESTIONAR_SOLICITUDES)
        if u != usuario and permisos.puede_gestionar(u, solicitud)
    ]
    urgente = solicitud.derecho == solicitud.Derecho.BLOQUEO
    _avisar(
        solicitud, destinatarios, "nueva",
        "Entró una solicitud urgente" if urgente else "Entró una solicitud nueva",
        f"La solicitud {solicitud.folio} vence el {solicitud.fecha_limite:%d-%m-%Y}.",
        correo=True,
    )


def solicitud_movida(solicitud, usuario=None):
    """Avisa de una prórroga o una respuesta. Los demás cambios no se avisan."""
    if solicitud.estado == solicitud.Estado.PRORROGADA:
        titulo = "Se prorrogó una solicitud"
        texto = f"La solicitud {solicitud.folio} ahora vence el {solicitud.fecha_limite:%d-%m-%Y}."
    elif not solicitud.esta_abierta:
        titulo = "Se respondió una solicitud"
        texto = f"La solicitud {solicitud.folio} ya tiene respuesta."
    else:
        return
    destinatarios = [u for u in _con_permiso(permisos.ADMINISTRAR_SOLICITUDES) if u != usuario]
    _avisar(solicitud, destinatarios, solicitud.estado, titulo, texto, correo=False)


def revisar_plazos(sender=None, hoy=None, **kwargs):
    """Avisa de las solicitudes abiertas que están por vencer o vencidas."""
    from .models import Solicitud

    hoy = hoy or timezone.localdate()
    gestores = _con_permiso(permisos.GESTIONAR_SOLICITUDES)
    for solicitud in Solicitud.objects.filter(estado__in=Solicitud.ESTADOS_ABIERTOS):
        restantes = solicitud.dias_restantes(hoy)
        limite = f"{solicitud.fecha_limite:%d-%m-%Y}"
        if restantes < 0:
            hecho, titulo = "vencida", "Una solicitud venció sin respuesta"
            texto = f"La solicitud {solicitud.folio} venció el {limite}."
        elif restantes <= plazos.DIAS_ULTIMO_AVISO:
            hecho, titulo = "ultimo-aviso", "Último aviso: una solicitud está por vencer"
            texto = f"La solicitud {solicitud.folio} vence el {limite}."
        elif restantes <= plazos.DIAS_AVISO_POR_VENCER and solicitud.derecho != Solicitud.Derecho.BLOQUEO:
            # El bloqueo dura 2 días hábiles: ya se avisó como urgente al entrar.
            hecho, titulo = "por-vencer", "Una solicitud está por vencer"
            texto = f"La solicitud {solicitud.folio} vence el {limite}."
        else:
            continue
        destinatarios = [u for u in gestores if permisos.puede_gestionar(u, solicitud)]
        if not destinatarios:
            logger.warning("Nadie puede gestionar la solicitud %s: su plazo no se avisa.", solicitud.folio)
        # Con la fecha en la clave, una prórroga vuelve a avisar por el plazo nuevo.
        _avisar(solicitud, destinatarios, f"{hecho}:{solicitud.fecha_limite}", titulo, texto, correo=True)
