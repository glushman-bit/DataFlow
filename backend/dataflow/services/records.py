from decimal import Decimal

from django.core.exceptions import PermissionDenied, ValidationError

from dataflow.models import DataRecord, DataTable
from dataflow.services.files import save_files
from dataflow.services.images import save_images
from dataflow.services.validation import validate_record_values


def create_record(user, table, values, image_files=None, file_files=None):
    """Проверяет права доступа, валидирует и сохраняет запись."""

    if table.owner_id != user.pk:
        raise PermissionDenied("У вас нет доступа к этой таблице.")

    image_files = image_files or {}
    file_files = file_files or {}

    fields = {
        field.name: field
        for field in table.fields.all()
    }

    # Проверяем переданные IMAGE-поля до сохранения файлов.
    for field_name, _files in image_files.items():
        field = fields.get(field_name)

        if field is None:
            raise ValidationError({
                field_name: "Такого поля нет в таблице."
            })

        if field.field_type != "image":
            raise ValidationError({
                field_name: "Загружать изображения можно только в поля типа IMAGE."
            })

    # Проверяем переданные FILE-поля до сохранения документов.
    for field_name, _files in file_files.items():
        field = fields.get(field_name)

        if field is None:
            raise ValidationError({
                field_name: "Такого поля нет в таблице."
            })

        if field.field_type != "file":
            raise ValidationError({
                field_name: "Загружать документы можно только в поля типа FILE."
            })

    # Учитываем IMAGE-поля, для которых действительно переданы файлы.
    provided_image_fields = {
        field_name
        for field_name, files in image_files.items()
        if files
    }

    # Учитываем FILE-поля, для которых действительно переданы файлы.
    provided_file_fields = {
        field_name
        for field_name, files in file_files.items()
        if files
    }

    validated_values = validate_record_values(
        table,
        values,
        provided_image_fields=provided_image_fields,
        provided_file_fields=provided_file_fields,
    )

    # Сохраняем файлы только после успешной проверки значений.
    for field_name, files in image_files.items():
        if files:
            validated_values[field_name] = save_images(files, field_name)

    # Сохраняем документы только после успешной проверки значений.
    for field_name, files in file_files.items():
        if files:
            validated_values[field_name] = save_files(files, field_name)

    # Подготавливаем значения для сохранения в JSONField
    json_values = {
        name: str(value) if isinstance(value, Decimal) else value for name, value in validated_values.items()
    }

    return DataRecord.objects.create(
        table=table,
        values=json_values,
    )


def get_user_table(user, table_id):
    """Возвращает таблицу, принадлежащую пользователю."""

    return DataTable.objects.get(
        pk=table_id,
        owner=user,
    )


def get_user_records(user, table_id):
    """Возвращает записи из таблицы пользователя."""

    table = get_user_table(user, table_id)

    return table.records.all()


def update_record(user, table_id, record_id, values):
    """Проверяет права доступа, валидирует и обновляет запись."""

    table = get_user_table(user, table_id)

    record = table.records.get(pk=record_id)

    validated_values = validate_record_values(table, values)

    json_values = {
        name: str(value) if isinstance(value, Decimal) else value for name, value in validated_values.items()
    }

    record.values = json_values
    record.save(update_fields=["values", "updated_at"])

    return record


def delete_record(user, table_id, record_id):
    """Проверяет права доступа и удаляет запись."""

    table = get_user_table(user, table_id)

    record = table.records.get(pk=record_id)

    record.delete()
