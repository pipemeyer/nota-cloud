"""Avisos a usuarios: lo que muestra la bandeja y lo que se manda por correo.

Un aviso no lleva datos personales de titulares, porque su texto sale por correo:
solo el folio o identificador, la fecha y un enlace. El detalle se ve en la app.
"""

from django.conf import settings
from django.db import models
from django.urls import reverse


class Aviso(models.Model):
    class Correo(models.TextChoices):
        NO_APLICA = "no_aplica", "No se envía"
        PENDIENTE = "pendiente", "Pendiente"
        ENVIADO = "enviado", "Enviado"
        FALLIDO = "fallido", "No se pudo enviar"

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="avisos",
    )
    titulo = models.CharField("título", max_length=120)
    texto = models.CharField(max_length=300)
    destino = models.CharField(max_length=200, help_text="Ruta interna que abre el aviso.")
    # Identifica el hecho que se avisa: el mismo hecho no se avisa dos veces.
    clave = models.CharField(max_length=120, editable=False)
    creado = models.DateTimeField(auto_now_add=True)
    leido = models.DateTimeField("leído", null=True, blank=True)
    correo = models.CharField(max_length=20, choices=Correo.choices, default=Correo.NO_APLICA)

    class Meta:
        ordering = ["-creado", "-pk"]
        constraints = [
            models.UniqueConstraint(fields=["usuario", "clave"], name="aviso_unico_por_hecho"),
        ]

    def __str__(self):
        return self.titulo

    def get_absolute_url(self):
        return reverse("avisos:abrir", args=[self.pk])
