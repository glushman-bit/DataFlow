from dataflow.models import DataRecord, DataField, FieldType
from dataflow.tests.test_views_datarecord import DataRecordViewSetTests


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
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["values"]["title"],
            "Заявка 2",
        )

    def test_filter_date_by_eq(self):
        """Фильтрация даты по точному совпадению."""

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[created_date__eq]": "2026-01-15"},
        )

        print(response.data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["values"]["created_date"],
            "2026-01-15",
        )

    def test_filter_date_by_gt(self):
        """Фильтрация дат больше указанной."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[created_date__gt]": "2026-01-15"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["values"]["created_date"],
            "2026-01-20",
        )

    def test_filter_date_by_gte(self):
        """Фильтрация дат больше или равных указанной."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[created_date__gte]": "2026-01-15"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)

        dates = {
            record["values"]["created_date"]
            for record in response.data
        }

        self.assertEqual(dates, {"2026-01-15", "2026-01-20"})

    def test_filter_date_by_lt(self):
        """Фильтрация дат меньше указанной."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[created_date__lt]": "2026-01-15"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["values"]["created_date"],
            "2026-01-10",
        )
