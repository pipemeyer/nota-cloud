from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils import timezone

from .models import Curso, Gestion, Registro, proximo_dia_habil


class RegistroForm(forms.ModelForm):
    class Meta:
        model = Registro
        fields = ["tipo", "via", "curso", "estudiante", "rut", "apoderado", "telefono", "correo"]

    def __init__(self, *args, cursos, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["curso"].queryset = cursos
        if self.instance.pk:
            del self.fields["tipo"]  # los estados dependen del tipo: no cambia
        else:
            self.fields["apoderado"].required = True

    def clean(self):
        datos = super().clean()
        if not datos.get("telefono") and not datos.get("correo"):
            self.add_error("telefono", "Indica al menos un teléfono o un correo del apoderado.")
        curso = datos.get("curso")
        if curso and datos.get("estudiante") and datos.get("apoderado"):
            mismo = Q(estudiante__iexact=datos["estudiante"], apoderado__iexact=datos["apoderado"])
            if datos.get("rut"):
                mismo |= Q(rut=datos["rut"])
            repetido = Registro.objects.filter(
                mismo, curso__colegio=curso.colegio, curso__anio=curso.anio,
            ).exclude(pk=self.instance.pk)
            if repetido.exists():
                raise ValidationError("Este estudiante ya está en el registro de ese año.")
        return datos

    def clean_rut(self):
        """Un solo formato, 12345678-9, para reconocer repetidos."""
        limpio = "".join(c for c in self.cleaned_data["rut"].upper() if c.isalnum())
        return f"{limpio[:-1]}-{limpio[-1]}" if len(limpio) > 1 else limpio


class GestionForm(forms.Form):
    fecha = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    medio = forms.ChoiceField(choices=Gestion.Medio.choices)
    nota = forms.CharField(
        label="Qué se conversó", max_length=600, widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Anota solo lo necesario, sin diagnósticos ni detalles de otras personas. "
                  "En un caso borde, esto lo leen solo Dirección y tú.",
    )
    estado = forms.ChoiceField(label="Resultado")
    respaldo = forms.CharField(label="Folio o respaldo de la matrícula", max_length=60, required=False)
    proxima_accion = forms.CharField(label="Próxima acción", max_length=160, required=False)
    compromiso = forms.DateField(
        label="Fecha de cumplimiento", required=False,
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    responsable = forms.ChoiceField(choices=Registro.Responsable.choices, required=False)
    destino = forms.ChoiceField(
        label="A dónde va", required=False, choices=[("", "Elegir")] + Registro.Destino.choices,
    )
    causa = forms.ChoiceField(required=False, choices=[("", "Elegir")] + Registro.Causa.choices)

    def __init__(self, *args, registro, usuario, **kwargs):
        # Una fecha que ya pasó no sirve para lo que sigue: se propone el próximo día hábil.
        hoy = timezone.localdate()
        compromiso, ayuda = registro.compromiso, ""
        if compromiso is None or compromiso < hoy:
            ayuda = "Es el próximo día hábil. Cámbiala si acordaste otra."
            if compromiso:
                ayuda = f"Vencía el {compromiso:%d-%m-%Y}. {ayuda}"
            compromiso = proximo_dia_habil(hoy)
        kwargs["initial"] = {
            "fecha": timezone.localdate(), "estado": registro.estado, "proxima_accion": registro.proxima_accion,
            "compromiso": compromiso, "responsable": registro.responsable, "respaldo": registro.respaldo,
            "destino": registro.destino, "causa": registro.causa,
            **(kwargs.get("initial") or {}),
        }
        super().__init__(*args, **kwargs)
        self.fields["estado"].choices = [(e.value, e.label) for e in registro.estados_posibles(usuario)]
        self.fields["compromiso"].help_text = ayuda
        self.fields["fecha"].widget.attrs["max"] = timezone.localdate().isoformat()


class NominaForm(forms.Form):
    archivo = forms.FileField(
        label="Nómina de SIGE (.xlsx)", widget=forms.ClearableFileInput(attrs={"accept": ".xlsx"}),
    )

    def clean_archivo(self):
        archivo = self.cleaned_data["archivo"]
        if archivo.size > 5 * 1024 * 1024:
            raise ValidationError("El archivo pesa más de 5 MB.")
        return archivo


class VacantesForm(forms.ModelForm):
    class Meta:
        model = Curso
        fields = ["cupo", "vacantes"]
