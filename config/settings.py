import os
from datetime import timedelta
from pathlib import Path
import environ
env = environ.Env()

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# .env must live next to manage.py (BASE_DIR / '.env')
environ.Env.read_env(BASE_DIR / '.env')
load_dotenv(BASE_DIR / '.env')  # idempotent; keeps os.getenv() reads working

USE_SQLITE = os.getenv('USE_SQLITE', '1').strip().lower() in {'1', 'true', 'yes', 'on'}

SECRET_KEY = os.getenv('DJANGO_SECRET_KEY', 'dev-secret-key-change-me')
if not os.getenv('DJANGO_SECRET_KEY'):
    SECRET_KEY = 'dev-secret-key-change-me'

DEBUG = os.getenv('DJANGO_DEBUG', 'False').lower() in {'true', '1', 'yes'}
ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1,[::1]').split(',')
    if host.strip()
]

INSTALLED_APPS = [
    'jazzmin',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Third-party
    'whitenoise.runserver_nostatic',
    'rest_framework',
    'rest_framework_simplejwt',
    'corsheaders',
    'drf_spectacular',
    # Local apps
    'accounts.apps.AccountsConfig',
    'products.apps.ProductsConfig',
    'carts.apps.CartsConfig',
    'orders.apps.OrdersConfig',
    'reviews.apps.ReviewsConfig',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',  # must be first
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'
TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [],
    'APP_DIRS': True,
    'OPTIONS': {
        'context_processors': [
            'django.template.context_processors.request',
            'django.contrib.auth.context_processors.auth',
            'django.contrib.messages.context_processors.messages',
        ],
    },
}]
WSGI_APPLICATION = 'config.wsgi.application'

if USE_SQLITE:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        },
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.getenv('POSTGRES_DB', 'shamin'),
            'USER': os.getenv('POSTGRES_USER', 'postgres'),
            'PASSWORD': os.getenv('POSTGRES_PASSWORD', ''),
            'HOST': os.getenv('POSTGRES_HOST', '127.0.0.1'),
            'PORT': os.getenv('POSTGRES_PORT', '5432'),
        },
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

AUTH_USER_MODEL = 'accounts.User'

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.IsAuthenticated'],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=int(os.getenv('JWT_ACCESS_MINUTES', '15'))),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=int(os.getenv('JWT_REFRESH_DAYS', '7'))),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': False,
    'UPDATE_LAST_LOGIN': True,
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': os.getenv('JWT_SIGNING_KEY', SECRET_KEY),
    'AUTH_HEADER_TYPES': ('Bearer',),
    'AUTH_TOKEN_CLASSES': ['rest_framework_simplejwt.tokens.AccessToken'],
}

SPECTACULAR_SETTINGS = {
    'TITLE': 'Shamin API',
    'DESCRIPTION': 'API documentation for the Shamin e-commerce project.',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
}

CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        'CORS_ALLOWED_ORIGINS',
        'http://localhost:3000,http://127.0.0.1:3000',
    ).split(',')
    if origin.strip()
]

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# پرچم‌های امنیتی production — همه از متغیر محیطی و فقط وقتی DEBUG=False
if not DEBUG:
    SECURE_SSL_REDIRECT = env.bool('SECURE_SSL_REDIRECT', default=False)
    SESSION_COOKIE_SECURE = env.bool('SESSION_COOKIE_SECURE', default=False)
    CSRF_COOKIE_SECURE = env.bool('CSRF_COOKIE_SECURE', default=False)
    SECURE_HSTS_SECONDS = env.int('SECURE_HSTS_SECONDS', default=0)
    if env.bool('BEHIND_PROXY_SSL', default=False):
        SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

SMS_PROVIDER = os.getenv('SMS_PROVIDER', 'console' if DEBUG else 'kavenegar').lower()
# Kavenegar API key: canonical name KAVENEGAR_API_KEY, legacy alias SMS_API_KEY kept
KAVENEGAR_API_KEY = os.getenv('KAVENEGAR_API_KEY', os.getenv('SMS_API_KEY', ''))
# Required only when the Kavenegar provider is actually used in production (DEBUG=False);
# dev/test with SMS_PROVIDER=console still work without any key.
if SMS_PROVIDER == 'kavenegar' and not DEBUG and not KAVENEGAR_API_KEY:
    raise ImproperlyConfigured(
        "KAVENEGAR_API_KEY (or legacy SMS_API_KEY) must be set in the .env file "
        "next to manage.py because SMS_PROVIDER=kavenegar and DEBUG=False."
    )
KAVENEGAR_TEMPLATE = os.getenv('KAVENEGAR_TEMPLATE', os.getenv('SMS_OTP_TEMPLATE', ''))
MELLIPAYAM_USERNAME = os.getenv('MELLIPAYAM_USERNAME', '')
MELLIPAYAM_PASSWORD = os.getenv('MELLIPAYAM_PASSWORD', '')
MELLIPAYAM_FROM = os.getenv('MELLIPAYAM_FROM', os.getenv('SMS_SENDER', ''))

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Tehran'
USE_I18N = True
USE_TZ = True
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

MEDIA_URL = '/media/'

MEDIA_ROOT = BASE_DIR / 'media'




PAYMENT_SERVICE = env('PAYMENT_SERVICE', default='zarinpal').strip().lower()
ZARINPAL_MERCHANT_ID = env('ZARINPAL_MERCHANT_ID', default='').strip()
PAYMENT_CALLBACK_URL = env('PAYMENT_CALLBACK_URL', default='https://shamingallerry.ir/payment/callback')
BACKEND_BASE_URL = env('BACKEND_BASE_URL', default='http://localhost:8000')

# mobin
JAZZMIN_SETTINGS = {
    "site_title": "شامین",
    "site_header": "پنل مدیریت شامین",
    "site_brand": "ShaminBackend",
    "site_icon": None,
    "welcome_sign": "خوش آمدید به پنل مدیریت",
    "show_sidebar": True,
    "navigation_expanded": True,
    "hide_apps": [],
    "order_with_respect_to": ["accounts", "products"],
    "icons": {
        "accounts.User": "fas fa-user",
        "accounts.Address": "fas fa-map-marker",
        "products.Product": "fas fa-box",
        "products.Brand": "fas fa-tag",
    },
    "default_icon_parents": "fas fa-chevron-circle-right",
    "default_icon_children": "fas fa-circle",
    "related_modal_active": False,
    "language_chooser": False,
}

