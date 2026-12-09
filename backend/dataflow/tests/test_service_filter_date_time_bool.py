from rest_framework import serializers

from dataflow.models import DataField, DataRecord, FieldType
from dataflow.services.filters import filter_records
from dataflow.tests.conftest import DataRecordViewSetTests


class TestFilterDateTimeBool(DataRecordViewSetTests):
    """Тестирование фильтрации дат, времени и логических значений."""

    def setUp(self):
        super().setUp()

        DataField.objects.create(
            table=self.table,
            name="created_date",
            label="Дата",
            field_type=FieldType.DATE,
            required=False,
        )

        DataField.objects.create(
            table=self.table,
            name="created_at",
            label="Дата и время",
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

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 1",
                "quantity": 10,
                "price": "500",
                "created_date": "2026-01-10",
                "created_at": "2026-01-10T10:00:00",
                "is_completed": True,
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 2",
                "quantity": 20,
                "price": "700",
                "created_date": "2026-01-15",
                "created_at": "2026-01-15T12:00:00",
                "is_completed": False,
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 3",
                "quantity": 30,
                "price": "900",
                "created_date": "2026-01-20",
                "created_at": "2026-01-20T14:00:00",
                "is_completed": True,
            },
        )

    def test_filter_text_by_eq(self):
        """Фильтрация текстового поля по точному совпадению."""

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[title__eq]": "Заявка 2"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["values"]["title"],
            "Заявка 2",
        )

    def test_filter_date_by_eq(self):
        """Фильтрация даты по точному совпадению."""

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[created_date__eq]": "2026-01-15"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["values"]["created_date"],
            "2026-01-15",
        )

    def test_filter_date_by_gt(self):
        """Фильтрация дат больше указанной."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[created_date__gt]": "2026-01-15"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["values"]["created_date"],
            "2026-01-20",
        )

    def test_filter_date_by_gte(self):
        """Фильтрация дат больше или равных указанной."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[created_date__gte]": "2026-01-15"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 2)

        dates = {record["values"]["created_date"] for record in response.data["results"]}

        self.assertEqual(dates, {"2026-01-15", "2026-01-20"})

    def test_filter_date_by_lt(self):
        """Фильтрация дат меньше указанной."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[created_date__lt]": "2026-01-15"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["values"]["created_date"],
            "2026-01-10",
        )

    def test_filter_date_by_lte(self):
        """Фильтрация дат меньше или равных указанной."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[created_date__lte]": "2026-01-15"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 2)

        dates = {record["values"]["created_date"] for record in response.data["results"]}

        self.assertEqual(dates, {"2026-01-10", "2026-01-15"})

    def test_filter_date_with_invalid_value(self):
        """Некорректная дата должна возвращать ошибку 400."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[created_date__eq]": "15-01-2026"},
        )

        self.assertEqual(response.status_code, 400)

    def test_filter_datetime_by_eq(self):
        """Фильтрация даты и времени по точному совпадению."""

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[created_at__eq]": "2026-01-15T12:00:00"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["values"]["created_at"],
            "2026-01-15T12:00:00",
        )

    def test_filter_datetime_by_gt(self):
        """"""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[created_at__gt]": "2026-01-15T12:00:00"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["values"]["title"],
            "Заявка 3",
        )

    def test_filter_datetime_by_gte(self):
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[created_at__gte]": "2026-01-15T12:00:00"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 2)
        self.assertCountEqual(
            [record["values"]["title"] for record in response.data["results"]],
            ["Заявка 2", "Заявка 3"],
        )

    def test_filter_datetime_by_lt(self):
        """Тест datetime фильтрация по меньшему значению."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[created_at__lt]": "2026-01-15T12:00:00"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["values"]["title"],
            "Заявка 1",
        )

    def test_filter_datetime_by_lte(self):
        """Тест datetime меньше или равно."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[created_at__lte]": "2026-01-15T12:00:00"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 2)
        self.assertCountEqual(
            [record["values"]["title"] for record in response.data["results"]],
            ["Заявка 1", "Заявка 2"],
        )

    def test_filter_boolean_by_true(self):
        """Тест фильтрация при истинном значении."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[is_completed__eq]": "true"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 2)
        self.assertCountEqual(
            [record["values"]["title"] for record in response.data["results"]],
            ["Заявка 1", "Заявка 3"],
        )

    def test_filter_boolean_by_false(self):
        """Тест фильтрация при ложном значении."""
        response = self.client.get(f"/api/tables/{self.table.id}/records/", {"filter[is_completed__eq]": "false"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["values"]["title"],
            "Заявка 2",
        )

    def test_filter_boolean_with_invalid_value(self):
        """Тест на некорректное логическое значение."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[is_completed__eq]": "maybe"},
        )

        self.assertEqual(response.status_code, 400)

    def test_filter_boolean_with_unsupported_operator(self):
        """Тест на неподдерживаемые операторы."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[is_completed__gt]": "true"},
        )

        self.assertEqual(response.status_code, 400)

    def test_filter_records_without_filter_params_returns_queryset(self):
        """Проверяет, что без параметров фильтрации возвращается исходный queryset."""

        queryset = DataRecord.objects.filter(table=self.table)

        result = filter_records(queryset, self.table, {})

        assert result.query == queryset.query

    def test_filter_date_rejects_unsupported_operator(self):
        """Проверяет отклонение неподдерживаемого оператора для поля даты."""

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[created_date__contains]": "2026"},
        )

        print("Респонс -", response.data)
        # print("Респонс.резалт -", response.data["results"])

        self.assertEqual(response.status_code, 400)
        self.assertIn(
            "Для полей даты поддерживаются операторы eq, gt, gte, lt и lte.",
            str(response.data),
        )

    def test_filter_datetime_rejects_unsupported_operator(self):
        """Проверяет отклонение неподдерживаемого оператора для даты и времени."""

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[created_at__contains]": "2026"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn(
            "Для полей даты и времени поддерживаются операторы eq, gt, gte, lt и lte.",
            str(response.data),
        )

    def test_filter_datetime_rejects_invalid_value(self):
        """Проверяет отклонение некорректного значения даты и времени."""

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[created_at__eq]": "invalid-date"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("Ожидается дата и время", str(response.data))

    def test_filter_datetime_rejects_invalid_iso_format(self):
        """Проверяет отклонение значения, которое нельзя преобразовать в datetime."""

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[created_at__eq]": "2026-01-10T10:00:00+25:00"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn(
            "Ожидается дата и время в формате ISO.",
            str(response.data),
        )

    def test_filter_boolean_rejects_non_string_value(self):
        """Проверяет отклонение нестрокового значения для логического фильтра."""

        queryset = DataRecord.objects.filter(table=self.table)

        with self.assertRaises(serializers.ValidationError) as error:
            filter_records(
                queryset,
                self.table,
                {"filter[is_completed__eq]": True},
            )

        self.assertIn(
            "Ожидается логическое значение true или false.",
            str(error.exception),
        )

    def test_filter_records_rejects_unsupported_field_type(self):
        """Проверяет отклонение фильтрации по неподдерживаемому типу поля."""

        DataField.objects.create(
            table=self.table,
            name="photos",
            label="Фотографии",
            field_type=FieldType.IMAGE,
        )

        queryset = DataRecord.objects.filter(table=self.table)

        with self.assertRaises(serializers.ValidationError) as error:
            filter_records(
                queryset,
                self.table,
                {"filter[photos__eq]": "photo.jpg"},
            )

        self.assertIn(
            "Оператор eq пока поддерживается только для числовых полей.",
            str(error.exception),
        )
