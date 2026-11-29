from django.shortcuts import get_object_or_404
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response

from dataflow.models import DataTable, DataField, DataRecord
from dataflow.serializers import (
    DataTableSerializer,
    DataFieldSerializer,
    DataRecordSerializer,
)
from .services.deadlines import get_overdue_records
from .services.ordering import order_records
from .services.search import search_records
from .services.filters import filter_records


class DataTableViewSet(viewsets.ModelViewSet):
    """API для управления пользовательскими таблицами."""

    serializer_class = DataTableSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Возвращает только таблицы текущего пользователя."""
        # get_queryset() ограничивает доступ к записям конкретной таблицей и её владельцем.

        if getattr(self, "swagger_fake_view", False):
            return DataField.objects.none()

        return DataTable.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        """При создании автоматически назначает владельца."""
        serializer.save(owner=self.request.user)


class DataFieldViewSet(viewsets.ModelViewSet):
    """API для управления полями пользовательских таблиц."""

    serializer_class = DataFieldSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Возвращает поля только таблицы текущего пользователя."""

        if getattr(self, "swagger_fake_view", False):
            return DataField.objects.none()

        return DataField.objects.filter(
            table_id=self.kwargs['table_id'],
            table__owner=self.request.user
        )

    def perform_create(self, serializer):
        """Создаёт поле в таблице текущего пользователя."""
        table = get_object_or_404(
            DataTable,
            pk=self.kwargs['table_id'],
            owner=self.request.user
        )

        serializer.save(table=table)

    def get_serializer_context(self):
        """Передает таблицу в контекст сериализатора."""

        context = super().get_serializer_context()

        if not getattr(self, "swagger_fake_view", False):
            context['table'] = get_object_or_404(
                DataTable,
                pk=self.kwargs['table_id'],
                owner=self.request.user
            )

        return context


class DataRecordViewSet(viewsets.ModelViewSet):
    """API для управления записями пользовательских таблиц."""

    serializer_class = DataRecordSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Возвращает записи только таблицы текущего пользователя."""

        if getattr(self, "swagger_fake_view", False):
            return DataRecord.objects.none()

        queryset = DataRecord.objects.filter(
            table_id=self.kwargs['table_id'],
            table__owner=self.request.user,
        )

        table = get_object_or_404(
            DataTable,
            pk=self.kwargs['table_id'],
            owner=self.request.user,
        )

        search_query = self.request.query_params.get("search")

        if search_query is not None:

            queryset = search_records(
                queryset,
                table,
                search_query,
            )

        filter_params = self.request.query_params

        if any(key.startswith("filter[") for key in filter_params):

            queryset = filter_records(
                queryset,
                table,
                filter_params,
            )

        ordering = self.request.query_params.get("ordering")

        queryset = order_records(
            queryset,
            table,
            ordering,
        )

        return queryset

    def get_serializer_context(self):
        """Передаёт таблицу и HTTP-запрос в сериализатор."""
        context = super().get_serializer_context()  # get_serializer_context() передаёт сериализатору таблицу, чтобы тот мог проверить значения относительно её полей.
                                                    # request уже автоматически передаётся стандартным методом DRF get_serializer_context().

        if getattr(self, "swagger_fake_view", False):
            return context

        context["table"] = get_object_or_404(
            DataTable,
            pk=self.kwargs['table_id'],
            owner=self.request.user
        )

        return context

    def overdue(self, request, *args, **kwargs):
        """Возвращает просроченные записи таблицы."""

        table = get_object_or_404(
            DataTable,
            pk=self.kwargs['table_id'],
            owner=self.request.user
        )

        overdue_records = get_overdue_records(table)

        result = []

        for item in overdue_records:
            record_data = self.get_serializer(item['record']).data

            result.append({
                **record_data,
                'overdue_fields': item['overdue_fields'],
            })

        return Response(result)
