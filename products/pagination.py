from rest_framework.pagination import PageNumberPagination


class ProductPagination(PageNumberPagination):
    """Keep the existing storefront/admin clients from silently losing products.

    Legacy clients consume one response only (some send page_size=100 but never
    follow `next`). Return a complete array unless `page` is explicitly supplied.
    New clients can opt in to bounded pagination with ?page=1&page_size=50 and
    MUST follow `next` to read the full catalogue. This overrides global DRF
    pagination for this app only; it never limits the number of stored products.
    """

    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 200

    def paginate_queryset(self, queryset, request, view=None):
        if self.page_query_param not in request.query_params:
            return None
        return super().paginate_queryset(queryset, request, view=view)
