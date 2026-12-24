from django.apps import AppConfig


class PrivacidadConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "privacidad"
    verbose_name = "Privacidad y datos personales"

    def ready(self):
        from avisos.servicio import revisar_plazos

        from . import avisos

        revisar_plazos.connect(avisos.revisar_plazos, dispatch_uid="privacidad_plazos")
