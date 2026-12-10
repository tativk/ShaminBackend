from rest_framework import serializers
from .models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_category = serializers.CharField(source='product.category', read_only=True)
    product_gender = serializers.CharField(source='product.gender', read_only=True)
    product_main_image = serializers.SerializerMethodField()
    unit_price = serializers.DecimalField(source='price', max_digits=12, decimal_places=2, read_only=True)
    total_price = serializers.DecimalField(source='subtotal', max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = [
            'id', 'product', 'product_name', 'product_category', 'product_gender',
            'product_main_image', 'quantity', 'weight_grams', 'unit_price', 'total_price',
        ]
        read_only_fields = fields

    def get_product_main_image(self, obj):
        main = obj.product.images.filter(is_main=True).first() or obj.product.images.first()
        if not main:
            return None
        request = self.context.get('request')
        return request.build_absolute_uri(main.image.url) if request else main.image.url


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            'id', 'status', 'total_price', 'discount_amount', 'coupon_code', 'address', 'payment_ref_id',
            'created_at', 'items',
        ]
        read_only_fields = fields


class AdminOrderSerializer(serializers.ModelSerializer):
    customer = serializers.SerializerMethodField()
    customer_phone = serializers.CharField(source='user.phone', read_only=True)
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            'id', 'status', 'total_price', 'address', 'customer', 'customer_phone',
            'payment_ref_id', 'created_at', 'items',
        ]
        read_only_fields = fields

    def get_customer(self, obj):
        full_name = ' '.join(part for part in [obj.user.first_name, obj.user.last_name] if part).strip()
        return full_name or obj.user.phone


class OrderStatusUpdateSerializer(serializers.ModelSerializer):
    """ویرایش وضعیت و آدرس سفارش از پنل ادمین."""

    class Meta:
        model = Order
        fields = ['status', 'address']

    def validate_status(self, value):
        valid_statuses = {choice.value for choice in Order.Status}
        if value not in valid_statuses:
            raise serializers.ValidationError('وضعیت سفارش نامعتبر است.')
        return value

    def validate_address(self, value):
        if not value.strip():
            raise serializers.ValidationError('آدرس نمی‌تواند خالی باشد.')
        return value.strip()


class CreateOrderSerializer(serializers.Serializer):
    """اطلاعات تحویل سفارش و مبلغ ارسالِ انتخاب‌شده در سبد."""
    city = serializers.CharField(max_length=100)
    address = serializers.CharField(max_length=500)
    postal_code = serializers.CharField(max_length=10, min_length=10)
    shipping_cost = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=0
    )

    def validate_postal_code(self, value):
        if not value.isascii() or not value.isdigit():
            raise serializers.ValidationError('کد پستی باید ۱۰ رقم باشد.')
        return value

    def validate(self, attrs):
        user = self.context['request'].user
        if not user.is_profile_complete:
            raise serializers.ValidationError('ابتدا نام و نام خانوادگی را در حساب کاربری کامل کنید.')

        from carts.models import Cart

        try:
            cart = (
                Cart.objects
                .prefetch_related('items__product')
                .get(user=user)
            )
        except Cart.DoesNotExist:
            raise serializers.ValidationError('سبد خرید یافت نشد.')

        if not cart.items.exists():
            raise serializers.ValidationError('سبد خرید خالی است.')

        if not cart.city or cart.city.city != attrs['city']:
            raise serializers.ValidationError('شهر ارسال را ابتدا در سبد خرید انتخاب کنید.')
        if cart.shipping_cost != attrs['shipping_cost']:
            raise serializers.ValidationError('هزینه ارسال معتبر نیست.')

        # بررسی موجودی همه آیتم‌ها پیش از ثبت سفارش
        for item in cart.items.select_related('product'):
            if item.product.stock < item.quantity:
                raise serializers.ValidationError(
                    f'موجودی «{item.product.name}» کافی نیست '
                    f'(موجود: {item.product.stock} عدد).'
                )

        attrs['cart'] = cart
        return attrs
