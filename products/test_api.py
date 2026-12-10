"""Regression tests for catalogue size, API writes and existing photo selection."""
from decimal import Decimal
from io import BytesIO
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIRequestFactory, force_authenticate

from .admin import ProductAdminForm
from .models import Brand, Product, ProductImage
from .serializers import AdminProductSerializer
from .views import AdminProductViewSet, BrandListView, ProductViewSet


def staff_user():
    return SimpleNamespace(
        pk=1, id=1, is_authenticated=True, is_staff=True,
        is_superuser=True, is_active=True, role='admin',
    )


class CatalogueAPITests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.brand = Brand.objects.create(name='برند آزمایشی')
        Product.objects.bulk_create([
            Product(
                name=f'محصول {index:03}', category='perfume', gender='unisex',
                price='999999.00', price_10='100000.00', stock=5,
                brand=cls.brand, is_active=index < 122, is_best_seller=index < 25,
            )
            for index in range(125)
        ])
        Brand.objects.bulk_create([Brand(name=f'Brand {index:02}') for index in range(30)])

    def setUp(self):
        self.factory = APIRequestFactory()

    def list_products(self, params=None, admin=False, user=None):
        request = self.factory.get('/api/products/admin/' if admin else '/api/products/', params or {})
        if user is not None:
            force_authenticate(request, user=user)
        view = AdminProductViewSet if admin else ProductViewSet
        return view.as_view({'get': 'list'})(request)

    def test_public_list_includes_more_than_100_active_products(self):
        response = self.list_products()
        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.data, list)
        self.assertEqual(len(response.data), 122)
        self.assertTrue(all(row['is_active'] for row in response.data))

    def test_legacy_page_size_without_page_does_not_truncate_list(self):
        response = self.list_products({'page_size': 100})
        self.assertEqual(len(response.data), 122)

    def test_admin_list_includes_all_active_and_inactive_products(self):
        response = self.list_products(admin=True, user=staff_user())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 125)

    def test_explicit_pagination_has_count_and_next_link(self):
        response = self.list_products({'page': 1, 'page_size': 20})
        self.assertEqual(response.data['count'], 122)
        self.assertEqual(len(response.data['results']), 20)
        self.assertIsNotNone(response.data['next'])
        self.assertIsNone(response.data['previous'])

    def test_all_explicit_pages_cover_catalogue_without_duplicates(self):
        ids = []
        for page in range(1, 8):
            response = self.list_products({'page': page, 'page_size': 20})
            ids.extend(row['id'] for row in response.data['results'])
        self.assertEqual(len(ids), 122)
        self.assertEqual(len(set(ids)), 122)
        self.assertIsNone(response.data['next'])

    def test_invalid_page_returns_404(self):
        self.assertEqual(self.list_products({'page': 1000}).status_code, 404)

    def test_page_size_is_bounded(self):
        response = self.list_products({'page': 1, 'page_size': 999999})
        self.assertEqual(response.status_code, 200)
        from .pagination import ProductPagination
        request = SimpleNamespace(query_params={'page_size': '999999'})
        self.assertEqual(ProductPagination().get_page_size(request), 200)

    def test_admin_explicit_pagination_includes_inactive_products(self):
        response = self.list_products({'page': 1, 'page_size': 20}, admin=True, user=staff_user())
        self.assertEqual(response.data['count'], 125)
        self.assertEqual(len(response.data['results']), 20)

    def test_public_query_count_does_not_grow_per_product(self):
        with self.assertNumQueries(2):
            response = self.list_products()
            self.assertEqual(len(response.data), 122)

    def test_brand_list_is_not_truncated(self):
        response = BrandListView.as_view()(self.factory.get('/api/brands/'))
        self.assertEqual(len(response.data), 31)

    def test_best_seller_filter_does_not_stop_at_20(self):
        response = self.list_products({'best_seller': 'true'})
        self.assertEqual(len(response.data), 25)
        self.assertTrue(all(row['is_best_seller'] for row in response.data))

    def test_category_brand_gender_and_search_filters_still_work(self):
        response = self.list_products({
            'category': 'perfume', 'brand': self.brand.pk,
            'gender': 'unisex', 'search': 'محصول 121',
        })
        self.assertEqual([row['name'] for row in response.data], ['محصول 121'])
        self.assertEqual(self.list_products({'category': 'cosmetic'}).data, [])

    def test_public_list_is_newest_first(self):
        ids = [row['id'] for row in self.list_products().data]
        self.assertEqual(ids, sorted(ids, reverse=True))

    def test_anonymous_user_cannot_read_admin_products(self):
        self.assertIn(self.list_products(admin=True).status_code, (401, 403))

    def test_customer_cannot_read_admin_products(self):
        customer = SimpleNamespace(is_authenticated=True, is_staff=False, is_superuser=False, role='user')
        self.assertIn(self.list_products(admin=True, user=customer).status_code, (401, 403))

    def test_public_endpoint_does_not_accept_creation(self):
        request = self.factory.post('/api/products/', {}, format='json')
        response = ProductViewSet.as_view({'get': 'list'})(request)
        self.assertEqual(response.status_code, 405)

    def test_create_1001st_product_through_admin_api(self):
        Product.objects.bulk_create([Product(name=f'Extra {i}', category='cosmetic', gender='unisex', price=1) for i in range(875)])
        payload = {
            'name': 'محصول جدید ۱۲۶', 'category': 'perfume', 'gender': 'unisex',
            'price': '900000', 'stock': 2, 'available_weights': [10, 15, 20, 30, 50, 100],
            **{f'price_{weight}': str(weight * 11000) for weight in Product.PERFUME_WEIGHTS},
        }
        request = self.factory.post('/api/products/admin/', payload, format='json')
        force_authenticate(request, user=staff_user())
        response = AdminProductViewSet.as_view({'post': 'create'})(request)
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(Product.objects.count(), 1001)
        self.assertEqual(len(self.list_products(admin=True, user=staff_user()).data), 1001)
        self.assertIn(response.data['id'], [row['id'] for row in self.list_products().data])
        saved = Product.objects.get(pk=response.data['id'])
        self.assertTrue(saved.is_active)
        self.assertEqual(saved.sellable_weights(), [10, 15, 20, 30, 50, 100])
        for weight in Product.PERFUME_WEIGHTS:
            self.assertEqual(saved.price_for_weight(weight), Decimal(weight * 11000))

    def test_anonymous_user_cannot_create_product(self):
        request = self.factory.post('/api/products/admin/', {}, format='json')
        response = AdminProductViewSet.as_view({'post': 'create'})(request)
        self.assertIn(response.status_code, (401, 403))
        self.assertEqual(Product.objects.count(), 125)

    def test_multipart_create_supports_six_prices_and_default_active(self):
        payload = {
            'name': 'عطر فرم', 'category': 'perfume', 'gender': 'unisex',
            'price': '999999', 'stock': '1',
            'available_weights': '[10, 15, 20, 30, 50, 100]',
            **{f'price_{weight}': str(weight * 10000) for weight in Product.PERFUME_WEIGHTS},
        }
        request = self.factory.post('/api/products/admin/', payload, format='multipart')
        force_authenticate(request, user=staff_user())
        response = AdminProductViewSet.as_view({'post': 'create'})(request)
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(response.data['is_active'])
        self.assertEqual(response.data['available_weights'], list(Product.PERFUME_WEIGHTS))

    def test_public_detail_has_six_weights_and_ratings(self):
        product = Product.objects.filter(is_active=True).first()
        request = self.factory.get(f'/api/products/{product.pk}/')
        response = ProductViewSet.as_view({'get': 'retrieve'})(request, pk=product.pk)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['available_weights'], [10])
        self.assertIsNone(response.data['average_rating'])

    def test_inactive_product_is_not_publicly_retrievable(self):
        product = Product.objects.filter(is_active=False).first()
        request = self.factory.get(f'/api/products/{product.pk}/')
        response = ProductViewSet.as_view({'get': 'retrieve'})(request, pk=product.pk)
        self.assertEqual(response.status_code, 404)


