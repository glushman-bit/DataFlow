from dataflow.models import DataRecord
from dataflow.tests.test_views_datarecord import DataRecordViewSetTests


class TestOrderRecords(DataRecordViewSetTests):
    """Класс тестирования фильтрации записей."""

    def test_order_records_by_integer_field(self):
        """Тест сортировки числового поля."""
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 2",
                "quantity": 2,
                "price": "200",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 20",
                "quantity": 20,
                "price": "2000",
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "quantity"},
        )

        self.assertEqual(response.status_code, 200)

        quantities = [
            record["values"]["quantity"]
            for record in response.data
        ]

        self.assertEqual(quantities, [2, 10, 20])

    def test_order_records_by_integer_field_descending(self):
        """Тест сортировки числового поля по убыванию."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "-quantity"},
        )

        self.assertEqual(response.status_code, 200)

        quantities = [
            record["values"]["quantity"]
            for record in response.data
        ]

        self.assertEqual(quantities, [10])

    def test_order_records_by_decimal_field(self):
        """Тест сортировки по десятичному полю."""
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 2",
                "quantity": 2,
                "price": "200",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 20",
                "quantity": 20,
                "price": "1200",
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "price"},
        )

        self.assertEqual(response.status_code, 200)

        prices = [
            (record["values"]["price"])
            for record in response.data
        ]

        self.assertEqual(prices, ["200", "500", "1200"])

    def test_decimal_field_is_returned_as_string(self):
        """Проверка типов значений в ответе API."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
        )

        self.assertEqual(response.status_code, 200)

        price = response.data[0]["values"]["price"]

        self.assertIsInstance(price, str)

    def test_order_records_by_decimal_field_descending(self):
        """Тест проверки сортировки по возрастанию и убыванию Decimal."""
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 2",
                "quantity": 2,
                "price": "200",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 20",
                "quantity": 20,
                "price": "1200",
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "-price"},
        )

        self.assertEqual(response.status_code, 200)

        prices = [
            record["values"]["price"]
            for record in response.data
        ]

        self.assertEqual(prices, ["1200", "500", "200"])

    def test_order_records_by_text_field(self):
        """Тест проверки сортировки текстового поля."""
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Бананы",
                "quantity": 2,
                "price": "200",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Апельсины",
                "quantity": 20,
                "price": "1200",
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "title"},
        )

        self.assertEqual(response.status_code, 200)

        titles = [
            record["values"]["title"]
            for record in response.data
        ]

        self.assertEqual(
            titles,
            ["Апельсины", "Бананы", "Тестовая заявка"],
        )

    def test_order_records_by_text_field_descending(self):
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Бананы",
                "quantity": 2,
                "price": "200",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Апельсины",
                "quantity": 20,
                "price": "1200",
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "-title"},
        )

        self.assertEqual(response.status_code, 200)

        titles = [
            record["values"]["title"]
            for record in response.data
        ]

        self.assertEqual(
            titles,
            ["Тестовая заявка", "Бананы", "Апельсины"],
        )

    def test_order_records_by_unknown_field(self):
        """Проверка обработки некорректного параметра сортировки."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "unknown"},
        )

        self.assertEqual(response.status_code, 400)

    def test_order_records_with_empty_field(self):
        """Проверяет ошибку при пустом имени поля сортировки."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "-"},
        )

        self.assertEqual(response.status_code, 400)