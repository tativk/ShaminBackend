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
        for item in order.items.order_by('product_id'):
            Product.objects.filter(pk=item.product_id).update(stock=F('stock') + item.quantity)
    return bool(changed)