class WeightValidationTests(TestCase):
    def test_fractional_or_non_finite_weights_are_not_truncated(self):
        for value in (10.5, 15.9, True, None, {}, [], 'bad', 'NaN', 'Infinity', '1E10000'):
            with self.subTest(value=value):
                self.assertIsNone(Product.normalize_weight(value))

    def test_supported_numeric_weight_values_are_accepted(self):
        for value in ('10', 10, '10.0', Decimal('10.00')):
            self.assertEqual(Product.normalize_weight(value), 10)

    def test_invalid_weight_lists_are_rejected(self):
        for values in ([10.5], [True], [10, '10'], [12], {'10': True}):
            serializer = AdminProductSerializer(data={'available_weights': values}, partial=True)
            self.assertFalse(serializer.is_valid(), values)
            self.assertIn('available_weights', serializer.errors)

    def test_null_clears_one_weight_without_changing_others(self):
        product = Product.objects.create(
            name='عطر', category='perfume', gender='unisex', price=1,
            price_10=100000, price_15=150000,
        )
        serializer = AdminProductSerializer(product, data={'price_10': None}, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        saved = serializer.save()
        self.assertEqual(saved.sellable_weights(), [15])
        self.assertIsNone(saved.price_10)
        self.assertEqual(saved.price_15, 150000)

    def test_admin_form_has_six_independent_price_fields(self):
        form = ProductAdminForm(data={
            'name': 'عطر پنل', 'category': 'perfume', 'gender': 'unisex',
            'price': '999999', 'discount_percent': 10, 'stock': 2,
            'available_weights': ['10', '15', '20', '30', '50', '100'],
            'is_active': True, 'is_best_seller': True,
            **{f'price_{weight}': str(weight * 10000) for weight in Product.PERFUME_WEIGHTS},
        })
        self.assertTrue(form.is_valid(), form.errors)
        saved = form.save()
        self.assertTrue(saved.is_best_seller)
        self.assertEqual(saved.sellable_weights(), list(Product.PERFUME_WEIGHTS))

    def test_discount_above_100_is_rejected(self):
        serializer = AdminProductSerializer(data={'discount_percent': 101}, partial=True)
        self.assertFalse(serializer.is_valid())


class ProductPhotoRegressionTests(TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        media_settings = override_settings(MEDIA_ROOT=temporary.name)
        media_settings.enable()
        self.addCleanup(media_settings.disable)
        self.product = Product.objects.create(name='عطر', category='perfume', gender='unisex', price=1)
        self.first = ProductImage.objects.create(product=self.product, image=self.upload('first.png'))
        self.main = ProductImage.objects.create(product=self.product, image=self.upload('main.png'), is_main=True)

    @staticmethod
    def upload(name):
        buffer = BytesIO()
        Image.new('RGB', (2, 2), 'white').save(buffer, format='PNG')
        return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/png')

    def update(self, data):
        serializer = AdminProductSerializer(self.product, data=data, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        return serializer

    def test_price_only_patch_preserves_main_photo(self):
        self.update({'price_10': '100000'})
        self.main.refresh_from_db()
        self.assertTrue(self.main.is_main)
        self.assertEqual(self.product.images.filter(is_main=True).count(), 1)

    def test_adding_photo_preserves_main_photo_unless_explicitly_changed(self):
        self.update({'new_images': [self.upload('new.png')]})
        self.main.refresh_from_db()
        self.assertTrue(self.main.is_main)
        self.assertEqual(self.product.images.count(), 3)

    def test_select_new_main_photo(self):
        self.update({'new_images': [self.upload('new.png')], 'main_new_index': 0})
        self.main.refresh_from_db()
        self.assertFalse(self.main.is_main)
        self.assertEqual(self.product.images.filter(is_main=True).count(), 1)
        self.assertNotEqual(self.product.images.get(is_main=True).pk, self.main.pk)

    def test_invalid_new_photo_index_is_rejected_before_update(self):
        for index in (-1, 5):
            serializer = AdminProductSerializer(self.product, data={
                'price': '200', 'new_images': [self.upload('new.png')], 'main_new_index': index,
            }, partial=True)
            self.assertFalse(serializer.is_valid())
        self.product.refresh_from_db()
        self.assertEqual(self.product.price, 1)
        self.assertEqual(self.product.images.count(), 2)

    def test_main_photo_cannot_belong_to_another_product(self):
        other = Product.objects.create(name='دیگر', category='cosmetic', gender='unisex', price=1)
        image = ProductImage.objects.create(product=other, image=self.upload('other.png'))
        serializer = AdminProductSerializer(self.product, data={'main_image_id': image.pk}, partial=True)
        self.assertFalse(serializer.is_valid())

    def test_deleting_main_photo_selects_a_remaining_photo(self):
        self.update({'keep_image_ids': [self.first.pk]})
        self.first.refresh_from_db()
        self.assertTrue(self.first.is_main)
        self.assertFalse(ProductImage.objects.filter(pk=self.main.pk).exists())

    def test_json_empty_keep_list_removes_all_photos(self):
        self.update({'keep_image_ids': []})
        self.assertEqual(self.product.images.count(), 0)
