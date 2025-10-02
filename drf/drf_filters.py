from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter
from rest_framework.pagination import PageNumberPagination
from rest_framework.exceptions import NotFound
from rest_framework.pagination import InvalidPage


class CustomPagination(PageNumberPagination):
    page_size = 12
    page_size_query_param = 'limit'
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

    def paginate_queryset(self, queryset, request, view=None):
        page_size = self.get_page_size(request)
        if not page_size:
            return None

        if page_size == -1:
            page_size = queryset.count()
        if page_size == 0:
            page_size = self.page_size
        paginator = self.django_paginator_class(queryset, page_size)
        page_number = self.get_page_number(request, paginator)

        try:
            self.page = paginator.page(page_number)
        except InvalidPage as exc:
            msg = self.invalid_page_message.format(
                page_number=page_number, message=str(exc)
            )
            raise NotFound(msg)

        if paginator.num_pages > 1 and self.template is not None:
            # The browsable API should display pagination controls.
            self.display_page_controls = True

        self.request = request
        return list(self.page)

class CustomPaginationUser(CustomPagination):
    page_size = 12


class CustomFilterBackend(DjangoFilterBackend):
    # def filter_queryset(self, request, queryset, view):
    #     """
    #     Prepare the 'key__icontains' and 'key_exact' for django filter backends.
    #
    #     Description:
    #         django filter backend, want to get the query params like 'key__icontains' (in front-end), this function
    #         simply adds the '__icontains' to text fields.
    #
    #
    #     Parameters
    #     ----------
    #     request: Request object
    #     queryset: The queryset from the Api class
    #     view: The Api Class
    #     """
    #     filter_params = {}
    #     icontains_keys: list[str] = [k for k, v in view.filterset_fields.items() if "icontains" in v]
    #     exact_keys: list[str] = [k for k, v in view.filterset_fields.items() if "exact" in v]
    #
    #     for key, value in request.query_params.items():
    #         if key in icontains_keys:
    #             filter_params[f'{key}__icontains'] = value
    #         elif key in exact_keys:
    #             filter_params[f'{key}__exact'] = value
    #
    #     return queryset.filter(**filter_params)

    pass


class CustomOrderingFilter(OrderingFilter):
    ordering_param = "sort"
