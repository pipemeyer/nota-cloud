from django.apps import AppConfig


class AvisosConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "avisos"
    verbose_name = "Avisos"

    def ready(self):
        from axes.signals import user_locked_out

        from .servicio import avisar_cuenta_bloqueada

        user_locked_out.connect(avisar_cuenta_bloqueada, dispatch_uid="avisos_cuenta_bloqueada")
