from django import forms

from .models import Solicitud


class CambioEstadoForm(forms.Form):
    estado = forms.ChoiceField(label="Nuevo estado")
    nota = forms.CharField(
        label="Nota", required=False, widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Obligatoria para prorrogar, denegar o acoger en parte. Al responder, queda como respuesta.",
    )

    def __init__(self, *args, solicitud: Solicitud, **kwargs):
        super().__init__(*args, **kwargs)
        posibles = Solicitud.TRANSICIONES[Solicitud.Estado(solicitud.estado)]
        if solicitud.derecho == Solicitud.Derecho.BLOQUEO:
            posibles = posibles - {Solicitud.Estado.PRORROGADA}
        self.fields["estado"].choices = [
            (e.value, e.label) for e in Solicitud.Estado if e in posibles
        ]
