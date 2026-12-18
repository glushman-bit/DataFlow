from django.core.files.storage import default_storage
from django.db import transaction
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from dataflow.models import DataField, DataRecord, DataTable
from dataflow.pagination import DataFlowPagination
from dataflow.serializers import (
    DataFieldSerializer,
    DataRecordSerializer,
    DataTableSerializer,
)

from .services.deadlines import get_overdue_records
from .services.files import delete_file
from .services.filters import filter_records
from .services.images import delete_image_and_thumbnail
from .services.ordering import order_records
from .services.search import search_records


class DataTableViewSet(viewsets.ModelViewSet):
    """API для управления пользовательскими таблицами."""

    serializer_class = DataTableSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = DataFlowPagination

    def get_queryset(self):
        """Возвращает таблицы текущего пользователя с выбранной сортировкой."""
        # get_queryset() ограничивает доступ к записям конкретной таблицей и её владельцем.

        if getattr(self, "swagger_fake_view", False):
            return DataField.objects.none()

        queryset = DataTable.objects.filter(owner=self.request.user)

        ordering_options = {
            "created_desc": ("-created_at", "-id"),
            "created_asc": ("created_at", "id"),
            "name_desc": ("-name", "-id"),
            "name_asc": ("name", "id")
        }

        ordering = self.request.query_params.get(
            "ordering",
            "created_desc"
        )

        return queryset.order_by(
            *ordering_options.get(ordering, ordering_options["created_desc"])
        )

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

        return DataField.objects.filter(table_id=self.kwargs["table_id"], table__owner=self.request.user)

    def perform_create(self, serializer):
        """Создаёт поле в таблице текущего пользователя."""
        table = get_object_or_404(DataTable, pk=self.kwargs["table_id"], owner=self.request.user)

        serializer.save(table=table)

    def get_serializer_context(self):
        """Передает таблицу в контекст сериализатора."""

        context = super().get_serializer_context()

        if not getattr(self, "swagger_fake_view", False):
            context["table"] = get_object_or_404(DataTable, pk=self.kwargs["table_id"], owner=self.request.user)

        return context

    @action(detail=False, methods=["post"], url_path="reorder")
    def reorder(self, request, *args, **kwargs):
        """Изменяет порядок полей таблицы."""

        table = get_object_or_404(
            DataTable,
            pk=self.kwargs["table_id"],
            owner=request.user,
        )

        field_ids = request.data.get("field_ids")

        if not isinstance(field_ids, list):
            return Response(
                {"field_ids": "Необходимо передать список ID полей."},
                status=400,
            )

        fields = list(table.fields.all())

        current_ids = {field.id for field in fields}

        if (
                len(field_ids) != len(current_ids)
                or set(field_ids) != current_ids
                or len(set(field_ids)) != len(field_ids)
        ):
            return Response(
                {"field_ids": "Передан некорректный набор полей."},
                status=400,
            )

        fields_by_id = {field.id: field for field in fields}

        with transaction.atomic():
            for order, field_id in enumerate(field_ids):
                fields_by_id[field_id].order = order

            DataField.objects.bulk_update(fields, ["order"])

        return Response({"detail": "Порядок полей успешно изменён."})


class DataRecordViewSet(viewsets.ModelViewSet):
    """API для управления записями пользовательских таблиц."""

    serializer_class = DataRecordSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    pagination_class = DataFlowPagination

    def get_queryset(self):
        """Возвращает записи только таблицы текущего пользователя."""

        if getattr(self, "swagger_fake_view", False):
            return DataRecord.objects.none()

        queryset = DataRecord.objects.filter(
            table_id=self.kwargs["table_id"],
            table__owner=self.request.user,
        )

        table = get_object_or_404(
            DataTable,
            pk=self.kwargs["table_id"],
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
        context = super().get_serializer_context()
        # get_serializer_context() передаёт сериализатору таблицу, чтобы тот мог проверить значения
        # относительно её полей.
        # request уже автоматически передаётся стандартным методом DRF get_serializer_context().

        if getattr(self, "swagger_fake_view", False):
            return context

        context["table"] = get_object_or_404(DataTable, pk=self.kwargs["table_id"], owner=self.request.user)

        return context

    def overdue(self, request, *args, **kwargs):
        """Возвращает просроченные записи таблицы с пагинацией."""

        table = get_object_or_404(
            DataTable,
            pk=self.kwargs["table_id"],
            owner=self.request.user
        )

        overdue_records = get_overdue_records(table)

        page = self.paginate_queryset(overdue_records)

        result = []

        for item in page:
            record_data = self.get_serializer(item["record"]).data

            result.append(
                {
                    **record_data,
                    "overdue_fields": item["overdue_fields"],
                }
            )

        return self.get_paginated_response(result)

    def perform_destroy(self, instance):
        """Удаляет запись и связанные изображения после успешного коммита."""

        image_paths = []
        file_paths = []

        for field in instance.table.fields.filter(field_type="image"):
            image_paths.extend(instance.values.get(field.name, []))

        for field in instance.table.fields.filter(field_type="file"):
            file_paths.extend(instance.values.get(field.name, []))

        with transaction.atomic():
            instance.delete()

            def delete_attached_files():
                for image_path in image_paths:
                    delete_image_and_thumbnail(image_path)

                for file_path in file_paths:
                    delete_file(file_path)

            transaction.on_commit(delete_attached_files)

    @action(
        detail=True,
        methods=["get"],
        url_path="download-image",
    )
    def download_image(self, request, *args, **kwargs):
        """Скачивает изображение, принадлежащее записи текущей таблицы."""

        record = self.get_object()

        field_name = request.query_params.get("field")
        image_path = request.query_params.get("path")

        if not field_name or not image_path:
            return Response(
                {"detail": "Не указано изображение для скачивания."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        image_field = record.table.fields.filter(
            name=field_name,
            field_type="image",
        ).first()

        if image_field is None:
            return Response(
                {"detail": "Поле изображений не найдено."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if image_path not in record.values.get(field_name, []):
            return Response(
                {"detail": "Изображение не принадлежит этой записи."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not default_storage.exists(image_path):
            return Response(
                {"detail": "Файл не найден."},
                status=status.HTTP_404_NOT_FOUND,
            )

        file = default_storage.open(image_path, "rb")

        return FileResponse(
            file,
            as_attachment=True,
            filename=image_path.rsplit("/", 1)[-1],
        )

    @action(
        detail=True,
        methods=["get"],
        url_path="download-file",
    )
    def download_file(self, request, *args, **kwargs):
        """Скачивает документ, принадлежащий записи текущей таблицы."""

        record = self.get_object()

        field_name = request.query_params.get("field")
        file_path = request.query_params.get("path")

        if not field_name or not file_path:
            return Response(
                {"detail": "Не указан документ для скачивания."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        file_field = record.table.fields.filter(
            name=field_name,
            field_type="file",
        ).first()

        if file_field is None:
            return Response(
                {"detail": "Поле документов не найдено."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if file_path not in record.values.get(field_name, []):
            return Response(
                {"detail": "Документ не принадлежит этой записи."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not default_storage.exists(file_path):
            return Response(
                {"detail": "Файл не найден."},
                status=status.HTTP_404_NOT_FOUND,
            )

        file = default_storage.open(file_path, "rb")

        return FileResponse(
            file,
            as_attachment=True,
            filename=file_path.rsplit("/", 1)[-1],
        )

