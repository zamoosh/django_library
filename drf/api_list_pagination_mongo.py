from rest_framework import status
from rest_framework.response import Response
from rest_framework.utils.urls import remove_query_param, replace_query_param
from loguru import logger

from . import CustomExceptionOnlyMsg
from collections import OrderedDict
import datetime
from typing import Optional
import math

import pytz


class ALPMongo:
    page_query_param = "page"

    # TODO: Remove "serializer" later
    def __init__(self, request, data, total_count: int):
        self.__page: Optional[int] = int(request.GET.get("page", 1))  # current page
        self.__limit: Optional[int] = int(request.GET.get("limit", 10))
        self.total_count: int = total_count
        self.request = request
        self.data = data

        self.__num_pages: int = math.ceil(self.total_count / self.__limit)

        if self.__page > 1 and self.__page > self.__num_pages:
            raise CustomExceptionOnlyMsg("Invalid page.", status.HTTP_400_BAD_REQUEST)

    def ret(self):
        return self._pagination()

    def _pagination(self):
        return Response(
            OrderedDict(
                [
                    ("count", self.total_count),
                    ("next", self._get_next_link()),
                    ("previous", self._get_previous_link()),
                    ("results", self.data),
                ]
            ),
            status=status.HTTP_200_OK,
        )

    def _next_page_number(self):
        return self.__page + 1

    def _previous_page_number(self):
        return self.__page - 1

    def _has_next(self):
        return self.__page < self.__num_pages

    def _has_previous(self):
        return self.__page > 1

    def _get_next_link(self):
        if not self._has_next():
            return None
        url = self.request.build_absolute_uri()
        page_number = self._next_page_number()
        return replace_query_param(url, self.page_query_param, page_number)

    def _get_previous_link(self):
        if not self._has_previous():
            return None
        url = self.request.build_absolute_uri()
        page_number = self._previous_page_number()
        if page_number == 1:
            return remove_query_param(url, self.page_query_param)
        return replace_query_param(url, self.page_query_param, page_number)


class ALPMongoTimeBases(ALPMongo):

    def __init__(self, request, data, count: int, query_params: dict):
        super().__init__(request, data, count)
        self.query_params = query_params

    def ret(self):
        return Response(
            OrderedDict(
                [
                    ("count", self.total_count),
                    ("next", self._get_next_link()),
                    ("previous", self._get_previous_link()),
                    ("next_time", self._get_next_time_link()),
                    ("previous_time", self._get_previous_time_link()),
                    ("results", self.data),
                ]
            ),
            status=status.HTTP_200_OK,
        )

    def _get_next_time_link(self):
        url = self.request.build_absolute_uri()

        if self.query_params.get("created_at__lt") is None:
            logger.error("created_at__lt is null")
            return None

        url = replace_query_param(
            url,
            "created_at__lt",
            self.query_params.get("created_at__lt") + datetime.timedelta(seconds=300),
        )
        return replace_query_param(
            url,
            "created_at__gte",
            self.query_params.get("created_at__lt"),
        )

    def _get_previous_time_link(self):
        url = self.request.build_absolute_uri()

        if self.query_params.get("created_at__gte") is None:
            logger.error("created_at__gte is null")
            return None

        url = replace_query_param(
            url,
            "created_at__lt",
            self.query_params.get("created_at__gte"),
        )

        return replace_query_param(
            url,
            "created_at__gte",
            self.query_params.get("created_at__gte") - datetime.timedelta(seconds=300),
        )
