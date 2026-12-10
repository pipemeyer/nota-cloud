# Nota Cloud

Plataforma propia de gobernanza de datos y ecosistema operativo escolar. "Nota Cloud" es un nombre de trabajo: la marca se define por instalación y no está escrita en el código.

Clientes previstos: Corporación Educacional El Bosque y SERT Chile. SERT es el piloto; lo que se construya ahí se reutiliza en El Bosque.

**Estado:** base técnica inicial y primer módulo del piloto SERT (inventario de datos y solicitudes de derechos), con datos ficticios para revisión.

## Decisiones base

- **Stack:** Django y PostgreSQL.
- **Una instalación por cliente**, cada una en su propia cuenta de AWS. El código y la infraestructura como código son compartidos; base de datos, claves, almacenamiento, respaldos, IAM y logs quedan aislados por cliente.
- **Marca configurable:** nombre, color y logo se leen desde variables de entorno (`NOTA_BRAND_*`). No escribir nombres de clientes en el código ni en las interfaces.
- **Datos sensibles:** ninguna plantilla ni ejemplo debe contener datos personales reales. Los archivos `.env` reales nunca se versionan.
- **Cambios de base:** si una propuesta contradice estas decisiones, se señala antes de implementarla.

## Estructura

```
nota/              configuración del proyecto (settings, urls, wsgi)
core/              app base: salud del servicio, marca y plantilla base
privacidad/        inventario de datos personales y solicitudes de derechos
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

## Módulo de privacidad (piloto SERT)

- **Inventario** (`/privacidad/inventario/`): cada dato personal con qué es, de quién, para qué se usa, base de licitud, en qué sistema está, qué roles lo ven, si es sensible, su nivel de acceso (común, caso reservado, entrega a terceros) y si puede procesarse con IA. Un caso reservado nunca se marca como apto para IA.
- **Solicitudes de derechos** (`/privacidad/solicitudes/`): acceso, rectificación, supresión, oposición, portabilidad y bloqueo temporal. Estados: recibida, en revisión, prorrogada y respondida (acogida, acogida en parte o denegada). Cada cambio queda en el historial y una solicitud respondida no se reabre.
- **Plazos** (`privacidad/plazos.py`), según el art. 11 de la Ley 19.628 modificada por la Ley 21.719: 30 días corridos desde el ingreso, prorrogables una sola vez por 30 días corridos con motivo; el bloqueo temporal se responde en 2 días hábiles y no se prorroga. Los días hábiles excluyen fines de semana y los feriados cargados en el admin.
- **Permisos por rol**: grupos de Django (encargado de datos, revisor de solicitudes, consulta) definen qué puede hacer cada persona; los datos sensibles y casos reservados solo los ven los roles listados en «quién lo ve» o quien tiene permiso para ver todos. La matriz vigente está en `/privacidad/permisos/` y se ajusta en el admin. Detalle y supuestos por validar en [privacidad/PERMISOS.md](privacidad/PERMISOS.md).
- Las pantallas piden sesión (`/cuenta/ingresar/`). Para revisar con datos ficticios:

```bash
python manage.py migrate
python manage.py crear_roles                 # grupos de acceso por defecto
python manage.py createsuperuser
python manage.py cargar_datos_ficticios      # --borrar para recargar, --usuarios-demo para cuentas por rol
python manage.py runserver
```

Los sistemas, roles y datos de la carga ficticia son genéricos y se reemplazan por los reales al terminar el levantamiento con SERT.

## Pendientes

- Infraestructura como código en AWS (RDS, S3 con KMS, Textract, Bedrock).
- Autenticación centralizada (SSO) y recuperación de clave.
- Privacidad: validar la matriz de permisos con SERT, brechas de seguridad y bóveda de datos sensibles.

## Demo publicada (Render)

Para mostrar el avance a terceros hay una demo con datos ficticios descrita en `render.yaml`. No es una instalación de cliente: las instalaciones reales siguen yendo en la cuenta de AWS de cada cliente.

- En Render: **New → Blueprint**, elegir este repositorio y, cuando lo pida, escribir una clave para `NOTA_DEMO_CLAVE`.
- Cada arranque (`bin/render-start.sh`) migra, crea los roles y recarga los datos ficticios, con las cuentas `demo.encargado`, `demo.revisor` y `demo.consulta`, todas con la clave de `NOTA_DEMO_CLAVE`. Lo que se cambie durante una revisión se pierde al reiniciar.
- Plan gratuito: el servicio se duerme tras 15 minutos sin visitas (la primera carga tarda cerca de un minuto) y la base gratuita de Render vence a los 30 días.
- Los estáticos los sirve la propia app con WhiteNoise.
