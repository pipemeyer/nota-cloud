"""Crea los grupos de acceso por defecto del módulo de privacidad.

Un grupo que ya existe no se modifica, para respetar los ajustes hechos en el
admin. Con --restablecer, sus permisos de privacidad vuelven a los por defecto.

Uso:  python manage.py crear_roles [--restablecer]
"""

from django.core.management.base import BaseCommand

from privacidad.permisos import asegurar_roles


class Command(BaseCommand):
    help = "Crea los grupos de acceso por defecto del módulo de privacidad."

    def add_arguments(self, parser):
        parser.add_argument(
            "--restablecer", action="store_true",
            help="Devuelve los permisos de privacidad de los grupos por defecto a sus valores iniciales.",
        )

    def handle(self, *args, restablecer=False, **options):
        for nombre, accion in asegurar_roles(restablecer=restablecer).items():
            self.stdout.write(f"{nombre}: {accion}")
