"""Crea los grupos de acceso por defecto de Matrícula. Uno que ya existe no se modifica.

Uso:  python manage.py crear_roles_matricula
"""

from django.core.management.base import BaseCommand

from matricula.permisos import ROLES_POR_DEFECTO, asegurar_roles


class Command(BaseCommand):
    help = "Crea los grupos de acceso por defecto de Matrícula."

    def handle(self, *args, **options):
        asegurar_roles()
        self.stdout.write(f"Grupos disponibles: {', '.join(ROLES_POR_DEFECTO)}")
