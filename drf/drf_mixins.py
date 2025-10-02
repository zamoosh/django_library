from rest_framework.response import Response
from rest_framework import mixins
from rest_framework.viewsets import GenericViewSet
from rest_framework import serializers

from typing import (
    Optional,
    Set,
    List,
)


def serialize_fields_query_params(fields: str) -> List[str]:
    """
    Accepts query_params as string and convert it to list of strings

    :param fields: query params as string
    :type fields: str
    :return: list of strings
    :rtype: list[str]
    """

    fields_param_list: List[str] = []
    if len(fields) > 0:
        fields_param_list = fields.split(",")

    return fields_param_list


class FieldsModelSerializer(serializers.ModelSerializer):
    """
    Use this serializer when your "list" action in your model view set is overriding by following
    class: "FieldsListModelMixin".

    This overrides your "__init__" method of your "ModelSerializer", not to send "fields" to "base __init__" method.
    """

    def __init__(self, *args, **kwargs):
        fields: Optional[Set[str]] = kwargs.pop("fields", None)
        super().__init__(*args, **kwargs)

        if fields is not None and len(fields) > 0:
            allowed = set(fields)
            existing = set(self.fields)
            for field in existing - allowed:
                self.fields.pop(field)


class FieldsListModelMixin(mixins.ListModelMixin):
    """
    Overrides the "list" action to include "fields" query param, then you can get fields you want off this model.
    """

    def list(self, request, *args, **kwargs):
        fields_param_list = serialize_fields_query_params(request.query_params.get("fields", ""))
        queryset = self.filter_queryset(self.get_queryset())

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True, fields=fields_param_list)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True, fields=fields_param_list)
        return Response(serializer.data)


class FieldsModelViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    FieldsListModelMixin,
    GenericViewSet,
):
    pass
