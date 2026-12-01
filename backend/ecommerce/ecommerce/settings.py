"""
Configuracion de Django para el ecommerce Bloque Mundo.

Los datos sensibles (base de datos, Mercado Pago, email) se leen del
archivo .env (ver .env.example).
"""

from datetime import timedelta
from pathlib import Path

from decouple import AutoConfig, Csv

BASE_DIR = Path(__file__).resolve().parent.parent

# Lee las variables del archivo .env que esta en backend/ecommerce/
config = AutoConfig(search_path=BASE_DIR)


# ----------------------------------------------------------------------
# Seguridad
# ----------------------------------------------------------------------
SECRET_KEY = config('SECRET_KEY', default='django-insecure-solo-para-desarrollo-local')
DEBUG = config('DEBUG', default=True, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1', cast=Csv())

# El frontend (Vite) corre en otro puerto; en desarrollo se permiten
# localhost y los tuneles ngrok usados para probar Mercado Pago.
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOWED_ORIGIN_REGEXES = [
    r"^https://.*\.ngrok-free\.dev$",
    r"^https://.*\.ngrok-free\.app$",
    r"^https://.*\.ngrok\.app$",
    r"^http://localhost:\d+$",
    r"^http://127\.0\.0\.1:\d+$",
]
CSRF_TRUSTED_ORIGINS = [
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://localhost:5173",
]


# ----------------------------------------------------------------------
# Aplicaciones
# ----------------------------------------------------------------------
INSTALLED_APPS = [
    'jazzmin',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'corsheaders',
    'django_filters',
    'rest_framework',
    'drf_spectacular',
    'usuarios',
    'categorias',
    'productos',
    'carrito',
    'ordenes',
    'pagos',
    'envios',
    'ofertas',
    'deseos',
    'reseñas',
    'cupones',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'ordenes.middleware.CancelarComprasVencidasMiddleware',
]

# Una compra sin pagar se cancela sola pasado este tiempo: vuelven el stock
# y los productos al carrito. El link de pago de Mercado Pago vence igual.
MINUTOS_PARA_PAGAR = config('MINUTOS_PARA_PAGAR', default=30, cast=int)

# En produccion (DEBUG=False) WhiteNoise sirve los archivos estaticos
# generados con collectstatic. En desarrollo los sirve runserver.
if not DEBUG:
    MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')

ROOT_URLCONF = 'ecommerce.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'ecommerce.wsgi.application'


# ----------------------------------------------------------------------
# Base de datos PostgreSQL
# Las tablas del negocio se crean con los scripts de la carpeta database/.
# Django solo crea sus tablas internas (sesiones, admin, permisos).
# ----------------------------------------------------------------------
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': config('DB_NAME', default='bloque_mundo'),
        'USER': config('DB_USER', default='postgres'),
        'PASSWORD': config('DB_PASSWORD', default=''),
        'HOST': config('DB_HOST', default='127.0.0.1'),
        'PORT': config('DB_PORT', default='5432'),
    }
}

AUTH_USER_MODEL = 'usuarios.Usuario'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

DEFAULT_AUTO_FIELD = 'django.db.models.AutoField'

# Los tests crean la base de prueba con los scripts SQL de database/
TEST_RUNNER = 'ecommerce.test_runner.BloqueMundoTestRunner'


# ----------------------------------------------------------------------
# Idioma y hora
# Las columnas de fecha de la base son TIMESTAMP (sin zona horaria), por
# eso se guarda la hora local de Argentina.
# ----------------------------------------------------------------------
LANGUAGE_CODE = 'es-ar'
TIME_ZONE = 'America/Argentina/Buenos_Aires'
USE_I18N = True
USE_TZ = False


# ----------------------------------------------------------------------
# Archivos estaticos e imagenes subidas
# ----------------------------------------------------------------------
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'


# ----------------------------------------------------------------------
# API REST
# ----------------------------------------------------------------------
REST_FRAMEWORK = {
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.AllowAny',
    ],
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 10,
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=1),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'UPDATE_LAST_LOGIN': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',
}


