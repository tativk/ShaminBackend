from django.db.models import Case, IntegerField, Value, When
from orders.models import Order


def blocking_orders(code):
    # Prefer a historical redemption over a pending payment for the same legacy code.
    return (Order.objects.filter(coupon_code__iexact=code)
            .exclude(status__in=(Order.Status.FAILED, Order.Status.CANCELLED), payment_ref_id='')
            .annotate(priority=Case(When(status=Order.Status.PENDING, payment_ref_id='', then=Value(1)),
                                    default=Value(0), output_field=IntegerField()))
            .order_by('priority', '-created_at', '-id'))
