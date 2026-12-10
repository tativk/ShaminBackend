from django.db import transaction
from django.db.models import F
from django.utils import timezone

from orders.models import Order
from products.models import Product


@transaction.atomic
def release_stock(order):
    changed = Order.objects.filter(pk=order.pk, stock_released_at__isnull=True,
                                   status__in=[Order.Status.CANCELLED, Order.Status.FAILED],
                                   payment_ref_id='').update(stock_released_at=timezone.now())
    if changed:
        from carts.gift_rules import weight_of, live_orders
        from carts.models import Coupon
        if weight_of(order.coupon_code) and not live_orders().filter(coupon_code=order.coupon_code).exists():
            Coupon.objects.filter(code=order.coupon_code, is_active=False).update(is_active=True)
        for item in order.items.order_by('product_id'):
            Product.objects.filter(pk=item.product_id).update(stock=F('stock') + item.quantity)
    return bool(changed)
