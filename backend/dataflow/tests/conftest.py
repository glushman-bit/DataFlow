from io import BytesIO

import pytest
from django.contrib.auth import get_user_model
from PIL import Image
from rest_framework.test import APITestCase

from dataflow.models import DataField, DataRecord, DataTable, FieldType


class DataFieldViewSetTests(APITestCase):
    def setUp(self):
        """Подготовка данных перед каждым тестом."""

        User = get_user_model()

        self.user = User.objects.create_user(
            username="field_user",
            password="test_password",
        )

        self.table = DataTable.objects.create(
            owner=self.user,
            name="Моя таблица",
        )

        DataField.objects.create(
            table=self.table,
            name="title",
            label="Название",
            field_type="text",
        )

        self.client.force_authenticate(user=self.user)


class DataRecordViewSetTests(APITestCase):
    def setUp(self):
        """Подготовка данных перед каждым тестом."""

        User = get_user_model()

        self.user = User.objects.create_user(
            username="record_user",
            password="test_password",
        )

        self.table = DataTable.objects.create(
            owner=self.user,
            name="Моя таблица",
        )

        DataField.objects.create(
            table=self.table,
            name="title",
            label="Название",
            field_type="text",
            required=True,
        )

        DataField.objects.create(
            table=self.table,
            name="quantity",
            label="Количество",
            field_type="integer",
            required=True,
        )

        DataField.objects.create(
            table=self.table,
            name="price",
            label="Цена",
            field_type=FieldType.DECIMAL,
            required=False,
        )

        self.record = DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Тестовая заявка",
                "quantity": 10,
                "price": 500,
            },
        )

        self.client.force_authenticate(user=self.user)


class TestOrderRecords(DataRecordViewSetTests):
    """Класс тестирования сортировки записей."""

    def setUp(self):
        super().setUp()

        DataField.objects.create(
            table=self.table,
            name="created_date",
            label="Дата создания",
            field_type=FieldType.DATE,
            required=False,
        )

        DataField.objects.create(
            table=self.table,
            name="created_at",
            label="Дата и время создания",
            field_type=FieldType.DATETIME,
            required=False,
        )

        DataField.objects.create(
            table=self.table,
            name="is_completed",
            label="Выполнено",
            field_type=FieldType.BOOLEAN,
            required=False,
        )

        self.record.values["created_at"] = "2026-01-10T10:00:00"
        self.record.values["created_date"] = "2026-01-10"
        self.record.save(update_fields=["values"])


class TestOrderIntDecTxtDateBool(TestOrderRecords):
    """Тестирование сортировки integer, decimal, text, date, datetime, boolean."""

    def setUp(self):
        super().setUp()


class TestOrderEmailPhoneUrl(TestOrderRecords):
    """Тестирование сортировки email, phone и url."""

    def setUp(self):
        super().setUp()

        DataField.objects.create(
            table=self.table,
            name="email",
            label="Электронная почта",
            field_type=FieldType.EMAIL,
            required=False,
        )

        DataField.objects.create(
            table=self.table,
            name="phone",
            label="Телефон",
            field_type=FieldType.PHONE,
            required=False,
        )

        DataField.objects.create(
            table=self.table,
            name="url",
            label="Веб-сайт",
            field_type=FieldType.URL,
            required=False,
        )

        DataRecord.objects.create(
            table=self.table,
            values={"email": "user@example.com"},
        )

        DataRecord.objects.create(
            table=self.table,
            values={"email": "admin@example.com"},
        )

        DataRecord.objects.create(table=self.table, values={"email": "info@example.com"})

        DataRecord.objects.create(
            table=self.table,
            values={"phone": "+79990000003"},
        )

        DataRecord.objects.create(
            table=self.table,
            values={"phone": "+79990000001"},
        )

        DataRecord.objects.create(
            table=self.table,
            values={"phone": "+79990000002"},
        )

        DataRecord.objects.create(
            table=self.table,
            values={"url": "https://example.com/c"},
        )

        DataRecord.objects.create(
            table=self.table,
            values={"url": "https://example.com/a"},
        )

        DataRecord.objects.create(
            table=self.table,
            values={"url": "https://example.com/b"},
        )


@pytest.fixture
def data_table(db, django_user_model):
    """Создаёт тестовую таблицу с несколькими типами полей."""

    user = django_user_model.objects.create_user(
        username="tester",
        password="test_password",
    )

    table = DataTable.objects.create(
        owner=user,
        name="Тестовая таблица",
    )

    DataField.objects.create(
        table=table,
        name="title",
        label="Название",
        field_type="text",
        required=True,
    )

    DataField.objects.create(
        table=table,
        name="quantity",
        label="Количество",
        field_type="integer",
        required=True,
    )

    DataField.objects.create(
        table=table,
        name="price",
        label="Цена",
        field_type="decimal",
        required=False,
    )

    return table


@pytest.fixture
def data_field():
    """Тестовые данные поля."""

    data = {
        "name": "customer",
        "label": "Клиент",
        "field_type": "text",
        "required": False,
        "order": 1,
        "settings": {},
    }

    return data


def create_test_image(format="JPEG"):
    """Создаёт тестовое изображение в памяти."""

    image = Image.new("RGB", (100, 100), color="red")
    image_file = BytesIO()
    image.save(image_file, format=format)
    image_file.seek(0)

    return image_file

