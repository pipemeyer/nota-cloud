from django import forms


class CodigoForm(forms.Form):
    codigo = forms.RegexField(
        r"^[0-9]{6}$", label="Código de 6 dígitos",
        error_messages={"required": "Escribe el código.", "invalid": "El código tiene 6 dígitos."},
        widget=forms.TextInput(attrs={
            "inputmode": "numeric", "autocomplete": "one-time-code", "maxlength": 6, "autofocus": True,
        }),
    )
