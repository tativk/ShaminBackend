from collections import Counter
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from orders.models import Order
from orders.services.base import VerifyRequest
from orders.services.factory import get_payment_service
from orders.services.stock import release_stock


class Command(BaseCommand):
    help = 'Reconcile Zarinpal orders whose 15-minute stock reservation is due.'

    def add_arguments(self, parser):
        parser.add_argument('--repair-manual', type=int, metavar='ORDER_ID')
        parser.add_argument('--confirm-not-restocked', action='store_true')

    def handle(self, *args, **options):
        if settings.PAYMENT_SERVICE != 'zarinpal' or not settings.ZARINPAL_MERCHANT_ID:
            raise CommandError('Configure Zarinpal before running reconciliation.')
        service = get_payment_service()
        if options['repair_manual'] is not None:
            with transaction.atomic():
                order = Order.objects.select_for_update().filter(pk=options['repair_manual'],
                        status=Order.Status.CANCELLED, payment_ref_id='').first()
                if not order:
                    raise CommandError('Expected a cancelled order without a payment reference.')
                if order.stock_released_at:
                    self.stdout.write('Already restocked.')
                    return
                for item in order.items.all():
                    self.stdout.write(f'product={item.product_id} quantity={item.quantity}')
                if not options['confirm_not_restocked']:
                    self.stdout.write('Preview only. Confirm the old manual cancellation was never restocked.')
                    return
                if order.payment_authority:
                    result = service.verify_payment(VerifyRequest(order.payment_authority, order.total_price))
                    if result.success or result.retryable:
                        raise CommandError('Payment is confirmed or unresolved; stock unchanged.')
                release_stock(order)
                self.stdout.write('Restocked.')
            return
        due = Order.objects.filter(
            status=Order.Status.PENDING, created_at__lte=timezone.now() - timedelta(minutes=15),
            payment_ref_id='', payment_authority__isnull=False,
        ).exclude(payment_authority='').exclude(payment_authority__startswith='MOCK-')
        self.stdout.write(f'{timezone.now().isoformat()} checking overdue orders')
        counts = Counter()
        for record in list(due.order_by('pk').values('pk', 'payment_authority', 'total_price')):
            authority = record['payment_authority']
            gateway_status = service.payment_status(authority)
            ref_id = ''
            if gateway_status not in ('FAILED', 'REVERSED'):
                if gateway_status == 'IN_BANK':
                    counts['deferred'] += 1
                    self.stdout.write(f"order={record['pk']} deferred: IN_BANK")
                    continue
                result = service.verify_payment(VerifyRequest(authority, record['total_price']))
                if result.success:
                    ref_id = result.ref_id
                elif result.retryable or gateway_status in ('PAID', 'VERIFIED'):
                    counts['deferred'] += 1
                    self.stdout.write(f"order={record['pk']} deferred: inquiry={gateway_status or 'unavailable'} verification inconclusive")
                    continue
            with transaction.atomic():
                order = due.select_for_update().filter(
                    pk=record['pk'], payment_authority=authority, total_price=record['total_price'],
                ).first()
                if order is None:
                    continue
                order.status = Order.Status.PAID if ref_id else Order.Status.CANCELLED
                order.payment_ref_id = ref_id
                order.save(update_fields=['status', 'payment_ref_id', 'updated_at'])
                if not ref_id:
                    release_stock(order)
                counts[order.status] += 1
        self.stdout.write('paid={paid} cancelled={cancelled} deferred={deferred}'.format_map(counts))
