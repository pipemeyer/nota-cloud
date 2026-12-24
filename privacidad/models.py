"""Inventario de datos personales y solicitudes de derechos (piloto).

El inventario responde cuatro preguntas por cada dato: qué dato es, para qué
se usa, en qué sistema está y quién lo ve. Las solicitudes registran el
ejercicio de derechos de los titulares y controlan sus plazos (ver plazos.py).
"""

from datetime import date

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.urls import reverse
from django.utils import timezone

from . import avisos, plazos


class Feriado(models.Model):
    """Feriados que no cuentan como días hábiles. Se cargan por instalación."""

    fecha = models.DateField(unique=True)
    nombre = models.CharField(max_length=120)

    class Meta:
        ordering = ["fecha"]

    def __str__(self):
        return f"{self.fecha:%d-%m-%Y} {self.nombre}"


class Sistema(models.Model):
    """Dónde vive el dato: software, planilla, correo, carpeta física, etc."""

    class Tipo(models.TextChoices):
        SOFTWARE = "software", "Software o plataforma"
        PLANILLA = "planilla", "Planilla"
        CORREO = "correo", "Correo electrónico"
        PAPEL = "papel", "Papel o archivo físico"
        OTRO = "otro", "Otro"

    nombre = models.CharField(max_length=120, unique=True)
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    area_responsable = models.CharField("área responsable", max_length=120)
    ubicacion = models.CharField(
        "ubicación", max_length=200, blank=True,
        help_text="Proveedor, servidor, carpeta u oficina donde está el sistema.",
    )
    descripcion = models.TextField("descripción", blank=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name_plural = "sistemas"

    def __str__(self):
        return self.nombre


class Rol(models.Model):
    """Rol o cargo que tiene acceso a datos («quién lo ve» en el inventario).

    Las personas que ejercen el rol ven los datos sensibles y casos reservados
    que lo tienen listado. Qué puede hacer cada persona en el sistema (ver,
    editar, gestionar solicitudes) lo definen los grupos: ver permisos.py.
    """

    nombre = models.CharField(max_length=120, unique=True)
    descripcion = models.TextField("descripción", blank=True)
    usuarios = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name="roles_privacidad",
        verbose_name="personas que ejercen este rol",
    )

    class Meta:
        ordering = ["nombre"]
        verbose_name_plural = "roles"

    def __str__(self):
        return self.nombre


