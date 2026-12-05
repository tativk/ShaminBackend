"""Local test settings. Never deploy this package."""
import os
from pathlib import Path

os.environ.update(USE_SQLITE='True', DJANGO_DEBUG='True', PAYMENT_SERVICE='mock', SMS_PROVIDER='console')
from config.settings import *  # noqa: F403,E402

ROOT = Path(__file__).resolve().parent
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ROOT / 'db-local.sqlite3'}}
DATABASE_ROUTERS = []
ALLOWED_HOSTS = ['localhost', '127.0.0.1']
CORS_ALLOWED_ORIGINS = ['http://localhost:3000', 'http://127.0.0.1:3000']
DEBUG = True
PAYMENT_SERVICE = 'mock'
SMS_PROVIDER = 'console'
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
MEDIA_ROOT = ROOT / 'media'
CACHES = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}}
