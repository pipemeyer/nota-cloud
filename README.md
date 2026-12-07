# Nota Cloud

Plataforma propia de gobernanza de datos y ecosistema operativo escolar. "Nota Cloud" es un nombre de trabajo: la marca se define por instalación y no está escrita en el código.

Clientes previstos: Corporación Educacional El Bosque y SERT Chile. SERT es el piloto; lo que se construya ahí se reutiliza en El Bosque.

**Estado:** base técnica inicial. Todavía no hay módulos implementados.

## Decisiones base

- **Stack:** Django y PostgreSQL.
- **Una instalación por cliente**, cada una en su propia cuenta de AWS. El código y la infraestructura como código son compartidos; base de datos, claves, almacenamiento, respaldos, IAM y logs quedan aislados por cliente.
- **Marca configurable:** nombre, color y logo se leen desde variables de entorno (`NOTA_BRAND_*`). No escribir nombres de clientes en el código ni en las interfaces.
- **Datos sensibles:** ninguna plantilla ni ejemplo debe contener datos personales reales. Los archivos `.env` reales nunca se versionan.
- **Cambios de base:** si una propuesta contradice estas decisiones, se señala antes de implementarla.

## Estructura

```
nota/              configuración del proyecto (settings, urls, wsgi)
core/              app base: salud del servicio y utilidades comunes
config/instalaciones/   plantillas de variables por instalación (sin secretos)
requirements.txt
manage.py
```

## Desarrollo local

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export DJANGO_DEBUG=1
python manage.py runserver
```

Con `DJANGO_DEBUG=1` no hace falta `DJANGO_SECRET_KEY`. En cualquier otro caso es obligatoria.

Con `DJANGO_DEBUG=1` y sin `POSTGRES_HOST`, el proyecto usa un SQLite local (`db.sqlite3`, ignorado por git) para levantarse sin servidor de base de datos. Para correr contra PostgreSQL, define `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` y `POSTGRES_HOST`. Fuera de DEBUG, `POSTGRES_HOST` es obligatoria.

Las variables vacías (por ejemplo, copiadas sin completar desde una plantilla `.env.example`) usan el valor por defecto.

La marca (`NOTA_BRAND_NAME`, `NOTA_BRAND_COLOR`, `NOTA_BRAND_LOGO_URL`) está disponible en todas las plantillas como `brand` y da nombre al sitio de administración.

Pruebas: `python manage.py test`.

## Pendientes

- Infraestructura como código en AWS (RDS, S3 con KMS, Textract, Bedrock).
- Autenticación y roles.
- Primer módulo del piloto SERT: inventario de datos y solicitudes de derechos.
