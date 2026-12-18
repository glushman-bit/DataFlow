import json
from types import SimpleNamespace

import pytest
from django.contrib.auth import get_user_model
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.http import QueryDict
from rest_framework import serializers

from dataflow.serializers import DataFieldSerializer, DataRecordSerializer, DataTableSerializer

from ..models import DataField, DataRecord
from ..services.files import save_files
from ..services.images import save_images
from .conftest import create_test_image


@pytest.mark.django_db
def test_data_table_serializer_create():
    """Проверяет создание таблицы через сериализатор."""

    user = get_user_model().objects.create_user(
        username="serializer_user",
        password="test_password",
    )

    data = {
        "name": "Новая таблица",
        "settings": {
            "view": "table",
        },
    }

    serializer = DataTableSerializer(data=data)

    assert serializer.is_valid(), serializer.errors

    table = serializer.save(owner=user)

    assert table.name == "Новая таблица"
    assert table.settings == {"view": "table"}
    assert table.owner == user


def test_data_table_serializer_invalid_data():
    """Проверяет отклонение некорректных данных."""

    data = {
        "settings": {
            "view": "table",
        }
    }

    serializer = DataTableSerializer(data=data)

    assert not serializer.is_valid()
    assert "name" in serializer.errors


@pytest.mark.django_db
def test_data_field_serializer_create(data_table):
    """Проверяет создание поля через сериализатор."""

    data = {
        "name": "status",
        "label": "Статус",
        "field_type": "text",
        "required": True,
        "order": 1,
        "settings": {},
    }

    serializer = DataFieldSerializer(data=data)

    assert serializer.is_valid(), serializer.errors

    field = serializer.save(table=data_table)

    assert field.name == "status"
    assert field.label == "Статус"
    assert field.field_type == "text"
    assert field.required is True
    assert field.table == data_table


def test_data_field_serializer_invalid_data():
    """Проверяет отклонение некорректных данных."""

    data = {
        "name": "status",
        "field_type": "text",
    }

    serializer = DataFieldSerializer(data=data)

    assert not serializer.is_valid()
    assert "label" in serializer.errors


@pytest.mark.django_db
def test_data_record_serializer_create(data_table):
    """Проверяет создание записи через сериализатор."""

    data = {
        "values": {
            "title": "Покраска деталей",
            "quantity": "10",
            "price": "1500.50",
        },
    }

    request = SimpleNamespace(user=data_table.owner)

    serializer = DataRecordSerializer(
        data=data,
        context={
            "table": data_table,
            "request": request,
        },
    )

    assert serializer.is_valid(), serializer.errors

    record = serializer.save()

    assert record.table == data_table
    assert record.values["title"] == "Покраска деталей"
    assert record.values["quantity"] == 10
    assert record.values["price"] == "1500.50"


"""
В отличие от предыдущих сериализаторов, DataRecordSerializer использует context.
- table — таблица, в которую добавляем запись.
- request — объект с пользователем, от имени которого создаётся запись.
SimpleNamespace позволяет создать простой объект с атрибутом user, не создавая полноценный HTTP-запрос.
Мы проверяем не только создание записи, но и результат работы validate_record_values() и преобразование 
Decimal в строку перед сохранением в JSONField.
"""


@pytest.mark.django_db
def test_data_record_serializer_invalid_values(data_table):
    """Проверяет отклонение некорректных значений."""

    data = {
        "values": {
            "title": "Покраска деталей",
            "quantity": "много",
            "price": "1500.50",
        },
    }

    serializer = DataRecordSerializer(
        data=data,
        context={"table": data_table},
    )

    assert not serializer.is_valid()
    assert "values" in serializer.errors


def test_data_record_serializer_without_table():
    """Проверяет ошибку при отсутствии таблицы в context."""

    data = {
        "values": {
            "title": "Покраска деталей",
            "quantity": 10,
            "price": "1500.50",
        },
    }

    serializer = DataRecordSerializer(data=data)

    assert not serializer.is_valid()
    assert "values" in serializer.errors


@pytest.mark.django_db
def test_data_record_serializer_without_request(data_table):
    """Проверяет ошибку при отсутствии request в context."""

    data = {
        "values": {
            "title": "Покраска деталей",
            "quantity": 10,
            "price": "1500.50",
        },
    }

    serializer = DataRecordSerializer(
        data=data,
        context={"table": data_table},
    )

    assert serializer.is_valid(), serializer.errors

    with pytest.raises(serializers.ValidationError):
        serializer.save()


"""
- Данные корректны — is_valid() возвращает True.
- При вызове save() запускается create().
- create() обнаруживает отсутствие request и выдаёт ожидаемую ошибку.
"""


@pytest.mark.django_db
def test_data_record_serializer_update(data_table):
    """Проверяет обновление записи через сериализатор."""

    record = DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Старая заявка",
            "quantity": 5,
            "price": "1000.00",
        },
    )

    data = {
        "values": {
            "title": "Новая заявка",
            "quantity": 10,
            "price": "2500.50",
        },
    }

    serializer = DataRecordSerializer(
        instance=record,
        data=data,
        context={"table": data_table},
    )

    assert serializer.is_valid(), serializer.errors

    updated_record = serializer.save()

    assert updated_record.values["title"] == "Новая заявка"
    assert updated_record.values["quantity"] == 10
    assert updated_record.values["price"] == "2500.50"


