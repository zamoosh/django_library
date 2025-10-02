from rest_framework.exceptions import NotFound
from rest_framework.pagination import InvalidPage

from rest_framework.pagination import PageNumberPagination
from rest_framework import serializers


class CustomPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "limit"
    max_page_size = 1000

    def get_page_size(self, request):
        limit = request.query_params.get(self.page_size_query_param)
        if limit is None:
            return self.page_size

        try:
            limit = int(limit)
        except ValueError:
            return self.page_size

        return limit

    def paginate_queryset(self, queryset, request, view=None, force_limit: int | None = None):
        page_size = self.get_page_size(request)
        if not page_size:
            return None

        # === FORCE page_size TO A VALUE === #
        if force_limit is not None:
            page_size = force_limit

        if page_size == -1:
            page_size = queryset.count()
        if page_size == 0:
            page_size = self.page_size
        paginator = self.django_paginator_class(queryset, page_size)
        page_number = self.get_page_number(request, paginator)

        try:
            self.page = paginator.page(page_number)
        except InvalidPage as exc:
            msg = self.invalid_page_message.format(page_number=page_number, message=str(exc))
            raise NotFound(msg)

        if paginator.num_pages > 1 and self.template is not None:
            # The browsable API should display pagination controls.
            self.display_page_controls = True

        self.request = request
        return list(self.page)


def paginated_response_serializer(serializer_class):
    class DynamicPaginatedSerializer(serializers.Serializer):
        count = serializers.IntegerField()
        next = serializers.CharField(allow_null=True)
        previous = serializers.CharField(allow_null=True)
        results = serializer_class(many=True)

        class Meta:
            ref_name = f"Paginated{serializer_class.__name__}"

    return DynamicPaginatedSerializer

def paginated_time_response_serializer(serializer_class):
    class DynamicPaginatedSerializer(serializers.Serializer):
        count = serializers.IntegerField()
        next = serializers.CharField(allow_null=True)
        next_time = serializers.CharField(allow_null=True)
        previous = serializers.CharField(allow_null=True)
        previous_time = serializers.CharField(allow_null=True)
        results = serializer_class(many=True)

        class Meta:
            ref_name = f"PaginatedTime{serializer_class.__name__}"

    return DynamicPaginatedSerializer
