from rest_framework.pagination import LimitOffsetPagination


class DataFlowPagination(LimitOffsetPagination):
    """Пагинация для списков DataFlow."""

    default_limit = 30
    max_limit = 100