@pytest.mark.django_db
def test_data_record_serializer_patch_merge(data_table):
    """Проверяет объединение значений при частичном обновлении."""

    record = DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Старая заявка",
            "quantity": 5,
            "price": "1000.00",
        },
    )

    data = {
        "values": {
            "title": "Обновлённая заявка",
        },
    }

    serializer = DataRecordSerializer(
        instance=record,
        data=data,
        partial=True,
        context={"table": data_table},
    )

    assert serializer.is_valid(), serializer.errors

    updated_record = serializer.save()

    assert updated_record.values["title"] == "Обновлённая заявка"
    assert updated_record.values["quantity"] == 5
    assert updated_record.values["price"] == "1000.00"


"""
- partial=True включает режим частичного обновления.
- Передаём только title.
- quantity и price должны сохраниться из старой записи.
"""

@pytest.mark.django_db
def test_update_record_adds_images_without_removing_existing(data_table):
    """При обновлении записи новые изображения добавляются к существующим."""

    image_field = DataField.objects.create(
        table=data_table,
        name="photos",
        label="Фотографии",
        field_type="image",
    )

    old_image = create_test_image("JPEG")
    old_file = SimpleUploadedFile(
        name="old.jpg",
        content=old_image.getvalue(),
        content_type="image/jpeg",
    )

    old_paths = save_images([old_file], image_field.name)

    record = DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Тестовая запись",
            "quantity": 10,
            "photos": old_paths,
        },
    )

    new_image = create_test_image("JPEG")
    new_file = SimpleUploadedFile(
        name="new.jpg",
        content=new_image.getvalue(),
        content_type="image/jpeg",
    )

    serializer = DataRecordSerializer()
    serializer._image_files = {
        "photos": [new_file],
    }

    try:
        updated_record = serializer.update(
            record,
            {
                "values": record.values.copy(),
            },
        )

        image_paths = updated_record.values["photos"]

        assert len(image_paths) == 2
        assert old_paths[0] in image_paths

        new_paths = [
            path for path in image_paths
            if path not in old_paths
        ]

        assert len(new_paths) == 1
        assert default_storage.exists(old_paths[0])
        assert default_storage.exists(new_paths[0])

    finally:
        for path in record.values.get("photos", []):
            default_storage.delete(path)


@pytest.mark.django_db
def test_serializer_update_adds_images_from_multipart(data_table):
    """Сериализатор добавляет новые изображения из multipart-запроса."""

    image_field = DataField.objects.create(
        table=data_table,
        name="photos",
        label="Фотографии",
        field_type="image",
    )

    old_image = create_test_image("JPEG")
    old_file = SimpleUploadedFile(
        name="old.jpg",
        content=old_image.getvalue(),
        content_type="image/jpeg",
    )

    old_paths = save_images([old_file], image_field.name)

    record = DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Тестовая запись",
            "quantity": 10,
            "photos": old_paths,
        },
    )

    new_image = create_test_image("JPEG")
    new_file = SimpleUploadedFile(
        name="new.jpg",
        content=new_image.getvalue(),
        content_type="image/jpeg",
    )

    data = QueryDict("", mutable=True)
    data["values"] = json.dumps({
        "title": "Обновлённая запись",
    })
    data.setlist("images_photos", [new_file])

    serializer = DataRecordSerializer(
        instance=record,
        data=data,
        partial=True,
        context={"table": data_table},
    )

    try:
        assert serializer.is_valid(), serializer.errors

        updated_record = serializer.save()
        image_paths = updated_record.values["photos"]

        assert len(image_paths) == 2
        assert old_paths[0] in image_paths
        assert updated_record.values["title"] == "Обновлённая запись"

        new_paths = [
            path for path in image_paths
            if path not in old_paths
        ]

        assert len(new_paths) == 1
        assert default_storage.exists(old_paths[0])
        assert default_storage.exists(new_paths[0])

    finally:
        for path in record.values.get("photos", []):
            default_storage.delete(path)


def test_serializer_create_with_required_image_field(data_table):
    """Создаёт запись с обязательным изображением через сериализатор."""

    from types import SimpleNamespace

    image_field = DataField.objects.create(
        table=data_table,
        name="photos",
        label="Фотографии",
        field_type="image",
        required=True,
    )

    image = create_test_image("JPEG")
    uploaded_file = SimpleUploadedFile(
        name="photo.jpg",
        content=image.getvalue(),
        content_type="image/jpeg",
    )

    data = QueryDict("", mutable=True)
    data["values"] = json.dumps({
        "title": "Тестовая запись",
        "quantity": 10,
    })
    data.setlist("images_photos", [uploaded_file])

    request = SimpleNamespace(user=data_table.owner)

    serializer = DataRecordSerializer(
        data=data,
        context={
            "table": data_table,
            "request": request,
        },
    )

    try:
        assert serializer.is_valid(), serializer.errors

        record = serializer.save()

        image_paths = record.values[image_field.name]

        assert len(image_paths) == 1
        assert default_storage.exists(image_paths[0])

    finally:
        if serializer.instance:
            for path in serializer.instance.values.get(image_field.name, []):
                default_storage.delete(path)


