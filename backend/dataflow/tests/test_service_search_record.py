from dataflow.models import DataField, DataRecord, FieldType
from dataflow.tests.conftest import DataRecordViewSetTests


class TestSearchRecords(DataRecordViewSetTests):
    """Класс тестирования поиска записей."""

    def test_search_records_by_text_field(self):
        """Поиск записей по текстовому полю."""
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Ромашка",
                "quantity": 5,
            },
        )

        response = self.client.get(f"/api/tables/{self.table.id}/records/?search=ромашка")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["values"]["title"], "Ромашка")

    def test_search_records_is_case_insensitive(self):
        """Поиск записей при частичном совпадении."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"search": "ТЕСТОВАЯ ЗАЯВКА"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["values"]["title"],
            "Тестовая заявка",
        )

    def test_search_records_without_matches(self):
        """Поиск записей при несовпадении."""
        response = self.client.get(f"/api/tables/{self.table.id}/records/?search=Несуществующая")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 0)

    def test_search_records_by_additional_text_fields(self):
        """Проверяем поиск по дополнительным текстовым полям."""
        text_fields = [
            ("email", "email", "test@example.com"),
            ("phone", "phone", "+79991234567"),
            ("website", "url", "https://example.com"),
        ]

        values = {
            "title": "Дополнительная заявка",
            "quantity": 10,
        }

        for name, field_type, value in text_fields:
            DataField.objects.create(
                table=self.table,
                name=name,
                label=name.capitalize(),
                field_type=field_type,
            )
            values[name] = value

        DataRecord.objects.create(
            table=self.table,
            values=values,
        )

        search_queries = [
            "test@example.com",
            "+79991234567",
            "https://example.com",
        ]

        for query in search_queries:
            with self.subTest(query=query):
                response = self.client.get(
                    f"/api/tables/{self.table.id}/records/",
                    {"search": query},
                )

                self.assertEqual(response.status_code, 200)
                self.assertEqual(len(response.data["results"]), 1)
                self.assertEqual(
                    response.data["results"][0]["values"]["title"],
                    "Дополнительная заявка",
                )

    def test_search_does_not_search_in_numeric_fields(self):
        """Числовые поля не участвуют в поиске."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"search": "10"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 0)

    def test_search_with_empty_query_returns_all_records(self):
        """Пустой запрос возвращает все записи."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"search": ""},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)

    def test_search_without_text_fields(self):
        """Поиск возвращает пустой список, если нет текстовых полей."""

        self.table.fields.update(field_type=FieldType.INTEGER)

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"search": "тест"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 0)
