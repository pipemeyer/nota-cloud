"""Configuración de Nota Cloud.

Todo lo que cambia entre instalaciones (marca, base de datos, hosts, secretos)
viene de variables de entorno. No escribir nombres de clientes en este archivo.
"""

import os
from datetime import timedelta
from email.utils import formataddr
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def env(name, default=None):
    # Una variable vacía (por ejemplo, copiada sin completar desde una plantilla
    # .env.example) se trata como no definida y usa el valor por defecto.
    value = os.environ.get(name) or default
    if value is None:
        raise RuntimeError(f"Falta la variable de entorno {name}")
    return value


DEBUG = env("DJANGO_DEBUG", "0") == "1"

SECRET_KEY = env("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise RuntimeError("DJANGO_SECRET_KEY es obligatoria fuera de DEBUG")
    SECRET_KEY = "dev-only-insecure-key"

ALLOWED_HOSTS = [
    h.strip()
    for h in env("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if h.strip()
]
# En Render, el nombre público del servicio llega en esta variable.
if os.environ.get("RENDER_EXTERNAL_HOSTNAME"):
    ALLOWED_HOSTS.append(os.environ["RENDER_EXTERNAL_HOSTNAME"])
CSRF_TRUSTED_ORIGINS = [f"https://{h}" for h in ALLOWED_HOSTS if h not in ("localhost", "127.0.0.1")]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "axes",
    "django_otp",
    "django_otp.plugins.otp_totp",
    "core",
    "avisos",
    "privacidad",
    "matricula",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django_otp.middleware.OTPMiddleware",
    "core.middleware.SegundoFactorMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",  # siempre al final
]

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",  # siempre primero: corta si hay bloqueo
    "django.contrib.auth.backends.ModelBackend",
]

ROOT_URLCONF = "nota.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.brand",
                "avisos.context_processors.avisos",
            ],
        },
    },
]

WSGI_APPLICATION = "nota.wsgi.application"

# PostgreSQL en toda instalación. Solo en desarrollo (DJANGO_DEBUG=1) y sin
# POSTGRES_HOST definido se usa SQLite local, para levantar el proyecto sin
# tener un servidor de base de datos.
if DEBUG and not os.environ.get("POSTGRES_HOST"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": env("POSTGRES_DB", "nota"),
            "USER": env("POSTGRES_USER", "nota"),
            "PASSWORD": env("POSTGRES_PASSWORD", ""),
            "HOST": env("POSTGRES_HOST"),
            "PORT": env("POSTGRES_PORT", "5432"),
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-cl"
TIME_ZONE = "America/Santiago"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# Archivos estáticos servidos por la propia app (sin servidor web aparte).
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        if DEBUG
        else "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Login propio: el del admin solo acepta cuentas con acceso al admin (is_staff).
LOGIN_URL = "ingresar"
LOGIN_REDIRECT_URL = "inicio"
LOGOUT_REDIRECT_URL = "ingresar"

# Marca por instalación: se configura con variables NOTA_BRAND_* y NOTA_INSTALLATION.
BRAND = {
    "name": env("NOTA_BRAND_NAME", "Nota Cloud"),
    "installation": env("NOTA_INSTALLATION", "dev"),
    "primary_color": env("NOTA_BRAND_COLOR", "#185FA5"),
    "logo_url": env("NOTA_BRAND_LOGO_URL", ""),
}

# Correo de los avisos, por SMTP (en AWS, el de Amazon SES). Sin NOTA_CORREO_HOST
# no se manda nada y los avisos quedan solo dentro de la app.
CORREO_ACTIVO = bool(os.environ.get("NOTA_CORREO_HOST"))
if CORREO_ACTIVO:
    EMAIL_HOST = env("NOTA_CORREO_HOST")
    EMAIL_PORT = int(env("NOTA_CORREO_PUERTO", "587"))
    EMAIL_HOST_USER = env("NOTA_CORREO_USUARIO")
    EMAIL_HOST_PASSWORD = env("NOTA_CORREO_CLAVE")
    # El puerto 465 usa TLS desde el inicio; el 587, STARTTLS. Siempre va cifrado.
    EMAIL_USE_SSL = EMAIL_PORT == 465
    EMAIL_USE_TLS = not EMAIL_USE_SSL
    EMAIL_TIMEOUT = 10
    DEFAULT_FROM_EMAIL = formataddr((BRAND["name"], env("NOTA_CORREO_REMITENTE")))
    # Dirección del sitio para los enlaces del correo, por ejemplo https://nota.ejemplo.cl
    URL_PUBLICA = env("NOTA_URL_PUBLICA").rstrip("/")

# Límite de intentos de clave, por usuario: detrás de un balanceador la IP no es
# confiable. Vale para el login propio y el del admin.
AXES_ENABLED = env("NOTA_LIMITE_INTENTOS", "1") == "1"
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = timedelta(minutes=15)
AXES_LOCKOUT_PARAMETERS = ["username"]
SILENCED_SYSTEM_CHECKS = ["axes.W006"]  # pide sumar la IP; ver el motivo arriba
AXES_RESET_ON_SUCCESS = True
# Insistir durante el bloqueo no lo alarga.
AXES_RESET_COOL_OFF_ON_FAILURE_DURING_LOCKOUT = False
AXES_LOCKOUT_TEMPLATE = "core/bloqueado.html"

# Segundo factor (aplicación de códigos) obligatorio para todas las cuentas,
# salvo en desarrollo o donde se apague a propósito (la demo de cuentas compartidas).
SEGUNDO_FACTOR = env("NOTA_SEGUNDO_FACTOR", "0" if DEBUG else "1") == "1"
OTP_TOTP_ISSUER = BRAND["name"]
OTP_ADMIN_HIDE_SENSITIVE_DATA = True

# HTTPS obligatorio fuera de desarrollo. El balanceador debe enviar
# X-Forwarded-Proto; el chequeo de salud interno queda exento.
SECURE_SSL_REDIRECT = not DEBUG
SECURE_REDIRECT_EXEMPT = [r"^salud/$"]
SECURE_HSTS_SECONDS = 0 if DEBUG else 60 * 60 * 24 * 30
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
