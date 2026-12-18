from django.contrib.auth import get_user_model
from django.contrib.auth.models import User

from dataflow.models import DataField, DataTable
from dataflow.tests.conftest import TestsDataFieldViewSet


class TestDataFieldTestFieldRecord(TestsDataFieldViewSet):
    """Класс проверки создания полей."""

    def test_data_field_list_authenticated(self):
        """Проверка получения списка полей."""

        response = self.client.get(f"/api/tables/{self.table.id}/fields/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["name"], "title")
        self.assertEqual(response.data[0]["label"], "Название")

    def test_data_field_list_foreign_table(self):
        """Проверка недоступности полей чужой таблицы."""

        another_user = get_user_model().objects.create_user(
            username="another_user",
            password="test_password",
        )

        another_table = DataTable.objects.create(
            owner=another_user,
            name="Чужая таблица",
        )

        DataField.objects.create(
            table=another_table,
            name="price",
            label="Цена",
            field_type="decimal",
        )

        response = self.client.get(f"/api/tables/{another_table.id}/fields/")

        self.assertEqual(response.status_code, 404)

    def test_data_field_create_authenticated(self):
        """Проверка создания нового поля."""

        data = {
            "name": "price",
            "label": "Цена",
            "field_type": "decimal",
            "required": True,
            "order": 2,
        }

        response = self.client.post(
            f"/api/tables/{self.table.id}/fields/",
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["name"], "price")

        self.assertTrue(
            DataField.objects.filter(
                table=self.table,
                name="price",
            ).exists()
        )

    # """
    # - self.client.post() отправляет POST-запрос. format="json" указывает
    # DRF использовать JSON.
    # - assertTrue(...exists()) проверяет, что поле действительно появилось
    # в базе данных, а не просто вернулось в ответе API.
    # """

    def test_data_field_update_authenticated(self):
        """Проверка частичного обновления поля."""

        field = self.table.fields.get(name="title")

        data = {
            "label": "Новое название",
            "required": True,
        }

        response = self.client.patch(
            f"/api/tables/{self.table.id}/fields/{field.id}/",
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["label"], "Новое название")
        self.assertTrue(response.data["required"])

        field.refresh_from_db()

        self.assertEqual(field.label, "Новое название")
        self.assertTrue(field.required)

    # """
    # - self.table.fields.get(...) — получаем поле через обратную связь
    # related_name="fields".
    # - refresh_from_db() — обновляем объект из базы, чтобы проверить именно
    # сохранённые изменения, а не локальное состояние Python-объекта.
    # """

    def test_data_field_delete_authenticated(self):
        """Проверка удаления поля."""

        field = self.table.fields.get(name="title")

        response = self.client.delete(f"/api/tables/{self.table.id}/fields/{field.id}/")

        self.assertEqual(response.status_code, 204)

        self.assertFalse(DataField.objects.filter(pk=field.id).exists())

    # """
    # - API вернул 204 No Content — запрос выполнен успешно, тело ответа отсутствует.
    # - assertFalse(...exists()) — поля действительно больше нет в базе.
    # """

    def test_data_field_create_invalid_settings(self):
        """Проверка отклонения поля с некорректными настройками."""

        data = {
            "name": "event_time",
            "label": "Время события",
            "field_type": "datetime",
            "required": False,
            "order": 2,
            "settings": {
                "min": "2026-11-19T15:00:00+03:00",
                "max": "2026-11-19T10:00:00+03:00",
            },
        }

        response = self.client.post(
            f"/api/tables/{self.table.id}/fields/",
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("settings", response.data)

        self.assertFalse(
            DataField.objects.filter(
                table=self.table,
                name="event_time",
            ).exists()
        )

    def test_data_field_update_invalid_settings(self):
        """Проверка отклонения некорректных настроек при обновлении."""

        field = self.table.fields.get(name="title")

        data = {
            "field_type": "integer",
            "settings": {
                "min": 100,
                "max": 10,
            },
        }

        response = self.client.patch(
            f"/api/tables/{self.table.id}/fields/{field.id}/",
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("settings", response.data)

        field.refresh_from_db()

        self.assertEqual(field.field_type, "text")
        self.assertEqual(field.settings, {})

    def test_data_field_create_invalid_name(self):
        """Проверка отклонения поля с некорректным техническим именем."""

        data = {
            "name": "Client",
            "label": "Клиент",
            "field_type": "text",
            "required": False,
            "order": 2,
        }

        response = self.client.post(
            f"/api/tables/{self.table.id}/fields/",
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("name", response.data)

        self.assertFalse(
            DataField.objects.filter(
                table=self.table,
                name="Client",
            ).exists()
        )

    def test_data_field_create_duplicate_name(self):
        """Проверка запрета повторного технического имени."""

        data = {
            "name": "title",
            "label": "Другое название",
            "field_type": "text",
            "required": False,
            "order": 2,
        }

        response = self.client.post(
            f"/api/tables/{self.table.id}/fields/",
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("name", response.data)

        self.assertEqual(
            DataField.objects.filter(table=self.table).count(),
            1,
        )

    def test_data_field_create_duplicate_label(self):
        """Проверка запрета повторного отображаемого названия."""

        data = {
            "name": "another_title",
            "label": "название",
            "field_type": "text",
            "required": False,
            "order": 2,
        }

        response = self.client.post(
            f"/api/tables/{self.table.id}/fields/",
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("label", response.data)

        self.assertEqual(
            DataField.objects.filter(table=self.table).count(),
            1,
        )

    def test_data_field_update_duplicate_label(self):
        """Проверка запрета повторного отображаемого названия при обновлении."""

        DataField.objects.create(
            table=self.table,
            name="price",
            label="Цена",
            field_type="decimal",
        )

        field = self.table.fields.get(name="title")

        data = {
            "label": "цена",
        }

        response = self.client.patch(
            f"/api/tables/{self.table.id}/fields/{field.id}/",
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("label", response.data)

        field.refresh_from_db()
        self.assertEqual(field.label, "Название")

    def test_data_field_update_duplicate_name(self):
        """Проверка запрета повторного технического имени при обновлении."""

        DataField.objects.create(
            table=self.table,
            name="price",
            label="Цена",
            field_type="decimal",
        )

        field = self.table.fields.get(name="title")

        data = {
            "name": "price",
        }

        response = self.client.patch(
            f"/api/tables/{self.table.id}/fields/{field.id}/",
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("name", response.data)

        field.refresh_from_db()
        self.assertEqual(field.name, "title")

    def test_data_field_update_without_changing_names(self):
        """Проверка обновления поля без изменения его имён."""

        field = self.table.fields.get(name="title")

        data = {
            "required": True,
            "order": 5,
        }

        response = self.client.patch(
            f"/api/tables/{self.table.id}/fields/{field.id}/",
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["name"], "title")
        self.assertEqual(response.data["label"], "Название")
        self.assertTrue(response.data["required"])
        self.assertEqual(response.data["order"], 5)

    def test_data_field_create_label_strips_whitespace(self):
        """Проверка удаления пробелов по краям отображаемого названия."""

        data = {
            "name": "client",
            "label": "  Клиент  ",
            "field_type": "text",
            "required": False,
            "order": 2,
        }

        response = self.client.post(
            f"/api/tables/{self.table.id}/fields/",
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["label"], "Клиент")

        self.assertTrue(
            DataField.objects.filter(
                table=self.table,
                name="client",
                label="Клиент",
            ).exists()
        )

    def test_reorder_fields(self):
        """Проверяет изменение порядка полей таблицы."""
        field_1 = DataField.objects.create(
            table=self.table,
            name="field_1",
            label="Поле 1",
            order=0,
        )
        field_2 = DataField.objects.create(
            table=self.table,
            name="field_2",
            label="Поле 2",
            order=1,
        )
        field_3 = DataField.objects.create(
            table=self.table,
            name="field_3",
            label="Поле 3",
            order=2,
        )

        response = self.client.post(
            f"/api/tables/{self.table.id}/fields/reorder/",
            {"field_ids": [field_3.id, field_1.id, field_2.id, self.table.fields.get(name="title").id]},
            format="json",
        )

        assert response.status_code == 200

        fields = list(self.table.fields.order_by("order"))
        assert [field.id for field in fields] == [
            field_3.id,
            field_1.id,
            field_2.id,
            self.table.fields.get(name="title").id
        ]
        assert [field.order for field in fields] == [0, 1, 2, 3]

    def test_reorder_fields_rejects_incomplete_field_ids(self):
        """Проверяет отказ при передаче неполного списка полей."""

        field_1 = DataField.objects.create(
            table=self.table,
            name="field_1",
            label="Поле 1",
            order=0,
        )
        field_2 = DataField.objects.create(
            table=self.table,
            name="field_2",
            label="Поле 2",
            order=1,
        )

        fields_before = list(
            self.table.fields.order_by("order").values_list("id", "order")
        )

        response = self.client.post(
            f"/api/tables/{self.table.id}/fields/reorder/",
            {"field_ids": [field_2.id, field_1.id]},
            format="json",
        )

        assert response.status_code == 400

        fields_after = list(
            self.table.fields.order_by("order").values_list("id", "order")
        )

        assert fields_after == fields_before

    def test_reorder_fields_rejects_foreign_field_id(self):
        """Проверяет отказ при передаче ID поля из чужой таблицы."""

        field_1 = DataField.objects.create(
            table=self.table,
            name="field_1",
            label="Поле 1",
            order=0,
        )
        field_2 = DataField.objects.create(
            table=self.table,
            name="field_2",
            label="Поле 2",
            order=1,
        )

        another_table = DataTable.objects.create(
            owner=self.user,
            name="Другая таблица",
        )
        foreign_field = DataField.objects.create(
            table=another_table,
            name="foreign_field",
            label="Чужое поле",
            order=0,
        )

        fields_before = list(
            self.table.fields.order_by("order").values_list("id", "order")
        )

        response = self.client.post(
            f"/api/tables/{self.table.id}/fields/reorder/",
            {"field_ids": [field_1.id, field_2.id, foreign_field.id]},
            format="json",
        )

        assert response.status_code == 400

        fields_after = list(
            self.table.fields.order_by("order").values_list("id", "order")
        )

        assert fields_after == fields_before

    def test_reorder_fields_rejects_foreign_table(self):
        """Проверяет запрет изменения порядка полей чужой таблицы."""

        another_user = User.objects.create_user(
            username="another_user",
            password="test_password",
        )
        another_table = DataTable.objects.create(
            owner=another_user,
            name="Чужая таблица",
        )
        field_1 = DataField.objects.create(
            table=another_table,
            name="field_1",
            label="Поле 1",
            order=0,
        )
        field_2 = DataField.objects.create(
            table=another_table,
            name="field_2",
            label="Поле 2",
            order=1,
        )

        fields_before = list(
            another_table.fields.order_by("order").values_list("id", "order")
        )

        response = self.client.post(
            f"/api/tables/{another_table.id}/fields/reorder/",
            {"field_ids": [field_2.id, field_1.id]},
            format="json",
        )

        assert response.status_code == 404

        fields_after = list(
            another_table.fields.order_by("order").values_list("id", "order")
        )

        assert fields_after == fields_before
