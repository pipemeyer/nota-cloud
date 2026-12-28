from django.apps import AppConfig


class MatriculaConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "matricula"
    verbose_name = "Matrícula"

    def ready(self):
        from avisos.servicio import revisar_plazos

        from . import avisos

        revisar_plazos.connect(avisos.avisar_reporte_semanal, dispatch_uid="matricula_reporte_semanal")
