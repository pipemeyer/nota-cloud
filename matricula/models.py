"""Seguimiento de matrícula: continuidad de los antiguos y captación de nuevos.

Hay un registro por estudiante y año de proceso. Cada contacto con la familia es
una gestión, que además deja el estado en que quedó el caso y, mientras siga
abierto, un responsable, una próxima acción y su fecha. Reglas del proceso:

- Una reserva sigue pendiente hasta confirmar la matrícula, que exige un respaldo.
- Los casos borde, la indecisión que persiste y los cierres pasan a Dirección.
- Un cierre sin matrícula lo valida Dirección, con destino y causa.
"""

from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models import Count, Max, Q
from django.urls import reverse
from django.utils import timezone

from . import permisos


def proximo_dia_habil(fecha):
    """El próximo día de lunes a viernes. No considera feriados."""
    fecha += timedelta(days=1)
    while fecha.weekday() > 4:
        fecha += timedelta(days=1)
    return fecha


class Colegio(models.Model):
    nombre = models.CharField(max_length=160, unique=True)
    rbd = models.PositiveIntegerField(
        "RBD", null=True, blank=True, unique=True,
        help_text="Rol Base de Datos, sin dígito verificador. Se usa para reconocer el colegio al cargar una nómina.",
    )
    usuarios = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name="colegios",
        verbose_name="personas que trabajan con este colegio",
        help_text="Solo ven la matrícula de los colegios donde están, salvo quien tiene permiso para verlos todos.",
    )

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Nivel(models.IntegerChoices):
    PREKINDER = 1, "Prekínder"
    KINDER = 2, "Kínder"
    BASICO_1 = 3, "1° básico"
    BASICO_2 = 4, "2° básico"
    BASICO_3 = 5, "3° básico"
    BASICO_4 = 6, "4° básico"
    BASICO_5 = 7, "5° básico"
    BASICO_6 = 8, "6° básico"
    BASICO_7 = 9, "7° básico"
    BASICO_8 = 10, "8° básico"
    MEDIO_1 = 11, "I medio"
    MEDIO_2 = 12, "II medio"
    MEDIO_3 = 13, "III medio"
    MEDIO_4 = 14, "IV medio"


# Los tres niveles educativos, para filtrar sin elegir curso por curso.
CICLOS = {
    "parvularia": ("Parvularia", [Nivel.PREKINDER, Nivel.KINDER]),
    "basica": ("Básica", [n for n in Nivel if Nivel.BASICO_1 <= n <= Nivel.BASICO_8]),
    "media": ("Media", [n for n in Nivel if n >= Nivel.MEDIO_1]),
}


