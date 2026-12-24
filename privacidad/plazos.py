"""Cálculo de plazos de respuesta según el artículo 11 de la Ley 19.628,
en su texto modificado por la Ley 21.719.

- Regla general: 30 días corridos desde el ingreso de la solicitud,
  prorrogables una sola vez hasta por 30 días corridos.
- Bloqueo temporal: 2 días hábiles desde la recepción.

Días hábiles: lunes a viernes, sin los feriados registrados en el modelo
Feriado. Los feriados se cargan por instalación; no se escriben en el código.
"""

from datetime import date, timedelta

PLAZO_GENERAL_DIAS_CORRIDOS = 30
PRORROGA_DIAS_CORRIDOS = 30
PLAZO_BLOQUEO_DIAS_HABILES = 2
DIAS_AVISO_POR_VENCER = 5
DIAS_ULTIMO_AVISO = 1


def es_dia_habil(dia: date, feriados: set[date]) -> bool:
    return dia.weekday() < 5 and dia not in feriados


def sumar_dias_habiles(desde: date, dias: int, feriados: set[date]) -> date:
    """Devuelve el día hábil número `dias` contado desde el día siguiente a `desde`."""
    actual = desde
    contados = 0
    while contados < dias:
        actual += timedelta(days=1)
        if es_dia_habil(actual, feriados):
            contados += 1
    return actual


def sumar_dias_corridos(desde: date, dias: int) -> date:
    return desde + timedelta(days=dias)
