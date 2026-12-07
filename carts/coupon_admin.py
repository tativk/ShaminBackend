from django.db import IntegrityError, transaction
from django.db.models import OuterRef, Subquery
from rest_framework import serializers
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from .coupon_usage import blocking_orders
from .models import Coupon


class NewCoupon(serializers.Serializer):
    code = serializers.RegexField(r'^[A-Za-z0-9_-]+$', max_length=32)
    discount_percent = serializers.IntegerField(min_value=1, max_value=100)


class CouponDesk(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        matches = blocking_orders(OuterRef('code'))
        rows = Coupon.objects.annotate(
            order_id=Subquery(matches.values('id')[:1]),
            order_status=Subquery(matches.values('status')[:1]),
            used_at=Subquery(matches.values('coupon_used_at')[:1]),
            order_date=Subquery(matches.values('created_at')[:1]),
        ).order_by('-id').values('id', 'code', 'discount_percent', 'is_active', 'order_id', 'order_status', 'order_date', 'used_at')
        return Response(list(rows))

    def post(self, request):
        s = NewCoupon(data=request.data)
        s.is_valid(raise_exception=True)
        code = s.validated_data['code'].upper()
        duplicate = {'detail': 'این کد قبلاً ثبت شده است.'}
        if Coupon.objects.filter(code__iexact=code).exists() or blocking_orders(code).exists():
            return Response(duplicate, status=400)
        try:
            with transaction.atomic():
                coupon = Coupon.objects.create(code=code, discount_percent=s.validated_data['discount_percent'])
        except IntegrityError:
            return Response(duplicate, status=400)
        return Response({'id': coupon.pk, 'code': code}, status=201)
