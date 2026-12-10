from django.db import transaction, IntegrityError
from django.db.models import OuterRef, Exists
from rest_framework import serializers
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView
from config.permissions import IsStaffUser
from .models import Coupon
from .gift_rules import make_code, weight_of, WEIGHTS, PATTERN, live_orders


class GiftInput(serializers.Serializer):
    weight = serializers.ChoiceField(choices=WEIGHTS)
    percent = serializers.IntegerField(min_value=1, max_value=100)


class ApplyThrottle(UserRateThrottle):
    scope = 'gift_apply'
    rate = '30/min'


class GiftDesk(APIView):
    permission_classes = [IsStaffUser]

    def get(self, request):
        orders = live_orders().filter(coupon_code=OuterRef('code'))
        rows = Coupon.objects.filter(code__regex=PATTERN).annotate(
            pending=Exists(orders.filter(status='pending')), claimed=Exists(orders))
        state = request.query_params.get('state', 'available')
        if state == 'available':
            rows = rows.filter(is_active=True, claimed=False)
        elif state == 'pending':
            rows = rows.filter(pending=True)
        elif state == 'used':
            rows = rows.filter(pending=False, claimed=True)
        else:
            return Response({'detail': 'وضعیت نامعتبر است.'}, status=400)
        pager = PageNumberPagination()
        pager.page_size = 25
        page = pager.paginate_queryset(rows.order_by('-id'), request)
        result = pager.get_paginated_response([{'code': c.code, 'weight': weight_of(c.code), 'percent': c.discount_percent} for c in page])
        result['Cache-Control'] = 'private, no-store'
        return result

    def delete(self, request):
        code = request.data.get('code')
        if not isinstance(code, str) or not weight_of(code):
            return Response({'detail': 'کد تخفیف عطر معتبر نیست.'}, status=400)
        with transaction.atomic():
            # Claim the same active flag as checkout before unlinking any carts.
            available = Coupon.objects.filter(code=code, is_active=True)
            if not available.exclude(code__in=live_orders().values('coupon_code')).update(is_active=False):
                return Response({'detail': 'این کد دیگر قابل حذف نیست. فهرست را به‌روز کنید.'}, status=409)
            Coupon.objects.filter(code=code).delete()
        return Response(status=204)

    def post(self, request):
        data = GiftInput(data=request.data)
        data.is_valid(raise_exception=True)
        for _ in range(3):
            code = make_code(data.validated_data['weight'])
            if Coupon.objects.filter(code__iexact=code).exists() or live_orders().filter(coupon_code=code).exists():
                continue
            try:
                with transaction.atomic():
                    Coupon.objects.create(code=code, discount_percent=data.validated_data['percent'])
            except IntegrityError:
                continue
            return Response({'code': code}, status=201, headers={'Cache-Control': 'no-store'})
        return Response({'detail': 'ساخت کد ممکن نشد؛ دوباره تلاش کنید.'}, status=503)
