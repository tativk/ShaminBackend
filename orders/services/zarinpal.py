import logging
import re

import requests

from .base import BasePaymentService, PaymentResult, VerifyResult


logger = logging.getLogger(__name__)


class ZarinpalService(BasePaymentService):
    def __init__(self, merchant_id):
        self.merchant_id = merchant_id

    def _post(self, action, amount=None, **fields):
        if not self.merchant_id:
            return {}, None
        if amount is not None:
            rials = amount * 10
            if rials <= 0 or rials != int(rials):
                return {}, None
            fields['amount'] = int(rials)
        try:
            response = requests.post(
                f'https://payment.zarinpal.com/pg/v4/payment/{action}.json',
                json={'merchant_id': self.merchant_id, **fields},
                timeout=(4, 12), allow_redirects=False,
            )
            body = response.json()
            if not isinstance(body, dict):
                return {}, None
            data, errors = body.get('data'), body.get('errors')
            if response.status_code == 200 and isinstance(data, dict) and data.get('code') in (100, 101):
                return data, data['code']
            code = errors.get('code') if isinstance(errors, dict) else None
            logger.warning('Zarinpal %s: HTTP %s, code %s', action, response.status_code, code)
            return {}, code if response.status_code < 500 else None
        except (requests.RequestException, ValueError):
            logger.warning('Zarinpal %s: no usable response', action)
            return {}, None

    def request_payment(self, payment_req):
        data, code = self._post('request', payment_req.amount, currency='IRR',
                                callback_url=payment_req.callback_url, description=payment_req.description)
        authority = data.get('authority')
        if code == 100 and isinstance(authority, str) and re.fullmatch(r'[A-Za-z0-9]{36}', authority):
            return PaymentResult(True, authority, f'https://payment.zarinpal.com/pg/StartPay/{authority}')
        return PaymentResult(False, error_message='اتصال به زرین‌پال انجام نشد. لطفاً دوباره تلاش کنید.')

    def verify_payment(self, verify_req):
        data, code = self._post('verify', verify_req.amount, authority=verify_req.authority)
        if code in (100, 101) and data.get('ref_id'):
            return VerifyResult(True, ref_id=str(data['ref_id']))
        return VerifyResult(False, retryable=code != -51)

    def payment_status(self, authority):
        data, code = self._post('inquiry', authority=authority)
        return data.get('status') if code == 100 else None