def test_serializer_update_rejects_invalid_image_without_losing_old_images(data_table):
    """Отклоняет некорректное изображение при PATCH, сохраняя старые файлы."""

    image_field = DataField.objects.create(
        table=data_table,
        name="photos",
        label="Фотографии",
        field_type="image",
    )

    old_image = create_test_image("JPEG")
    old_file = SimpleUploadedFile(
        name="old_photo.jpg",
        content=old_image.getvalue(),
        content_type="image/jpeg",
    )
    old_paths = save_images([old_file], image_field.name)

    record = DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Старая запись",
            "quantity": 10,
            "photos": old_paths,
        },
    )

    invalid_file = SimpleUploadedFile(
        name="document.jpg",
        content=b"This is not an image",
        content_type="image/jpeg",
    )

    data = QueryDict("", mutable=True)
    data["values"] = json.dumps({
        "title": "Обновлённая запись",
    })
    data.setlist("images_photos", [invalid_file])

    serializer = DataRecordSerializer(
        instance=record,
        data=data,
        partial=True,
        context={"table": data_table},
    )

    try:
        assert not serializer.is_valid()

        assert "photos" in str(serializer.errors) or "images_photos" in str(serializer.errors)

        assert default_storage.exists(old_paths[0])

        record.refresh_from_db()
        assert record.values["photos"] == old_paths

    finally:
        for path in old_paths:
            default_storage.delete(path)


@pytest.mark.django_db
def test_data_record_serializer_without_table_context(data_table):
    """Проверяет сериализацию записи без таблицы в контексте."""

    record = DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Тестовая заявка",
            "quantity": 5,
            "price": "1000.00",
        },
    )

    serializer = DataRecordSerializer(instance=record)

    representation = serializer.data

    assert representation["values"]["price"] == "1000.00"


@pytest.mark.django_db
def test_data_record_serializer_rejects_invalid_json_values(data_table):
    """Проверяет отклонение некорректного JSON в values."""

    serializer = DataRecordSerializer(
        data={"values": "не JSON"},
        context={"table": data_table},
    )

    assert not serializer.is_valid()
    assert "Некорректный формат JSON." in str(serializer.errors)


@pytest.mark.django_db
def test_data_record_serializer_rejects_non_dict_values(data_table):
    """Проверяет отклонение values, если после разбора JSON это не словарь."""

    serializer = DataRecordSerializer(
        data={"values": "[]"},
        context={"table": data_table},
    )

    assert not serializer.is_valid()
    assert "Значения записи должны быть словарём." in str(serializer.errors)


@pytest.mark.django_db
def test_data_record_serializer_rejects_images_for_unknown_field(data_table):
    """Проверяет отклонение изображения для несуществующего поля."""

    serializer = DataRecordSerializer(
        data={
            "values": "{}",
            "images_unknown_field": create_test_image(),
        },
        context={"table": data_table},
    )

    assert not serializer.is_valid()
    assert "Поле изображения не найдено в таблице." in str(serializer.errors)


@pytest.mark.django_db
def test_update_record_adds_files_without_removing_existing(data_table):
    """При обновлении записи новые документы добавляются к существующим."""

    file_field = DataField.objects.create(
        table=data_table,
        name="documents",
        label="Документы",
        field_type="file",
    )

    old_file = SimpleUploadedFile(
        name="old.pdf",
        content=b"Old document",
        content_type="application/pdf",
    )

    old_paths = save_files([old_file], file_field.name)

    record = DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Тестовая запись",
            "quantity": 10,
            "documents": old_paths,
        },
    )

    new_file = SimpleUploadedFile(
        name="new.docx",
        content=b"New document",
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )

    data = QueryDict("", mutable=True)
    data["values"] = json.dumps({
        "title": "Обновлённая запись",
    })
    data.setlist("files_documents", [new_file])

    serializer = DataRecordSerializer(
        instance=record,
        data=data,
        partial=True,
        context={"table": data_table},
    )

    try:
        assert serializer.is_valid(), serializer.errors

        updated_record = serializer.save()
        file_paths = updated_record.values["documents"]

        assert len(file_paths) == 2
        assert old_paths[0] in file_paths
        assert updated_record.values["title"] == "Обновлённая запись"

        new_paths = [
            path for path in file_paths
            if path not in old_paths
        ]

        assert len(new_paths) == 1
        assert default_storage.exists(old_paths[0])
        assert default_storage.exists(new_paths[0])

    finally:
        for path in updated_record.values.get("documents", []) if serializer.instance else old_paths:
            if default_storage.exists(path):
                default_storage.delete(path)