class Etapa(models.Model):
    """Una etapa del proceso de un año. Las fechas cambian cada año: se cargan en el admin.

    Pueden toparse: el seguimiento interno corre a la vez que el calendario oficial.
    """

    class Paso(models.TextChoices):
        """Los pasos de la línea de tiempo del aviso, en orden."""

        CUPOS = "cupos", "Cupos"
        POSTULACION = "postulacion", "Postulación"
        MATRICULA = "matricula", "Matrícula"
        ANOTATE = "anotate", "Anótate en la Lista"
        RETORNO = "retorno", "Retorno de pendientes"

    anio = models.PositiveSmallIntegerField("año del proceso", help_text="El año escolar para el que se matricula.")
    nombre = models.CharField(max_length=120)
    desde = models.DateField()
    hasta = models.DateField(null=True, blank=True, help_text="Vacía si no hay fecha de término informada.")
    que_hacer = models.CharField("qué toca hacer", max_length=300)
    paso = models.CharField(
        max_length=12, choices=Paso.choices, blank=True,
        help_text="Dónde va en la línea de tiempo. Vacío si solo aparece en el calendario.",
    )
    oficial = models.BooleanField(
        "calendario del Ministerio", default=False, help_text="Desmarcada si es una etapa interna del colegio o la red.",
    )

    class Meta:
        ordering = ["anio", "desde", "pk"]

    def __str__(self):
        return f"{self.nombre} · {self.anio}"

    def clean(self):
        if self.desde and self.hasta and self.hasta < self.desde:
            raise ValidationError({"hasta": "No puede ser anterior al inicio."})

    def estado(self, hoy):
        if hoy < self.desde:
            return "Por venir"
        return "Terminada" if self.hasta and self.hasta < hoy else "En curso"

    @classmethod
    def situacion(cls, anio):
        """Lo que muestra el aviso: la etapa actual, el próximo plazo, los pasos y el calendario."""
        hoy = timezone.localdate()
        etapas = list(cls.objects.filter(anio=anio))
        for etapa in etapas:
            etapa.situacion_hoy = etapa.estado(hoy)
        en_curso = [e for e in etapas if e.situacion_hoy == "En curso"]
        orden = cls.Paso.values
        # Se topan varias: manda la que tiene término y, entre ellas, la que va antes en el proceso.
        actual = min(
            (e for e in en_curso if e.paso), default=None,
            key=lambda e: (e.hasta is None, orden.index(e.paso), e.hasta or e.desde),
        )
        terminan = [(e.hasta, "Termina", e) for e in en_curso if e.hasta]
        empiezan = [(e.desde, "Empieza", e) for e in etapas if e.desde > hoy]
        fecha, que_pasa, etapa = min(terminan or empiezan, default=(None, "", None), key=lambda x: x[0])
        pasos = []
        for paso in cls.Paso:
            suyas = [e for e in etapas if e.paso == paso]
            if suyas:
                es_actual = actual is not None and actual.paso == paso
                fechas = [actual] if es_actual else suyas
                pasos.append({
                    "nombre": paso.label,
                    "clase": "actual" if es_actual
                    else "lista" if all(e.situacion_hoy == "Terminada" for e in suyas) else "",
                    "desde": min(e.desde for e in fechas),
                    "hasta": None if any(e.hasta is None for e in fechas) else max(e.hasta for e in fechas),
                })
        return {
            "actual": actual, "pasos": pasos, "calendario": etapas,
            "plazo": etapa and {"fecha": fecha, "que_pasa": que_pasa, "etapa": etapa, "dias": (fecha - hoy).days},
        }


class CursoQuerySet(models.QuerySet):
    def con_conteo(self):
        return self.annotate(**Registro.conteos("registros__"))


class Curso(models.Model):
    """Un curso de un colegio en un año de proceso, con sus vacantes informadas."""

    colegio = models.ForeignKey(Colegio, on_delete=models.PROTECT, related_name="cursos")
    anio = models.PositiveSmallIntegerField("año")
    nivel = models.PositiveSmallIntegerField(choices=Nivel.choices)
    letra = models.CharField(
        max_length=2, blank=True, help_text="Vacía si el estudiante aún no tiene curso asignado dentro del nivel.",
    )
    cupo = models.PositiveSmallIntegerField(default=45, help_text="Cuántos estudiantes caben en el curso.")
    # Las informa el colegio; no se calculan. Vacío es «sin informar», distinto de cero.
    vacantes = models.PositiveSmallIntegerField("vacantes informadas", null=True, blank=True)
    vacantes_fecha = models.DateField("vacantes informadas el", null=True, blank=True, editable=False)
    vacantes_usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, editable=False, related_name="+",
    )
    matricula_total = models.PositiveSmallIntegerField(
        "matrícula total del año", null=True, blank=True,
        help_text="Solo para años anteriores: sirve para comparar el proceso actual por nivel.",
    )

    objects = CursoQuerySet.as_manager()

    class Meta:
        ordering = ["colegio__nombre", "-anio", "nivel", "letra"]
        constraints = [
            models.UniqueConstraint(fields=["colegio", "anio", "nivel", "letra"], name="curso_unico"),
        ]

    def __str__(self):
        return f"{self.nombre} · {self.anio} · {self.colegio}"

    @property
    def nombre(self):
        return f"{self.get_nivel_display()} {self.letra}".strip()

    @property
    def ocupacion(self):
        """Porcentaje del cupo ya matriculado. Requiere con_conteo(). Sin letra aún no es un curso."""
        return round(self.matriculados / self.cupo * 100) if self.cupo and self.letra else None


