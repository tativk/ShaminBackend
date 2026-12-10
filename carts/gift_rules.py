import re
import secrets
from decimal import Decimal

from django.db.models import Q

WEIGHTS = (10, 15, 20, 30, 50, 100)
PATTERN = r'^SG1-(10|15|20|30|50|100)-[0-9A-F]{24}$'


def make_code(weight):
    assert weight in WEIGHTS
    return f'SG1-{weight}-{secrets.token_hex(12).upper()}'


def weight_of(code):
    match = re.fullmatch(PATTERN, code or '')
    return int(match[1]) if match else None


def discount_for(coupon, items):
    weight = weight_of(coupon.code)
    base = sum((i.line_total for i in items if weight is None or
                (i.product.category == 'perfume' and i.weight_grams == weight)), Decimal('0'))
    return (base * coupon.discount_percent / 100).quantize(Decimal('0.01'))


def live_orders():
    from orders.models import Order
    return Order.objects.filter(~Q(status__in=['cancelled', 'failed']) | ~Q(payment_ref_id=''))
