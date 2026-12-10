from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, extend_schema_view

from products.models import Product
from .models import Cart, CartItem, Coupon, ShippingRate
from .serializers import ALLOWED_WEIGHTS
from .serializers import (AddItemSerializer, CartCitySerializer, CartSerializer, CouponApplySerializer,
                          QuantitySerializer, ShippingRateSerializer)


def locked_cart(user):
    cart, _ = Cart.objects.get_or_create(user=user)
    return Cart.objects.select_for_update().get(pk=cart.pk)


def validate_stock(product, quantity):
    if not product.is_active:
        raise ValidationError({'product': 'این محصول غیرفعال است.'})
    if quantity > product.stock:
        raise ValidationError({'quantity': 'تعداد درخواستی بیشتر از موجودی است.'})


@extend_schema_view(
    get=extend_schema(responses=CartSerializer),
    patch=extend_schema(request=CartCitySerializer, responses=CartSerializer),
)
class CartView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return Response(CartSerializer(cart).data)

    @transaction.atomic
    def patch(self, request):
        serializer = CartCitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        destination = serializer.validated_data['city']
        if destination.isascii() and destination.isdecimal():
            rate = ShippingRate.objects.filter(pk=int(destination)).first()
        else:
            rate = ShippingRate.objects.filter(city__iexact=destination).first()
        if rate is None:
            raise ValidationError({'city': 'شهر انتخاب‌شده در فهرست ارسال نیست.'})
        cart = locked_cart(request.user)
        cart.city = rate
        cart.save(update_fields=['city'])
        return Response(CartSerializer(cart).data)


@extend_schema_view(post=extend_schema(request=AddItemSerializer, responses={200: CartSerializer, 201: CartSerializer}))
class CartItemsView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        serializer = AddItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cart = locked_cart(request.user)
        product = get_object_or_404(Product.objects.select_for_update(), pk=serializer.validated_data['product'])
        weight = serializer.validated_data.get('weight_grams')
        quantity = serializer.validated_data['quantity']
        if product.category == 'perfume':
            if weight is not None and weight not in ALLOWED_WEIGHTS:
                raise ValidationError({'weight_grams': 'این حجم برای سفارش جدید قابل انتخاب نیست.'})
            # عطر باید با یکی از حجم‌های مجاز سفارش داده شود
            # سازگاری با فرانت: اگر weight_grams ارسال نشد، مقدار quantity همان گرم انتخابی است
            if weight not in ALLOWED_WEIGHTS:
                if quantity in ALLOWED_WEIGHTS:
                    weight = quantity
                    quantity = 1
                else:
                    # افزودن سریع بدون انتخاب حجم — کم‌ترین حجم مجاز پیش‌فرض می‌شود
                    weight = ALLOWED_WEIGHTS[0]
            if weight == 15 and 15 not in product.sale_weights():
                raise ValidationError({'weight_grams': 'این عطر در حجم ۱۵ گرم عرضه نمی‌شود.'})
        else:
            weight = None
        # همان محصول با همان حجم آیتم واحد است؛ حجم متفاوت ردیف جداگانه می‌گیرد
        item = CartItem.objects.filter(cart=cart, product=product, weight_grams=weight).first()
        quantity = quantity + (item.quantity if item else 0)
        validate_stock(product, quantity)
        if item:
            item.quantity = quantity
            item.save(update_fields=['quantity'])
        else:
            CartItem.objects.create(cart=cart, product=product, quantity=quantity, weight_grams=weight)
        return Response(CartSerializer(cart).data, status=status.HTTP_200_OK if item else status.HTTP_201_CREATED)


@extend_schema_view(
    patch=extend_schema(request=QuantitySerializer, responses=CartSerializer),
    delete=extend_schema(responses={204: None}),
)
class CartItemView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def patch(self, request, pk):
        serializer = QuantitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cart = locked_cart(request.user)
        item = get_object_or_404(CartItem, cart=cart, pk=pk)
        product = Product.objects.select_for_update().get(pk=item.product_id)
        validate_stock(product, serializer.validated_data['quantity'])
        item.quantity = serializer.validated_data['quantity']
        item.save(update_fields=['quantity'])
        return Response(CartSerializer(cart).data)

    @transaction.atomic
    def delete(self, request, pk):
        cart = locked_cart(request.user)
        item = get_object_or_404(CartItem, cart=cart, pk=pk)
        item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


from .gift_rules import discount_for, weight_of, live_orders
from .gift_admin import ApplyThrottle


class CartCouponView(APIView):
    """اعمال یا حذف کد تخفیف روی سبد کاربر."""

    permission_classes = [IsAuthenticated]

    def get_throttles(self):
        return super().get_throttles() + ([ApplyThrottle()] if self.request.method == 'POST' else [])

    @transaction.atomic
    def post(self, request):
        serializer = CouponApplySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        code = serializer.validated_data['code'].strip()
        coupon = Coupon.objects.filter(code__iexact=code).first()
        if not coupon or not coupon.is_active:
            return Response({'detail': 'کد تخفیف معتبر نیست.'}, status=status.HTTP_400_BAD_REQUEST)
        cart = locked_cart(request.user)
        if weight_of(coupon.code) and (live_orders().filter(coupon_code=coupon.code).exists() or discount_for(coupon, cart.items.select_related('product')) <= 0):
            return Response({'detail': 'کد برای این سبد قابل استفاده نیست؛ حجم عطر را بررسی کنید.'}, status=400)
        cart.coupon = coupon
        cart.save(update_fields=['coupon'])
        return Response(CartSerializer(cart).data)

    @transaction.atomic
    def delete(self, request):
        cart = locked_cart(request.user)
        cart.coupon = None
        cart.save(update_fields=['coupon'])
        return Response(CartSerializer(cart).data)


class ShippingProvincesView(APIView):
    """استان‌ها و شهرهای ایران به همراه هزینه ارسال هر استان — برای منوی آبشاری سبد خرید."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        grouped = {}
        from accounts.models import StoreSetting
        shipping_cost = StoreSetting.load().shipping_cost
        for rate in ShippingRate.objects.all().order_by('city'):
            province = rate.province or 'سایر'
            if province not in grouped:
                grouped[province] = {
                    'province': province,
                    'cost': shipping_cost,
                    'cities': [],
                }
            grouped[province]['cities'].append({'id': rate.id, 'city': rate.city})

        data = sorted(grouped.values(), key=lambda item: item['province'])
        return Response(data)


class ShippingCitiesView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    queryset = ShippingRate.objects.all()
    serializer_class = ShippingRateSerializer
