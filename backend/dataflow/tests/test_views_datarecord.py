
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone

from dataflow.models import DataField, DataRecord, DataTable
from dataflow.tests.conftest import TestsDataRecordViewSet


class TestDataRecord(TestsDataRecordViewSet):
    """Класс тестирования записей."""

    def test_data_record_list_authenticated(self):
        """Проверка получения списка записей."""

        response = self.client.get(f"/api/tables/{self.table.id}/records/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)

        self.assertEqual(
            response.data["results"][0]["values"]["title"],
            "Тестовая заявка",
        )

        self.assertEqual(
            response.data["results"][0]["values"]["quantity"],
            10,
        )

    def test_data_record_create_authenticated(self):
        """Проверка создания новой записи."""

        data = {
            "values": {
                "title": "Новая заявка",
                "quantity": 25,
            }
        }

        response = self.client.post(
            f"/api/tables/{self.table.id}/records/",
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        self.assertEqual(
            response.data["values"]["title"],
            "Новая заявка",
        )

        self.assertEqual(
            response.data["values"]["quantity"],
            25,
        )

        self.assertEqual(
            DataRecord.objects.filter(table=self.table).count(),
            2,
        )

    def test_data_record_update_authenticated(self):
        """Проверка частичного обновления записи."""

        data = {
            "values": {
                "title": "Обновлённая заявка",
            }
        }

        response = self.client.patch(
            f"/api/tables/{self.table.id}/records/{self.record.id}/",
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["values"]["title"],
            "Обновлённая заявка",
        )

        # Проверяем, что quantity сохранилось.
        self.assertEqual(
            response.data["values"]["quantity"],
            10,
        )

        self.record.refresh_from_db()

        self.assertEqual(
            self.record.values["title"],
            "Обновлённая заявка",
        )

    def test_data_record_update_put(self):
        """Проверка полного обновления записи."""

        data = {
            "values": {
                "title": "Полностью обновлённая заявка",
                "quantity": 50,
            }
        }

        response = self.client.put(
            f"/api/tables/{self.table.id}/records/{self.record.id}/",
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["values"]["title"],
            "Полностью обновлённая заявка",
        )

        self.assertEqual(
            response.data["values"]["quantity"],
            50,
        )

        self.record.refresh_from_db()

        self.assertEqual(
            self.record.values["quantity"],
            50,
        )

    def test_data_record_delete_authenticated(self):
        """Проверка удаления записи."""

        response = self.client.delete(f"/api/tables/{self.table.id}/records/{self.record.id}/")

        self.assertEqual(response.status_code, 204)

        self.assertFalse(DataRecord.objects.filter(pk=self.record.id).exists())

    def test_data_record_list_foreign_table(self):
        """Проверка доступа к записям чужой таблицы."""

        User = get_user_model()
        another_user = User.objects.create_user(
            username="another_user",
            password="test_password",
        )

        another_table = DataTable.objects.create(
            owner=another_user,
            name="Чужая таблица",
        )

        DataRecord.objects.create(
            table=another_table,
            values={"title": "Чужая заявка"},
        )

        response = self.client.get(f"/api/tables/{another_table.id}/records/")

        self.assertEqual(response.status_code, 404)

    def test_data_record_detail_foreign_record(self):
        """Проверка доступа к чужой записи."""

        another_user = get_user_model().objects.create_user(
            username="another_user",
            password="test_password",
        )

        another_table = DataTable.objects.create(
            owner=another_user,
            name="Чужая таблица",
        )

        foreign_record = DataRecord.objects.create(
            table=another_table,
            values={
                "title": "Чужая заявка",
                "quantity": 50,
            },
        )

        response = self.client.get(f"/api/tables/{self.table.id}/records/{foreign_record.id}/")

        self.assertEqual(response.status_code, 404)

    def test_data_record_list_unauthenticated(self):
        """Проверка запрета доступа без авторизации."""

        self.client.force_authenticate(user=None)

        response = self.client.get(f"/api/tables/{self.table.id}/records/")

        self.assertEqual(response.status_code, 401)

    def test_data_record_create_unauthenticated(self):
        """Проверка запрета создания записи без авторизации."""

        self.client.force_authenticate(user=None)

        response = self.client.post(
            f"/api/tables/{self.table.id}/records/",
            {
                "values": {
                    "title": "Новая заявка",
                    "quantity": 25,
                }
            },
            format="json",
        )

        self.assertEqual(response.status_code, 401)

        self.assertEqual(
            DataRecord.objects.filter(table=self.table).count(),
            1,
        )

    def test_data_record_update_unauthenticated(self):
        """Проверка запрета обновления записи без авторизации."""

        self.client.force_authenticate(user=None)

        response = self.client.patch(
            f"/api/tables/{self.table.id}/records/{self.record.id}/",
            {
                "values": {
                    "title": "Изменённая заявка",
                }
            },
            format="json",
        )

        self.assertEqual(response.status_code, 401)

        self.record.refresh_from_db()

        self.assertEqual(
            self.record.values["title"],
            "Тестовая заявка",
        )

    def test_data_record_delete_unauthenticated(self):
        """Проверка запрета удаления записи без авторизации."""

        self.client.force_authenticate(user=None)

        response = self.client.delete(f"/api/tables/{self.table.id}/records/{self.record.id}/")

        self.assertEqual(response.status_code, 401)

        self.assertTrue(DataRecord.objects.filter(pk=self.record.id).exists())

    def test_overdue_returns_empty_list_when_no_overdue_records(self):
        """Возвращает пустой список, если просроченных записей нет."""

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/overdue/",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"], [])
        self.assertEqual(response.data["count"], 0)
        self.assertIsNone(response.data["next"])
        self.assertIsNone(response.data["previous"])

    def test_overdue_returns_overdue_records(self):
        """Возвращает просроченные записи с информацией о просроченных полях."""

        field = DataField.objects.create(
            table=self.table,
            name="due_date",
            label="Срок",
            field_type="date",
            settings={"deadline": {"enabled": True}},
        )

        overdue_date = timezone.localdate() - timedelta(days=1)

        record = DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Просроченная запись",
                "quantity": 10,
                field.name: overdue_date.isoformat(),
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/overdue/",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(len(response.data["results"]), 1)

        result = response.data["results"][0]

        self.assertEqual(result["id"], record.id)
        self.assertIn("overdue_fields", result)
        self.assertEqual(
            result["overdue_fields"],
            [
                {
                    "name": field.name,
                    "label": field.label,
                    "value": overdue_date.isoformat(),
                }
            ],
        )

    def test_overdue_respects_limit_and_offset(self):
        """Проверяет пагинацию просроченных записей."""

        field = DataField.objects.create(
            table=self.table,
            name="due_date",
            label="Срок",
            field_type="date",
            settings={"deadline": {"enabled": True}},
        )

        overdue_date = timezone.localdate() - timedelta(days=1)

        records = [
            DataRecord.objects.create(
                table=self.table,
                values={
                    "title": f"Просроченная запись {number}",
                    "quantity": number,
                    field.name: overdue_date.isoformat(),
                },
            )
            for number in range(1, 6)
        ]

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/overdue/?limit=2&offset=2",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 5)
        self.assertEqual(len(response.data["results"]), 2)

        result_ids = [item["id"] for item in response.data["results"]]

        self.assertEqual(
            result_ids,
            [records[2].id, records[1].id],
        )

        for item in response.data["results"]:
            self.assertIn("overdue_fields", item)
            self.assertEqual(len(item["overdue_fields"]), 1)
