from decimal import Decimal

from django.test import TestCase

from .models import Product
from .serializers import AdminProductSerializer, ProductDetailSerializer


class PerfumeWeightPricingTests(TestCase):
    def make_perfume(self, **overrides):
        values = {
            'name': 'آزمایش عطر',
            'category': 'perfume',
            'gender': 'unisex',
            'price': Decimal('999999.00'),  # Must never be used as a weight fallback.
            'discount_percent': 10,
            'stock': 10,
        }
        values.update(overrides)
        return Product.objects.create(**values)

    def test_each_of_six_weights_uses_its_own_price(self):
        product = self.make_perfume(
            price_10=Decimal('150000'),
            price_15=Decimal('210000'),
            price_20=Decimal('270000'),
            price_30=Decimal('380000'),
            price_50=Decimal('580000'),
            price_100=Decimal('1000000'),
        )
        expected = {
            10: Decimal('150000'),
            15: Decimal('210000'),
            20: Decimal('270000'),
            30: Decimal('380000'),
            50: Decimal('580000'),
            100: Decimal('1000000'),
        }
        for weight, price in expected.items():
            self.assertEqual(product.price_for_weight(weight), price)

    def test_missing_weight_price_never_falls_back_to_base_price(self):
        product = self.make_perfume(price_10=Decimal('150000'))
        self.assertIsNone(product.price_for_weight(15))
        self.assertIsNone(product.final_price_for_weight(15))
        self.assertEqual(product.sellable_weights(), [10])

    def test_admin_selected_weights_are_intersected_with_priced_weights(self):
        product = self.make_perfume(
            available_weights=[10, 20, 30],
            price_10=Decimal('150000'),
            price_15=Decimal('210000'),
            price_30=Decimal('380000'),
        )
        self.assertEqual(product.sellable_weights(), [10, 30])

    def test_blank_available_weights_means_all_priced_standard_weights(self):
        product = self.make_perfume(
            price_15=Decimal('210000'),
            price_50=Decimal('580000'),
        )
        self.assertEqual(product.sellable_weights(), [15, 50])

    def test_discount_is_applied_to_the_selected_weight_price(self):
        product = self.make_perfume(
            price_10=Decimal('150000'),
            price_50=Decimal('580000'),
            discount_percent=10,
        )
        self.assertEqual(product.final_price_for_weight(10), Decimal('135000.00'))
        self.assertEqual(product.final_price_for_weight(50), Decimal('522000.00'))

    def test_public_api_exposes_only_sellable_weight_prices(self):
        product = self.make_perfume(
            available_weights=[10, 15, 20],
            price_10=Decimal('150000'),
            price_20=Decimal('270000'),
        )
        data = ProductDetailSerializer(product).data
        self.assertEqual(data['available_weights'], [10, 20])
        self.assertEqual(data['size_prices'], {
            '10': Decimal('135000.00'),
            '20': Decimal('243000.00'),
        })

    def test_admin_serializer_rejects_zero_price_and_invalid_weights(self):
        base_data = {
            'name': 'عطر تست', 'category': 'perfume', 'gender': 'unisex',
            'price': '500000', 'discount_percent': 0, 'stock': 1,
        }
        bad_price = AdminProductSerializer(data={**base_data, 'price_10': '0'})
        self.assertFalse(bad_price.is_valid())
        bad_weight = AdminProductSerializer(data={**base_data, 'available_weights': [12]})
        self.assertFalse(bad_weight.is_valid())

    def test_non_perfume_keeps_base_price_and_has_no_weight_variants(self):
        product = Product.objects.create(
            name='رژ لب', category='cosmetic', gender='female',
            price=Decimal('200000'), discount_percent=5, stock=4,
            price_10=Decimal('150000'), available_weights=[10],
        )
        self.assertEqual(product.final_price, Decimal('190000.00'))
        self.assertEqual(product.sellable_weights(), [])
        data = ProductDetailSerializer(product).data
        self.assertIsNone(data['available_weights'])
        self.assertIsNone(data['size_prices'])
