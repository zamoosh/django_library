from rest_framework import serializers
from rest_framework.request import Request
from pymongo.collection import Collection

import copy
from typing import (
    List,
    Any,
)


OP_MAP = {
    "__gte": "$gte",  # greater than or equal
    "__lte": "$lte",  # less than or equal
    "__gt": "$gt",  # strictly greater
    "__lt": "$lt",  # strictly less
    "__exact": None,  # exact match (just value)
    "__iexact": None,  # case-insensitive exact
    "__contains": "$regex",  # substring search
    "__icontains": "$regex",  # case-insensitive substring search
    "__isnull": None,  # handled specially
    "__in": "$in",  # in list
    "__nin": "$nin",  # not in list
}


def convert_to_mongo_style(query_params_serializer: serializers.Serializer, pipeline: List[Any]) -> None:
    """
    Gets pipeline and gives it proper filtering like mongo style.
    **NOTE:** this method updated pipeline `in place`

    :param query_params_serializer: serializer to validate query params
    :type query_params_serializer: serializers.Serializer
    :param pipeline: a pipeline to start filtering, it could be an empty list
    :type pipeline: List[Any]
    :return: None
    :rtype: None
    """

    match_filter = {}
    for field_name, value in query_params_serializer.validated_data.items():
        if value is None:
            continue

        base_field, op = None, None
        for suffix, _ in OP_MAP.items():
            if field_name.endswith(suffix):
                base_field = field_name.replace(suffix, "")
                op = suffix
                break
        if not base_field:
            base_field = field_name

        if op in ("__exact", None):
            match_filter[base_field] = value
        elif op == "__iexact":
            match_filter[base_field] = {"$regex": f"^{value}$", "$options": "i"}
        elif op == "__exact":
            match_filter[base_field] = {"$regex": f"^{value}$"}
        elif op == "__contains":
            match_filter[base_field] = {"$regex": value}
        elif op == "__icontains":
            match_filter[base_field] = {"$regex": value, "$options": "i"}
        elif op == "__isnull":
            if value:  # true → look for null
                match_filter[base_field] = None
            else:  # false → field must exist and not null
                match_filter[base_field] = {"$ne": None}

        elif op in ("__in", "__nin"):
            # ensure value is a list (comma-separated string -> list)
            if isinstance(value, str):
                value = [v.strip() for v in value.split(",") if v.strip()]
            elif not isinstance(value, (list, tuple)):
                value = [value]

            mongo_op = OP_MAP[op]
            match_filter[base_field] = {mongo_op: value}

        else:
            mongo_op = OP_MAP[op]
            match_filter.setdefault(base_field, {})[mongo_op] = value

    if match_filter:
        pipeline.append({"$match": match_filter})


def calc_count(pipeline: List, collection: Collection) -> int:
    count_pipeline: list = copy.deepcopy(pipeline)
    count_pipeline.append(
        {
            "$count": "count",
        }
    )
    count = list(collection.aggregate(count_pipeline))
    if len(count) == 0:
        count = 0
    else:
        count = count[0]["count"]

    return count


def paginate_pipeline(request: Request, pipeline: List[Any]) -> List[Any]:
    """
    Modifies pipeline in place
    """

    page = int(request.GET.get("page", 1))
    limit = int(request.GET.get("limit", 10))
    skip = (page - 1) * limit
    pipeline.append({"$sort": {"created_at": -1}})
    pipeline.append({"$skip": skip})
    pipeline.append({"$limit": limit})

    return pipeline
