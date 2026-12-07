from decimal import Decimal
from unittest.mock import patch
from django.test import TestCase
from rest_framework.test import APIClient
from accounts.models import User, StoreSetting
from carts.models import Cart, ShippingRate
from orders.models import Order
from orders.services.base import PaymentResult, VerifyResult
from products.models import Product
from products.serializers import ProductListSerializer


class CouponCheckoutTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.staff = User.objects.create_user(phone='09121111001', is_staff=True)
        self.a = User.objects.create_user(phone='09121111002')
        self.b = User.objects.create_user(phone='09121111003')
        self.product = Product.objects.create(name='P', category='perfume', price=100, price_15=1000, stock=10)
        self.city = ShippingRate.objects.create(city='شهر تست', cost=0)
        self.data = dict(city=self.city.city, address='نشانی', postal_code='1234567890', shipping_cost=str(StoreSetting.load().shipping_cost))
        self.admin = '/api/cart/admin/coupons/'
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.post(self.admin, dict(code='Once', discount_percent=20)).status_code, 201)

    def prepare(self, user):
        self.client.force_authenticate(user)
        Cart.objects.create(user=user, city=self.city)
        r = self.client.post('/api/cart/items/', dict(product=self.product.pk, weight_grams=15, quantity=2))
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(self.client.post('/api/cart/coupon/', {'code':'once'}).status_code, 200)

    def checkout(self, user):
        self.client.force_authenticate(user)
        return self.client.post('/api/orders/', self.data)

    @patch('orders.views.get_payment_service')
    def test_verified_redemption(self, gateway):
        gateway.return_value.request_payment.return_value = PaymentResult(True, 'test-order', 'mock-url')
        self.prepare(self.a)
        self.prepare(self.b)
        r = self.checkout(self.a)
        self.assertEqual(r.status_code, 201, r.data)
        o = Order.objects.get()
        self.assertEqual((o.items.get().weight_grams, o.items.get().price, o.discount_amount), (15, Decimal('1000'), Decimal('400')))
        self.assertEqual(self.checkout(self.b).status_code, 400)
        gateway.return_value.verify_payment.return_value = VerifyResult(False, retryable=True)
        url = '/api/orders/payment/callback/?Authority=test-order&Status=OK'
        self.client.get(url)
        self.assertEqual(self.checkout(self.b).status_code, 400)
        gateway.return_value.verify_payment.return_value = VerifyResult(True, ref_id='verified')
        self.client.get(url)
        self.client.get(url)
        self.assertEqual(self.checkout(self.b).status_code, 400)
        self.assertEqual(self.client.get(self.admin).status_code, 403)
        self.client.force_authenticate(self.staff)
        row = self.client.get(self.admin).data[0]
        self.assertEqual((row['order_id'], row['order_status']), (o.pk, 'paid'))
        self.assertIsNotNone(row['used_at'])

    @patch('orders.views.get_payment_service')
    def test_final_failure_releases_code(self, gateway):
        gateway.return_value.request_payment.side_effect = [PaymentResult(True, 'a1', '/pay'), PaymentResult(True, 'a2', '/pay')]
        self.prepare(self.a)
        self.prepare(self.b)
        self.assertEqual(self.checkout(self.a).status_code, 201)
        gateway.return_value.verify_payment.return_value = VerifyResult(False)
        self.client.get('/api/orders/payment/callback/?Authority=a1&Status=NOK')
        self.assertEqual(self.checkout(self.b).status_code, 201)

    def test_db_disallows_two_live_claims_even_without_view_locks(self):
        from django.db import IntegrityError, transaction
        fields = dict(user=self.a, coupon_claim='ONCE', total_price=10, address='test')
        Order.objects.create(**fields)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Order.objects.create(**fields)

    def test_removed_size_cannot_be_bought(self):
        self.prepare(self.a)
        self.product.price_15 = None
        self.product.save()
        self.assertNotIn('15', ProductListSerializer(self.product).data['size_prices'])
        self.assertEqual(self.client.post('/api/cart/items/', dict(product=self.product.pk, weight_grams=15, quantity=1)).status_code, 400)
        self.assertEqual(self.checkout(self.a).status_code, 400)
