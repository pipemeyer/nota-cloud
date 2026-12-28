#!/usr/bin/env bash
# Arranque de la demo publicada en Render. Cada arranque deja la base con los
# datos ficticios de siempre: lo que se cambie durante una revisión se pierde
# al reiniciar, y nunca hay datos reales.
set -euo pipefail
# Las cuentas demo son compartidas: no pueden tener un segundo factor personal.
export NOTA_SEGUNDO_FACTOR=0
# Ni límite de intentos: cualquiera que sepa el usuario podría bloquear la demo.
export NOTA_LIMITE_INTENTOS=0
python manage.py migrate --noinput
python manage.py crear_roles
python manage.py cargar_datos_ficticios --borrar --usuarios-demo
python manage.py cargar_matricula_ficticia --borrar --usuarios-demo
exec gunicorn nota.wsgi:application --bind "0.0.0.0:${PORT:-8000}" --workers 2