class RegistroQuerySet(models.QuerySet):
    def con_ultima_consulta(self):
        return self.annotate(ultima_consulta=Max("gestiones__fecha"))


class Registro(models.Model):
    """Un estudiante en el proceso de matrícula de un año."""

    class Tipo(models.TextChoices):
        CONTINUIDAD = "continuidad", "Continuidad"
        NUEVO = "nuevo", "Nuevo"

    class Via(models.TextChoices):
        VIGENTE = "vigente", "Nómina de vigentes"
        SAE = "sae", "Asignación SAE"
        ANOTATE = "anotate", "Anótate en la Lista"
        WEB = "web", "Formulario web"
        REDES = "redes", "Redes sociales"
        PUERTAS = "puertas", "Puertas abiertas"
        RECOMENDACION = "recomendacion", "Recomendación"
        OTRA = "otra", "Otra"

    class Estado(models.TextChoices):
        POR_CONTACTAR = "por_contactar", "Por contactar"
        CONTACTADO = "contactado", "Contactado"
        INDECISION = "indecision", "Indecisión"
        CASO_BORDE = "caso_borde", "Caso borde"
        VISITA = "visita", "Visita agendada"
        ORIENTADO_SAE = "orientado_sae", "Orientado al SAE"
        RESERVA = "reserva", "Acuerdo de reserva"
        FALTAN_DOCUMENTOS = "faltan_documentos", "Faltan documentos"
        MATRICULADO = "matriculado", "Matriculado"
        RENOVADO = "renovado", "Renovado"
        CIERRE_SOLICITADO = "cierre_solicitado", "Cierre por validar"
        NO_CONTINUA = "no_continua", "No continúa"
        DESISTIO = "desistio", "Desistió"
        RETIRADO = "retirado", "Se retiró en el año"

    class Alerta(models.TextChoices):
        """El color con que se ve cada caso. Todo caso cae en una sola."""

        SIN_ATENDER = "sin_atender", "Sin atender"
        ATRASADA = "atrasada", "Atrasada"
        EN_GESTION = "en_gestion", "En gestión"
        EFECTIVA = "efectiva", "Matrícula efectiva"
        NO_SIGUE = "no_sigue", "No sigue"

    class Responsable(models.TextChoices):
        ADMISION = "admision", "Admisión"
        DIRECCION = "direccion", "Dirección"
        CENTRAL = "central", "Nivel central"

    class Destino(models.TextChoices):
        OTRO_COLEGIO = "otro_colegio", "Otro colegio"
        EXAMENES_LIBRES = "examenes_libres", "Exámenes libres"
        SIN_INFORMAR = "sin_informar", "Sin destino informado"

    class Causa(models.TextChoices):
        DOMICILIO = "domicilio", "Cambio de domicilio"
        PROYECTO = "proyecto", "Busca otro proyecto educativo"
        ECONOMICA = "economica", "Razones económicas"
        DISTANCIA = "distancia", "Distancia o transporte"
        CONVIVENCIA = "convivencia", "Convivencia escolar"
        MODALIDAD = "modalidad", "Necesita otra modalidad de estudio"
        SIN_INFORMAR = "sin_informar", "Sin causa informada"

    ESTADOS_LOGRADOS = [Estado.MATRICULADO, Estado.RENOVADO]
    ESTADOS_PERDIDOS = [Estado.NO_CONTINUA, Estado.DESISTIO, Estado.RETIRADO]
    ESTADOS_CERRADOS = ESTADOS_LOGRADOS + ESTADOS_PERDIDOS
    ESTADOS_CON_MOTIVO = [Estado.CIERRE_SOLICITADO, *ESTADOS_PERDIDOS]
    # Cerrar sin matrícula es decisión de Dirección; los demás solicitan el cierre.
    ESTADOS_DE_DIRECCION = [Estado.NO_CONTINUA, Estado.DESISTIO]

    # Situaciones de un pendiente que la planilla por nivel muestra por separado.
    CLASIFICACION = [Estado.RESERVA, Estado.INDECISION, Estado.CASO_BORDE, Estado.CIERRE_SOLICITADO]

    ESTADOS_POR_TIPO = {
        Tipo.CONTINUIDAD: [
            Estado.POR_CONTACTAR, Estado.CONTACTADO, Estado.RESERVA, Estado.INDECISION, Estado.CASO_BORDE,
            Estado.FALTAN_DOCUMENTOS, Estado.RENOVADO, Estado.CIERRE_SOLICITADO, Estado.NO_CONTINUA,
            Estado.RETIRADO,
        ],
        Tipo.NUEVO: [
            Estado.POR_CONTACTAR, Estado.CONTACTADO, Estado.VISITA, Estado.ORIENTADO_SAE, Estado.RESERVA,
            Estado.INDECISION, Estado.CASO_BORDE, Estado.FALTAN_DOCUMENTOS, Estado.MATRICULADO,
            Estado.CIERRE_SOLICITADO, Estado.DESISTIO, Estado.RETIRADO,
        ],
    }

    curso = models.ForeignKey(Curso, on_delete=models.PROTECT, related_name="registros")
    tipo = models.CharField(max_length=12, choices=Tipo.choices)
    via = models.CharField("vía", max_length=15, choices=Via.choices)
    estudiante = models.CharField(max_length=160)
    rut = models.CharField("RUT o IPE", max_length=14, blank=True)
    # La nómina de SIGE no lo trae: queda vacío hasta el primer contacto.
    apoderado = models.CharField(max_length=160, blank=True)
    telefono = models.CharField("teléfono", max_length=40, blank=True)
    correo = models.EmailField(blank=True)
    # Lo que sigue solo cambia al anotar una gestión.
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.POR_CONTACTAR, editable=False)
    proxima_accion = models.CharField("próxima acción", max_length=160, blank=True, editable=False)
    responsable = models.CharField(
        max_length=10, choices=Responsable.choices, default=Responsable.ADMISION, editable=False,
    )
    compromiso = models.DateField("fecha de cumplimiento", null=True, blank=True, editable=False)
    respaldo = models.CharField("folio o respaldo", max_length=60, blank=True, editable=False)
    fecha_matricula = models.DateField("fecha de matrícula", null=True, blank=True, editable=False)
    destino = models.CharField("a dónde va", max_length=20, choices=Destino.choices, blank=True, editable=False)
    causa = models.CharField(max_length=20, choices=Causa.choices, blank=True, editable=False)
    actualizado = models.DateTimeField(auto_now=True)
    actualizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, editable=False, related_name="+",
    )

    objects = RegistroQuerySet.as_manager()

    class Meta:
        ordering = ["curso__nivel", "curso__letra", "estudiante"]
        verbose_name = "registro de matrícula"
        verbose_name_plural = "registros de matrícula"
        permissions = [
            ("gestionar_registro", "Puede anotar el seguimiento"),
            ("resolver_registro", "Puede validar cierres y leer los casos borde"),
            ("exportar_registro", "Puede descargar la planilla con datos de contacto"),
            ("ver_todos_los_colegios", "Puede ver la matrícula de todos los colegios"),
        ]

    def __str__(self):
        return f"{self.estudiante} · {self.curso}"

    def get_absolute_url(self):
        return reverse("matricula:registro_detalle", args=[self.pk])

    # --- Situaciones ----------------------------------------------------
    # «prefijo» permite usarlas también desde Curso ("registros__").

    @classmethod
    def _q_abierto(cls, prefijo="", **campos):
        campos = {f"{prefijo}{campo}": valor for campo, valor in campos.items()}
        return Q(**campos) & ~Q(**{f"{prefijo}estado__in": cls.ESTADOS_CERRADOS})

    @classmethod
    def q_por_renovar(cls, prefijo=""):
        return cls._q_abierto(prefijo, tipo=cls.Tipo.CONTINUIDAD)

    @classmethod
    def q_sae_pendiente(cls, prefijo=""):
        return cls._q_abierto(prefijo, tipo=cls.Tipo.NUEVO, via=cls.Via.SAE)

    @classmethod
    def q_captacion(cls, prefijo=""):
        """Interesados sin cupo asignado por el SAE: no cuentan como matrícula pendiente."""
        return cls._q_abierto(prefijo, tipo=cls.Tipo.NUEVO) & ~Q(**{f"{prefijo}via": cls.Via.SAE})

    @classmethod
    def conteos(cls, prefijo=""):
        """Las cifras del proceso. Potenciales: antiguos y asignados por SAE, más quien
        se matriculó por otra vía. Un caso cerrado sale de los pendientes, no de ahí."""
        def contar(filtro):
            return Count(f"{prefijo}pk", filter=filtro)

        logrado = Q(**{f"{prefijo}estado__in": cls.ESTADOS_LOGRADOS})
        base = Q(**{f"{prefijo}tipo": cls.Tipo.CONTINUIDAD}) | Q(**{f"{prefijo}via": cls.Via.SAE})
        renovar, sae = cls.q_por_renovar(prefijo), cls.q_sae_pendiente(prefijo)
        cifras = {
            "potenciales": contar(base | logrado),
            "matriculados": contar(logrado),
            "pendientes": contar(renovar | sae),
            "no_siguen": contar(base & Q(**{f"{prefijo}estado__in": cls.ESTADOS_PERDIDOS})),
            "en_captacion": contar(cls.q_captacion(prefijo)),
        }
        for grupo, filtro in (("antiguos", renovar), ("sae", sae)):
            cifras[grupo] = contar(filtro)
            for estado in cls.CLASIFICACION:
                cifras[f"{grupo}_{estado}"] = contar(filtro & Q(**{f"{prefijo}estado": estado}))
        return cifras

    @classmethod
    def q_derivado(cls):
        return cls._q_abierto(responsable=cls.Responsable.DIRECCION)

    @classmethod
    def q_vencido(cls):
        return cls._q_abierto(compromiso__lt=timezone.localdate())

    @classmethod
    def q_para_hoy(cls):
        return cls._q_abierto(compromiso=timezone.localdate())

    @classmethod
    def q_sin_contactar(cls):
        return cls._q_abierto(gestiones=None)

    @classmethod
    def q_alerta(cls, alerta):
        return {
            cls.Alerta.SIN_ATENDER: cls.q_sin_contactar(),
            cls.Alerta.ATRASADA: cls.q_vencido() & Q(gestiones__isnull=False),
            cls.Alerta.EN_GESTION: cls._q_abierto(gestiones__isnull=False)
            & (Q(compromiso=None) | Q(compromiso__gte=timezone.localdate())),
            cls.Alerta.EFECTIVA: Q(estado__in=cls.ESTADOS_LOGRADOS),
            cls.Alerta.NO_SIGUE: Q(estado__in=cls.ESTADOS_PERDIDOS),
        }[alerta]

    @classmethod
    def q_salida(cls):
        """Eran estudiantes del colegio y se fueron: no renovaron o se retiraron en el año."""
        return Q(estado__in=[cls.Estado.NO_CONTINUA, cls.Estado.RETIRADO])

    @classmethod
    def q_sae_desistio(cls):
        return Q(via=cls.Via.SAE, estado=cls.Estado.DESISTIO)

    @property
    def esta_cerrado(self):
        return self.estado in self.ESTADOS_CERRADOS

    @property
    def se_fue(self):
        return self.estado in self.ESTADOS_PERDIDOS

    @property
    def vencido(self):
        return not self.esta_cerrado and self.compromiso is not None and self.compromiso < timezone.localdate()

    @property
    def alerta(self):
        """La misma regla de q_alerta. Requiere con_ultima_consulta()."""
        if self.se_fue:
            return self.Alerta.NO_SIGUE
        if self.esta_cerrado:
            return self.Alerta.EFECTIVA
        if self.ultima_consulta is None:
            return self.Alerta.SIN_ATENDER
        return self.Alerta.ATRASADA if self.vencido else self.Alerta.EN_GESTION

    def estados_posibles(self, usuario):
        """Los de su tipo, según quién anota. Retirarse supone haber estado matriculado."""
        posibles = list(self.ESTADOS_POR_TIPO[self.Tipo(self.tipo)])
        if self.estado not in [*self.ESTADOS_LOGRADOS, self.Estado.RETIRADO]:
            posibles.remove(self.Estado.RETIRADO)
        if not usuario.has_perm(permisos.RESOLVER):
            posibles = [e for e in posibles if e not in self.ESTADOS_DE_DIRECCION]
        return posibles

    def clean(self):
        if self.tipo and self.via and (self.tipo == self.Tipo.CONTINUIDAD) != (self.via == self.Via.VIGENTE):
            raise ValidationError(
                {"via": "La nómina de vigentes es solo para continuidad, y continuidad solo usa esa vía."}
            )

    # --- Seguimiento ----------------------------------------------------

    @transaction.atomic
    def anotar(
        self, *, usuario, fecha, medio, nota, estado, responsable="", proxima_accion="", compromiso=None,
        respaldo="", destino="", causa="", respondio=True,
    ):
        """Registra un contacto con la familia y deja el registro en el estado resultante.

        Si la familia no respondió, el caso no cambia de manos: no hubo una segunda indecisión.
        """
        # Se valida contra lo guardado, por si otra persona anotó mientras tanto.
        Registro.objects.select_for_update().get(pk=self.pk)
        self.refresh_from_db()
        estado = self.Estado(estado)
        if estado not in self.estados_posibles(usuario):
            raise ValidationError(f"«{estado.label}» no corresponde a este registro.")
        if fecha > timezone.localdate():
            raise ValidationError("La fecha del contacto no puede ser futura.")
        if not nota.strip():
            raise ValidationError("Escribe qué se conversó.")
        con_motivo = estado in self.ESTADOS_CON_MOTIVO
        if con_motivo and not (destino and causa):
            raise ValidationError("Si el estudiante no sigue, indica a dónde va y la causa.")
        logrado = estado in self.ESTADOS_LOGRADOS
        if logrado and not respaldo.strip():
            raise ValidationError("Para confirmar la matrícula, indica el folio o respaldo.")
        # Al solicitar un cierre, lo que sigue ya se sabe: que Dirección lo valide.
        en_gestion = estado not in self.ESTADOS_CERRADOS and estado != self.Estado.CIERRE_SOLICITADO
        if en_gestion:
            if not (proxima_accion.strip() and compromiso):
                raise ValidationError("Mientras el caso siga abierto, indica la próxima acción y su fecha.")
            if compromiso < fecha:
                raise ValidationError("La próxima acción no puede ser anterior al contacto.")

        if respondio and not usuario.has_perm(permisos.RESOLVER) and self._pasa_a_direccion(estado):
            responsable = self.Responsable.DIRECCION
        self.responsable = responsable or self.responsable
        self.estado = estado
        self.proxima_accion = proxima_accion.strip() if en_gestion else ""
        self.compromiso = compromiso if en_gestion else None
        if logrado:
            self.respaldo, self.fecha_matricula = respaldo.strip(), fecha
        elif estado != self.Estado.RETIRADO:  # quien se retira sí estuvo matriculado
            self.respaldo, self.fecha_matricula = "", None
        self.destino = destino if con_motivo else ""
        self.causa = causa if con_motivo else ""
        self.actualizado_por = usuario
        self.save()
        # El caso puede cambiar después: el folio o el motivo de este momento quedan en el historial.
        detalle = "" if respondio else Gestion.SIN_RESPUESTA
        if logrado:
            detalle = f"Respaldo: {self.respaldo}"
        elif con_motivo:
            detalle = f"{self.get_destino_display()}: {self.get_causa_display().lower()}"
        return Gestion.objects.create(
            registro=self, usuario=usuario, fecha=fecha, medio=medio, nota=nota.strip(), estado=estado,
            detalle=detalle,
        )

    def anotar_sin_respuesta(self, usuario):
        """El registro de un clic: se llamó, nadie contestó y se vuelve a llamar el próximo día hábil."""
        hoy = timezone.localdate()
        return self.anotar(
            usuario=usuario, fecha=hoy, medio=Gestion.Medio.TELEFONO, nota="No contestó el teléfono.",
            estado=self.estado, responsable=self.responsable, proxima_accion="Volver a llamar",
            compromiso=proximo_dia_habil(hoy), respondio=False,
        )

    def _pasa_a_direccion(self, nuevo):
        """Casos borde y cierres, siempre; la indecisión, si ya venía del contacto anterior."""
        if nuevo == self.Estado.INDECISION:
            return self.estado == self.Estado.INDECISION
        return nuevo in (self.Estado.CASO_BORDE, self.Estado.CIERRE_SOLICITADO)


