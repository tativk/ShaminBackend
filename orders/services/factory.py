from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from .mock_payment import MockPaymentService
from .zarinpal import ZarinpalService


def get_payment_service():
    if settings.PAYMENT_SERVICE == 'zarinpal':
        return ZarinpalService(settings.ZARINPAL_MERCHANT_ID)
    if settings.PAYMENT_SERVICE == 'mock' and settings.DEBUG:
        return MockPaymentService(settings.BACKEND_BASE_URL)
    raise ImproperlyConfigured('تنظیمات درگاه پرداخت کامل نیست.')