# ----------------------------------------------------------------------
# Email (comprobante de compra)
# Sin EMAIL_HOST en el .env, los mails se muestran en la consola del
# servidor en lugar de enviarse.
# ----------------------------------------------------------------------
EMAIL_HOST = config('EMAIL_HOST', default='')
if EMAIL_HOST:
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
    EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=True, cast=bool)
    EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
    EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
else:
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
DEFAULT_FROM_EMAIL = config('EMAIL_FROM', default='Bloque Mundo <no-reply@bloquemundo.com>')


# ----------------------------------------------------------------------
# Mercado Pago
# ----------------------------------------------------------------------
MERCADOPAGO_PUBLIC_KEY = config('MERCADOPAGO_PUBLIC_KEY', default='')
MERCADOPAGO_ACCESS_TOKEN = config('MERCADOPAGO_ACCESS_TOKEN', default='')
MERCADOPAGO_CURRENCY_ID = config('MERCADOPAGO_CURRENCY_ID', default='ARS')
MERCADOPAGO_WEBHOOK_URL = config('MERCADOPAGO_WEBHOOK_URL', default='')
MERCADOPAGO_SUCCESS_URL = config('MERCADOPAGO_SUCCESS_URL', default='')
MERCADOPAGO_FAILURE_URL = config('MERCADOPAGO_FAILURE_URL', default='')
MERCADOPAGO_PENDING_URL = config('MERCADOPAGO_PENDING_URL', default='')


# ----------------------------------------------------------------------
# Panel de administracion (Jazzmin)
# ----------------------------------------------------------------------
JAZZMIN_SETTINGS = {
    "site_title": "Bloque Mundo Admin",
    "site_header": "Bloque Mundo",
    "site_brand": "Bloque Mundo",
    "welcome_sign": "Bienvenido a Bloque Mundo",
    "copyright": "Bloque Mundo",
    "search_model": ["productos.Producto", "ordenes.Orden"],
    "topmenu_links": [
        {"name": "Inicio", "url": "admin:index"},
    ],
    "show_sidebar": True,
    "navigation_expanded": True,
    "hide_models": ["auth.Group"],
    "order_with_respect_to": ["ordenes", "productos", "ofertas", "categorias", "cupones", "envios", "usuarios"],
    "custom_links": {
        "productos": [{
            "name": " Inventario critico",
            "url": "/admin/productos/producto/?stock__lte=3",
            "icon": "fas fa-chart-line",
            "permissions": ["productos.view_producto"]
        }, {
            "name": " Productos agotados",
            "url": "/admin/productos/producto/?stock__exact=0",
            "icon": "fas fa-exclamation-triangle",
            "permissions": ["productos.view_producto"]
        }],
        "ordenes": [{
            "name": " Compras pendientes",
            "url": "/admin/ordenes/orden/?estado__exact=pendiente",
            "icon": "fas fa-clock",
            "permissions": ["ordenes.view_orden"]
        }, {
            "name": " Compras pagadas",
            "url": "/admin/ordenes/orden/?estado__exact=pagado",
            "icon": "fas fa-dollar-sign",
            "permissions": ["ordenes.view_orden"]
        }],
    },
    "icons": {
        "productos.Producto": "fas fa-box",
        "productos.Pelicula": "fas fa-film",
        "productos.Edad": "fas fa-child",
        "ofertas.Oferta": "fas fa-tag",
        "ofertas.Combo": "fas fa-layer-group",
        "categorias.Categoria": "fas fa-folder",
        "ordenes.Orden": "fas fa-receipt",
        "usuarios.Usuario": "fas fa-user-circle",
        "envios.Envio": "fas fa-shipping-fast",
        "envios.ConfiguracionEnvio": "fas fa-truck",
        "cupones.Cupon": "fas fa-ticket-alt",
        "reseñas.Reseña": "fas fa-comment",
    },
    "default_icon_parents": "fas fa-chevron-circle-right",
    "default_icon_children": "fas fa-circle",
    "related_modal_active": False,
    "use_google_fonts_cdn": True,
    "show_ui_builder": False,
    "changeform_format": "single",
    "language_chooser": False,
}
