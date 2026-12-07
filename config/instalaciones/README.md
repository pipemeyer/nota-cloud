# Instalaciones

Cada cliente tiene su propia instalación, con su base de datos, claves y cuenta de AWS.
Este directorio solo guarda plantillas sin secretos.

Para una instalación nueva:

1. Copia la plantilla: `cp sert.env.example sert.env`.
2. Completa los valores. Los archivos `*.env` están en `.gitignore`.
3. Carga las variables antes de correr el servicio: `set -a; source config/instalaciones/sert.env; set +a`.

Nunca subas un `.env` real al repositorio.
