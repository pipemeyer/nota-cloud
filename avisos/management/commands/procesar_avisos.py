"""Revisa los plazos y manda los correos pendientes.

Se programa cada 10 minutos en cada instalación. Se puede repetir sin problema:
un mismo hecho no se avisa dos veces.

Uso:  python manage.py procesar_avisos
"""

import logging

from django.core.management.base import BaseCommand, CommandError

from avisos.servicio import enviar_pendientes, revisar_plazos

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Revisa los plazos, crea los avisos que correspondan y manda los correos pendientes."

    def handle(self, *args, **options):
        fallas = []
        # Si un módulo falla, igual se revisan los demás y se manda el correo.
        for receptor, error in revisar_plazos.send_robust(sender=self.__class__):
            if isinstance(error, Exception):
                logger.error("Falló la revisión de plazos de %s", receptor.__module__, exc_info=error)
                fallas.append(f"revisión de plazos de {receptor.__module__}")
        try:
            resultado = enviar_pendientes()
        except OSError as error:  # incluye los errores de SMTP
            raise CommandError(
                f"El servidor de correo no respondió bien ({type(error).__name__}). "
                "Los correos pendientes se reintentan en la próxima ejecución."
            ) from error
        self.stdout.write(
            f"Correos enviados: {resultado['enviados']}. Con error, se reintentan: {resultado['con_error']}. "
            f"Descartados tras 24 horas: {resultado['vencidos']}."
        )
        if fallas:
            raise CommandError(f"Falló: {', '.join(fallas)}.")