class Gestion(models.Model):
    """Un contacto con la familia. No se edita ni se borra: si hay un error, se anota otro."""

    class Medio(models.TextChoices):
        TELEFONO = "telefono", "Teléfono"
        ENTREVISTA = "entrevista", "Entrevista"
        CORREO = "correo", "Correo"
        VISITA = "visita", "Visita al colegio"

    SIN_RESPUESTA = "Sin respuesta"

    registro = models.ForeignKey(Registro, on_delete=models.PROTECT, related_name="gestiones")
    fecha = models.DateField()
    medio = models.CharField(max_length=12, choices=Medio.choices)
    nota = models.TextField("qué se conversó", max_length=600)
    estado = models.CharField("resultado", max_length=20, choices=Registro.Estado.choices)
    detalle = models.CharField(max_length=160, blank=True)
    # PROTECT: una cuenta con historial se desactiva, no se borra.
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha", "-pk"]
        verbose_name = "gestión"
        verbose_name_plural = "gestiones"

    @property
    def es_reservada(self):
        """Lo conversado en un caso borde: solo lo leen Dirección y quien lo anotó."""
        return self.estado == Registro.Estado.CASO_BORDE

    def puede_leer(self, usuario):
        return not self.es_reservada or self.usuario_id == usuario.pk or usuario.has_perm(permisos.RESOLVER)


class Movimiento(models.Model):
    """Quién sacó o ingresó datos de estudiantes en un archivo, cuándo y de qué colegios."""

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    fecha = models.DateTimeField(auto_now_add=True)
    anio = models.PositiveSmallIntegerField("año")
    colegios = models.TextField()
    personas = models.PositiveIntegerField("estudiantes incluidos")

    class Meta:
        abstract = True
        ordering = ["-fecha"]

    def __str__(self):
        return f"{self.usuario} · {self.anio} · {timezone.localtime(self.fecha):%d-%m-%Y %H:%M}"


class Descarga(Movimiento):
    class Meta(Movimiento.Meta):
        verbose_name = "descarga de planilla"
        verbose_name_plural = "descargas de planillas"


class Carga(Movimiento):
    class Meta(Movimiento.Meta):
        verbose_name = "carga de nómina"
        verbose_name_plural = "cargas de nóminas"
