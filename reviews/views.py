from django.shortcuts import render

# Create your views here.
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Review
from .serializers import ReviewSerializer, ReviewCreateUpdateSerializer
from products.models import Product


def is_staff(user):
    return bool(user and user.is_authenticated and (user.is_staff or user.is_superuser))


class ReviewViewSet(viewsets.ModelViewSet):
    queryset = Review.objects.all()
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return ReviewCreateUpdateSerializer
        return ReviewSerializer

    def get_queryset(self):
        """خواندن عمومی فقط نظرات تأییدشده؛ ادمین همه‌ی نظرها را می‌بیند"""
        if self.request.method == 'GET':
            base = Review.objects.select_related('product', 'user')
            if is_staff(self.request.user):
                return base.all()
            return base.filter(is_approved=True)
        return Review.objects.all()

    def perform_create(self, serializer):
        """کاربر لاگین شده را خودکار ثبت کن"""
        serializer.save(user=self.request.user)

    def perform_update(self, serializer):
        """نویسنده نظر یا ادمین می‌تواند ویرایش کند"""
        review = self.get_object()
        if review.user != self.request.user and not is_staff(self.request.user):
            raise permissions.PermissionDenied("فقط نویسنده نظر می‌تواند ویرایش کند")
        serializer.save()

    def perform_destroy(self, instance):
        """نویسنده نظر یا ادمین می‌تواند حذف کند"""
        if instance.user != self.request.user and not is_staff(self.request.user):
            raise permissions.PermissionDenied("فقط نویسنده نظر می‌تواند حذف کند")
        instance.delete()

    @action(detail=True, methods=['patch'], url_path='moderate')
    def moderate(self, request, pk=None):
        """تأیید یا رد نظر توسط ادمین — PATCH {is_approved: true|false}"""
        if not is_staff(request.user):
            return Response(
                {'detail': 'فقط ادمین می‌تواند نظرها را تأیید کند.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        review = self.get_object()
        approved = request.data.get('is_approved')
        if approved is None:
            return Response({'detail': 'مقدار is_approved الزامی است.'}, status=status.HTTP_400_BAD_REQUEST)
        review.is_approved = bool(approved)
        review.save(update_fields=['is_approved'])
        return Response(ReviewSerializer(review).data)

    @action(detail=False, methods=['get'], url_path='product/(?P<product_id>[0-9]+)')
    def product_reviews(self, request, product_id=None):
        """نظرات تأییدشده یک محصول خاص"""
        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response({'error': 'محصول یافت نشد'}, status=status.HTTP_404_NOT_FOUND)

        reviews = Review.objects.filter(product=product, is_approved=True).select_related('user')
        serializer = ReviewSerializer(reviews, many=True)
        return Response(serializer.data)


# =========================================================
# وبلاگ — مدیریت از پنل ادمین، خواندن عمومی
# =========================================================
from django.shortcuts import get_object_or_404
from rest_framework import serializers as rest_serializers
from rest_framework.views import APIView as _BlogAPIView
from rest_framework.permissions import AllowAny
from config.permissions import IsStaffUser
from .models import BlogPost


class BlogPostSerializer(rest_serializers.ModelSerializer):
    class Meta:
        model = BlogPost
        fields = ['id', 'slug', 'title', 'category', 'date', 'reading_time', 'author', 'image', 'image_caption', 'excerpt', 'sections', 'is_published', 'created_at', 'updated_at']


class AdminBlogView(_BlogAPIView):
    """فهرست و افزودن مقاله — فقط ادمین."""
    permission_classes = [IsStaffUser]

    def get(self, request):
        return Response(BlogPostSerializer(BlogPost.objects.all().order_by('-id'), many=True).data)

    def post(self, request):
        data, image_file, image_url = self._parse_request(request)
        s = BlogPostSerializer(data=data)
        s.is_valid(raise_exception=True)
        obj = s.save()
        self._handle_image(request, obj, image_file, image_url)
        return Response(BlogPostSerializer(obj).data, status=status.HTTP_201_CREATED)

    @staticmethod
    def _parse_request(request):
        if request.content_type and 'multipart' in request.content_type:
            data = {k: v for k, v in request.POST.items()}
            if 'is_published' in data:
                data['is_published'] = data['is_published'] in ('true', 'True', '1', 'on')
            image_url = data.pop('image_url', None)
            return data, request.FILES.get('image'), image_url
        image_url = request.data.get('image_url') if isinstance(request.data, dict) else None
        return request.data, getattr(request, 'FILES', {}).get('image'), image_url

    @staticmethod
    def _handle_image(request, obj, image_file, image_url):
        import uuid
        from django.core.files.storage import default_storage
        if image_file:
            ext = (image_file.name.rsplit('.', 1)[-1] or 'jpg').lower()
            saved = default_storage.save('blog/' + uuid.uuid4().hex + '.' + ext, image_file)
            obj.image = request.build_absolute_uri(default_storage.url(saved)).replace('http://', 'https://')
            obj.save(update_fields=['image'])
        elif image_url:
            obj.image = str(image_url).replace('http://', 'https://')
            obj.save(update_fields=['image'])


class AdminBlogDetailView(_BlogAPIView):
    permission_classes = [IsStaffUser]

    def put(self, request, **lookup):
        obj = get_object_or_404(BlogPost, **lookup)
        data, image_file, image_url = AdminBlogView._parse_request(request)
        s = BlogPostSerializer(obj, data=data)
        s.is_valid(raise_exception=True)
        obj = s.save()
        AdminBlogView._handle_image(request, obj, image_file, image_url)
        return Response(BlogPostSerializer(obj).data)

    def delete(self, request, **lookup):
        get_object_or_404(BlogPost, **lookup).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class PublicBlogView(_BlogAPIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(BlogPostSerializer(BlogPost.objects.filter(is_published=True).order_by('-id'), many=True).data)


class PublicBlogDetailView(_BlogAPIView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        obj = get_object_or_404(BlogPost, slug=slug, is_published=True)
        return Response(BlogPostSerializer(obj).data)


class BlogImageUploadView(_BlogAPIView):
    """آپلود عکس مقاله — فقط ادمین، ملتی‌پارت با فیلد image."""
    permission_classes = [IsStaffUser]

    def post(self, request):
        img = request.FILES.get('image')
        if not img:
            return Response({'detail': 'فایل عکس ارسال نشده است.'}, status=status.HTTP_400_BAD_REQUEST)
        if img.size > 5 * 1024 * 1024:
            return Response({'detail': 'حجم عکس نباید بیشتر از ۵ مگابایت باشد.'}, status=status.HTTP_400_BAD_REQUEST)
        if not img.content_type or not img.content_type.startswith('image/'):
            return Response({'detail': 'فقط فایل تصویری مجاز است.'}, status=status.HTTP_400_BAD_REQUEST)
        import uuid
        from django.core.files.storage import default_storage
        ext = (img.name.rsplit('.', 1)[-1] or 'jpg').lower()
        path = 'blog/' + uuid.uuid4().hex + '.' + ext
        saved = default_storage.save(path, img)
        return Response({'url': request.build_absolute_uri(default_storage.url(saved)).replace('http://', 'https://')}, status=status.HTTP_201_CREATED)