class DatoPersonal(models.Model):
    """Una fila del inventario: qué dato, para qué, en qué sistema y quién lo ve."""

    class Titular(models.TextChoices):
        TRABAJADORES = "trabajadores", "Trabajadores"
        CLIENTES = "clientes", "Clientes"
        TRANSPORTISTAS = "transportistas", "Transportistas"
        PROVEEDORES = "proveedores", "Proveedores"
        POSTULANTES = "postulantes", "Postulantes"
        OTROS = "otros", "Otros"

    class BaseLicitud(models.TextChoices):
        CONSENTIMIENTO = "consentimiento", "Consentimiento del titular"
        CONTRATO = "contrato", "Ejecución de un contrato"
        OBLIGACION_LEGAL = "obligacion_legal", "Obligación legal"
        INTERES_LEGITIMO = "interes_legitimo", "Interés legítimo"
        INTERES_VITAL = "interes_vital", "Interés vital"
        POR_DEFINIR = "por_definir", "Por definir"

    class NivelAcceso(models.TextChoices):
        COMUN = "comun", "Común"
        RESERVADO = "reservado", "Caso reservado"
        TERCEROS = "terceros", "Entrega a terceros"

    nombre = models.CharField("dato", max_length=160)
    titular = models.CharField("de quién es", max_length=20, choices=Titular.choices)
    finalidad = models.TextField("para qué se usa")
    base_licitud = models.CharField(
        "base de licitud", max_length=20,
        choices=BaseLicitud.choices, default=BaseLicitud.POR_DEFINIR,
    )
    sistema = models.ForeignKey(
        Sistema, on_delete=models.PROTECT, related_name="datos",
        verbose_name="en qué sistema está",
    )
    roles_con_acceso = models.ManyToManyField(
        Rol, related_name="datos", blank=True, verbose_name="quién lo ve",
    )
    es_sensible = models.BooleanField(
        "dato sensible", default=False,
        help_text="Salud, datos biométricos, origen, vida sexual, opiniones, etc.",
    )
    nivel_acceso = models.CharField(
        "nivel de acceso", max_length=20,
        choices=NivelAcceso.choices, default=NivelAcceso.COMUN,
    )
    permite_ia = models.BooleanField(
        "puede procesarse con IA", default=False,
        help_text="Los casos reservados quedan excluidos de la IA siempre.",
    )
    plazo_conservacion = models.CharField(
        "plazo de conservación", max_length=160, blank=True,
        help_text="Por ejemplo: 5 años desde el término del contrato.",
    )
    observaciones = models.TextField(blank=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["titular", "nombre"]
        verbose_name = "dato personal"
        verbose_name_plural = "datos personales"
        permissions = [
            ("ver_restringidos", "Puede ver todos los datos sensibles y casos reservados"),
        ]

    def __str__(self):
        return f"{self.nombre} ({self.get_titular_display()})"

    @property
    def es_restringido(self) -> bool:
        """Sensible o reservado: solo lo ven los roles listados o quien tiene ver_restringidos."""
        return self.es_sensible or self.nivel_acceso == self.NivelAcceso.RESERVADO

    def clean(self):
        if self.nivel_acceso == self.NivelAcceso.RESERVADO and self.permite_ia:
            raise ValidationError(
                {"permite_ia": "Los casos reservados no pueden procesarse con IA."}
            )

    def save(self, *args, **kwargs):
        if self.nivel_acceso == self.NivelAcceso.RESERVADO:
            self.permite_ia = False
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("privacidad:dato_detalle", args=[self.pk])


class Solicitud(models.Model):
    """Ejercicio de un derecho por parte de un titular, con su plazo legal."""

    class Derecho(models.TextChoices):
        ACCESO = "acceso", "Acceso"
        RECTIFICACION = "rectificacion", "Rectificación"
        SUPRESION = "supresion", "Supresión"
        OPOSICION = "oposicion", "Oposición"
        PORTABILIDAD = "portabilidad", "Portabilidad"
        BLOQUEO = "bloqueo", "Bloqueo temporal"

    class Estado(models.TextChoices):
        RECIBIDA = "recibida", "Recibida"
        EN_REVISION = "en_revision", "En revisión"
        PRORROGADA = "prorrogada", "Prorrogada"
        ACOGIDA = "acogida", "Respondida: acogida"
        ACOGIDA_PARCIAL = "acogida_parcial", "Respondida: acogida en parte"
        DENEGADA = "denegada", "Respondida: denegada"

    ESTADOS_ABIERTOS = {Estado.RECIBIDA, Estado.EN_REVISION, Estado.PRORROGADA}
    ESTADOS_CERRADOS = {Estado.ACOGIDA, Estado.ACOGIDA_PARCIAL, Estado.DENEGADA}

    # Denegar, en todo o en parte, exige fundamento (art. 11 de la Ley 19.628
    # modificada por la Ley 21.719).
    ESTADOS_CON_MOTIVO = {Estado.DENEGADA, Estado.ACOGIDA_PARCIAL}

    # Transiciones permitidas. Una solicitud respondida no se reabre.
    TRANSICIONES = {
        Estado.RECIBIDA: {Estado.EN_REVISION, *ESTADOS_CERRADOS},
        Estado.EN_REVISION: {Estado.PRORROGADA, *ESTADOS_CERRADOS},
        Estado.PRORROGADA: set(ESTADOS_CERRADOS),
        Estado.ACOGIDA: set(),
        Estado.ACOGIDA_PARCIAL: set(),
        Estado.DENEGADA: set(),
    }

    class Canal(models.TextChoices):
        CORREO = "correo", "Correo electrónico"
        FORMULARIO = "formulario", "Formulario web"
        PRESENCIAL = "presencial", "Presencial"
        CARTA = "carta", "Carta"

    folio = models.CharField(max_length=20, unique=True, editable=False)
    derecho = models.CharField(max_length=20, choices=Derecho.choices)
    titular_nombre = models.CharField("nombre del titular", max_length=160)
    titular_contacto = models.CharField("contacto del titular", max_length=160)
    canal = models.CharField(max_length=20, choices=Canal.choices)
    detalle = models.TextField("qué pide")
    datos = models.ManyToManyField(
        DatoPersonal, blank=True, related_name="solicitudes",
        verbose_name="datos involucrados",
    )
    fecha_ingreso = models.DateField("fecha de ingreso", default=timezone.localdate)
    fecha_limite = models.DateField("fecha límite", editable=False)
    prorrogada = models.BooleanField(default=False, editable=False)
    motivo_prorroga = models.TextField("motivo de la prórroga", blank=True)
    estado = models.CharField(
        max_length=20, choices=Estado.choices, default=Estado.RECIBIDA, editable=False,
    )
    fecha_respuesta = models.DateField("fecha de respuesta", null=True, blank=True, editable=False)
    respuesta = models.TextField(blank=True)

    class Meta:
        ordering = ["fecha_limite", "folio"]
        verbose_name = "solicitud de derechos"
        verbose_name_plural = "solicitudes de derechos"
        permissions = [
            ("gestionar_solicitud", "Puede cambiar el estado de solicitudes y responderlas"),
        ]

    def __str__(self):
        return f"{self.folio} · {self.get_derecho_display()}"

    def get_absolute_url(self):
        return reverse("privacidad:solicitud_detalle", args=[self.pk])

    # --- Plazos ---------------------------------------------------------

    @staticmethod
    def _feriados() -> set[date]:
        return set(Feriado.objects.values_list("fecha", flat=True))

    def calcular_fecha_limite(self) -> date:
        if self.derecho == self.Derecho.BLOQUEO:
            return plazos.sumar_dias_habiles(
                self.fecha_ingreso, plazos.PLAZO_BLOQUEO_DIAS_HABILES, self._feriados()
            )
        limite = plazos.sumar_dias_corridos(
            self.fecha_ingreso, plazos.PLAZO_GENERAL_DIAS_CORRIDOS
        )
        if self.prorrogada:
            limite = plazos.sumar_dias_corridos(limite, plazos.PRORROGA_DIAS_CORRIDOS)
        return limite

    @property
    def esta_abierta(self) -> bool:
        return self.estado in self.ESTADOS_ABIERTOS

    def dias_restantes(self, hoy: date | None = None) -> int | None:
        if not self.esta_abierta:
            return None
        hoy = hoy or timezone.localdate()
        return (self.fecha_limite - hoy).days

    def dias_atraso(self, hoy: date | None = None) -> int:
        restantes = self.dias_restantes(hoy)
        return -restantes if restantes is not None and restantes < 0 else 0

    def semaforo(self, hoy: date | None = None) -> str:
        """'vencida', 'por_vencer', 'en_plazo', 'fuera_de_plazo' o 'a_tiempo'."""
        if not self.esta_abierta:
            if self.fecha_respuesta and self.fecha_respuesta > self.fecha_limite:
                return "fuera_de_plazo"
            return "a_tiempo"
        restantes = self.dias_restantes(hoy)
        if restantes < 0:
            return "vencida"
        if restantes <= plazos.DIAS_AVISO_POR_VENCER:
            return "por_vencer"
        return "en_plazo"

    # --- Flujo ----------------------------------------------------------

    def save(self, *args, usuario=None, **kwargs):
        nueva = self.pk is None
        if nueva and not self.folio:
            self.folio = self._siguiente_folio()
        self.fecha_limite = self.calcular_fecha_limite()
        with transaction.atomic():
            super().save(*args, **kwargs)
            if nueva:
                EventoSolicitud.objects.create(
                    solicitud=self, estado=self.estado, nota="Solicitud ingresada.",
                    usuario=usuario,
                )

    def _siguiente_folio(self) -> str:
        anio = self.fecha_ingreso.year
        prefijo = f"SOL-{anio}-"
        ultimo = (
            Solicitud.objects.filter(folio__startswith=prefijo)
            .order_by("-folio").values_list("folio", flat=True).first()
        )
        numero = int(ultimo.rsplit("-", 1)[1]) + 1 if ultimo else 1
        return f"{prefijo}{numero:04d}"

    @transaction.atomic
    def cambiar_estado(self, nuevo: str, nota: str = "", fecha: date | None = None, usuario=None):
        """Mueve la solicitud a otro estado, validando la transición y dejando
        registro de quién lo hizo. Sin usuario, el cambio queda como del sistema."""
        # Se valida contra lo guardado, no contra lo que se cargó en pantalla: si
        # otra persona respondió mientras tanto, su respuesta no se pisa.
        Solicitud.objects.select_for_update().get(pk=self.pk)
        self.refresh_from_db()
        nuevo = self.Estado(nuevo)
        if nuevo not in self.TRANSICIONES[self.Estado(self.estado)]:
            raise ValidationError(
                f"No se puede pasar de «{self.get_estado_display()}» a «{nuevo.label}»."
            )
        if nuevo in self.ESTADOS_CON_MOTIVO and not nota.strip():
            raise ValidationError(
                "Para denegar una solicitud, en todo o en parte, hay que indicar el motivo."
            )
        if nuevo == self.Estado.PRORROGADA:
            if self.derecho == self.Derecho.BLOQUEO:
                raise ValidationError("El bloqueo temporal no admite prórroga.")
            if not nota.strip():
                raise ValidationError("La prórroga debe indicar su motivo.")
            self.prorrogada = True
            self.motivo_prorroga = nota
        if nuevo in self.ESTADOS_CERRADOS:
            self.fecha_respuesta = fecha or timezone.localdate()
            if nota:
                self.respuesta = nota
        self.estado = nuevo
        self.save()
        EventoSolicitud.objects.create(solicitud=self, estado=nuevo, nota=nota, usuario=usuario)
        avisos.solicitud_movida(self, usuario)


class EventoSolicitud(models.Model):
    """Historial de cada solicitud: quién la movió, cuándo y por qué."""

    solicitud = models.ForeignKey(Solicitud, on_delete=models.CASCADE, related_name="eventos")
    estado = models.CharField(max_length=20, choices=Solicitud.Estado.choices)
    nota = models.TextField(blank=True)
    # PROTECT: una cuenta con historial se desactiva, no se borra. Vacío en los
    # eventos del sistema y en los anteriores a este campo.
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="eventos_solicitud", verbose_name="hecho por",
    )
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["fecha", "pk"]
        verbose_name = "evento de solicitud"
        verbose_name_plural = "eventos de solicitud"

    def __str__(self):
        return f"{self.solicitud.folio} → {self.get_estado_display()}"
