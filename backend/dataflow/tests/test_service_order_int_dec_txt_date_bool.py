from dataflow.models import DataRecord
from dataflow.tests.config import TestOrderIntDecTxtDateBool


class TestIntDecTxtDateBool(TestOrderIntDecTxtDateBool):
    """Тестирование сортировки integer, decimal, text, date, datetime, boolean."""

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


    def test_order_records_by_date_ascending(self):
        """Тест сортировки по дате по возрастанию."""

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 2",
                "quantity": 2,
                "price": "200",
                "created_date": "2026-01-15",
                "created_at": "2026-01-15T12:00:00",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 3",
                "quantity": 20,
                "price": "1200",
                "created_date": "2026-01-20",
                "created_at": "2026-01-20T14:00:00",
            },
        )

        # Дата исходной записи — 10 января
        self.record.values["created_date"] = "2026-01-10"
        self.record.save(update_fields=["values"])

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "created_date"},
        )

        self.assertEqual(response.status_code, 200)

        dates = [
            record["values"]["created_date"]
            for record in response.data
        ]

        self.assertEqual(
            dates,
            ["2026-01-10", "2026-01-15", "2026-01-20"],
        )


    def test_order_records_by_date_descending(self):
        """Тест сортировки по дате по убыванию."""

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 2",
                "quantity": 2,
                "price": "200",
                "created_date": "2026-01-15",
                "created_at": "2026-01-15T12:00:00",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 3",
                "quantity": 20,
                "price": "1200",
                "created_date": "2026-01-20",
                "created_at": "2026-01-20T14:00:00",
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "-created_date"},
        )

        print(response.data)

        self.assertEqual(response.status_code, 200)

        dates = [
            record["values"]["created_date"]
            for record in response.data
        ]

        self.assertEqual(
            dates,
            ["2026-01-20", "2026-01-15", "2026-01-10"],
        )


    def test_order_records_by_datetime_ascending(self):
        """Тест сортировки записей по дате и времени по возрастанию."""

        self.record.values["created_at"] = "2026-01-10T10:00:00"
        self.record.save(update_fields=["values"])

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 2",
                "quantity": 2,
                "created_at": "2026-01-15T12:00:00",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 3",
                "quantity": 20,
                "created_at": "2026-01-20T14:00:00",
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "created_at"},
        )

        self.assertEqual(response.status_code, 200)

        dates = [
            record["values"]["created_at"]
            for record in response.data
        ]

        self.assertEqual(
            dates,
            [
                "2026-01-10T10:00:00",
                "2026-01-15T12:00:00",
                "2026-01-20T14:00:00",
            ],
        )


    def test_order_records_by_datetime_descending(self):
        """Тест сортировки записей по дате и времени по убыванию."""

        self.record.values["created_at"] = "2026-01-10T10:00:00"
        self.record.save(update_fields=["values"])

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 2",
                "quantity": 2,
                "created_at": "2026-01-15T12:00:00",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 3",
                "quantity": 20,
                "created_at": "2026-01-20T14:00:00",
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "-created_at"},
        )

        self.assertEqual(response.status_code, 200)

        dates = [
            record["values"]["created_at"]
            for record in response.data
        ]

        self.assertEqual(
            dates,
            [
                "2026-01-20T14:00:00",
                "2026-01-15T12:00:00",
                "2026-01-10T10:00:00",
            ],
        )


    def test_order_records_by_boolean_ascending(self):
        """Проверяет сортировку BOOLEAN по возрастанию."""

        DataRecord.objects.create(
            table=self.table,
            values={"title": "Заявка 1", "is_completed": True},
        )
        DataRecord.objects.create(
            table=self.table,
            values={"title": "Заявка 2", "is_completed": False},
        )
        DataRecord.objects.create(
            table=self.table,
            values={"title": "Заявка 3", "is_completed": True},
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "is_completed"},
        )

        print(response.data)

        self.assertEqual(response.status_code, 200)

        completed_values = [
            record["values"]["is_completed"]
            for record in response.data
            if "is_completed" in record["values"]
        ]

        self.assertEqual(completed_values, [False, True, True])


    def test_order_records_by_boolean_descending(self):
        """Проверяет сортировку BOOLEAN по возрастанию."""

        DataRecord.objects.create(
            table=self.table,
            values={"title": "Заявка 1", "is_completed": True},
        )
        DataRecord.objects.create(
            table=self.table,
            values={"title": "Заявка 2", "is_completed": False},
        )
        DataRecord.objects.create(
            table=self.table,
            values={"title": "Заявка 3", "is_completed": True},
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "-is_completed"},
        )

        print(response.data)

        self.assertEqual(response.status_code, 200)

        completed_values = [
            record["values"]["is_completed"]
            for record in response.data
            if "is_completed" in record["values"]
        ]

        self.assertEqual(completed_values, [True, True, False])


    def test_order_records_by_integer_ascending_nulls_last(self):
        """Проверяет, что пустые значения идут в конце при сортировке по возрастанию."""

        DataRecord.objects.create(
            table=self.table,
            values={"title": "Заявка 1", "quantity": 20},
        )
        DataRecord.objects.create(
            table=self.table,
            values={"title": "Заявка 2", "quantity": None},
        )
        DataRecord.objects.create(
            table=self.table,
            values={"title": "Заявка 3"},
        )
        DataRecord.objects.create(
            table=self.table,
            values={"title": "Заявка 4", "quantity": 10},
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "quantity"},
        )

        expected_titles = {
            "Заявка 1",
            "Заявка 2",
            "Заявка 3",
            "Заявка 4",
        }

        test_records = [
            record for record in response.data
            if record["values"].get("title") in expected_titles
        ]

        titles = [record["values"]["title"] for record in test_records]

        self.assertEqual(titles[:2], ["Заявка 4", "Заявка 1"])
        self.assertCountEqual(titles[2:], ["Заявка 2", "Заявка 3"])


    def test_order_records_by_integer_descending_nulls_last(self):
        """Проверяет, что пустые значения идут в конце при сортировке по возрастанию."""

        DataRecord.objects.create(
            table=self.table,
            values={"title": "Заявка 1", "quantity": 20},
        )
        DataRecord.objects.create(
            table=self.table,
            values={"title": "Заявка 2", "quantity": None},
        )
        DataRecord.objects.create(
            table=self.table,
            values={"title": "Заявка 3"},
        )
        DataRecord.objects.create(
            table=self.table,
            values={"title": "Заявка 4", "quantity": 10},
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "-quantity"},
        )

        expected_titles = {
            "Заявка 1",
            "Заявка 2",
            "Заявка 3",
            "Заявка 4",
        }

        test_records = [
            record for record in response.data
            if record["values"].get("title") in expected_titles
        ]

        titles = [record["values"]["title"] for record in test_records]

        self.assertEqual(titles[:2], ["Заявка 1", "Заявка 4"])
        self.assertCountEqual(titles[2:], ["Заявка 2", "Заявка 3"])


    def test_order_records_by_decimal_ascending_nulls_last(self):
        """Проверяет, что пустые значения Decimal находятся в конце."""

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Проверка 1",
                "price": "1200.50",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Проверка 2",
                "price": None,
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Проверка 3",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Проверка 4",
                "price": "200.50",
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "price"},
        )

        self.assertEqual(response.status_code, 200)

        expected_titles = {
            "Проверка 1",
            "Проверка 2",
            "Проверка 3",
            "Проверка 4",
        }

        test_records = [
            record for record in response.data
            if record["values"].get("title") in expected_titles
        ]

        titles = [
            record["values"]["title"]
            for record in test_records
        ]

        self.assertEqual(titles[:2], ["Проверка 4", "Проверка 1"])
        self.assertCountEqual(titles[2:], ["Проверка 2", "Проверка 3"])


    def test_order_records_by_decimal_descending_nulls_last(self):
        """Проверяет, что пустые значения Decimal находятся в конце."""

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Проверка 1",
                "price": "1200.50",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Проверка 2",
                "price": None,
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Проверка 3",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Проверка 4",
                "price": "200.50",
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "-price"},
        )

        self.assertEqual(response.status_code, 200)

        expected_titles = {
            "Проверка 1",
            "Проверка 2",
            "Проверка 3",
            "Проверка 4",
        }

        test_records = [
            record for record in response.data
            if record["values"].get("title") in expected_titles
        ]

        titles = [
            record["values"]["title"]
            for record in test_records
        ]

        self.assertEqual(titles[:2], ["Проверка 1", "Проверка 4"])
        self.assertCountEqual(titles[2:], ["Проверка 2", "Проверка 3"])


    def test_order_records_by_text_ascending_nulls_last(self):
        """Проверяет, что пустые текстовые значения находятся в конце."""

        DataRecord.objects.create(
            table=self.table,
            values={"title": "Проверка 1"},
        )

        DataRecord.objects.create(
            table=self.table,
            values={"title": None},
        )

        DataRecord.objects.create(
            table=self.table,
            values={},
        )

        DataRecord.objects.create(
            table=self.table,
            values={"title": "Проверка 4"},
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "title"},
        )

        self.assertEqual(response.status_code, 200)

        expected_titles = {
            "Проверка 1",
            "Проверка 4",
        }

        test_records = [
            record for record in response.data
            if record["values"].get("title") in expected_titles
        ]

        titles = [
            record["values"]["title"]
            for record in test_records
        ]

        self.assertEqual(titles, ["Проверка 1", "Проверка 4"])

        empty_records = [
            record for record in response.data
            if record["values"].get("title") is None
        ]

        self.assertEqual(len(empty_records), 2)
        self.assertTrue(
            all(
                record["values"].get("title") is None
                for record in response.data[-2:]
            )
        )


    def test_order_records_by_text_descending_nulls_last(self):
        """Проверяет сортировку текста по убыванию с пустыми значениями в конце."""

        DataRecord.objects.create(
            table=self.table,
            values={"title": "Проверка 1"},
        )
        DataRecord.objects.create(
            table=self.table,
            values={"title": None},
        )
        DataRecord.objects.create(
            table=self.table,
            values={},
        )
        DataRecord.objects.create(
            table=self.table,
            values={"title": "Проверка 4"},
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "-title"},
        )
        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            [
                record["values"]["title"]
                for record in response.data
                if record["values"].get("title") in {
                "Проверка 1",
                "Проверка 4",
            }
            ],
            ["Проверка 4", "Проверка 1"],
        )

        self.assertTrue(
            all(
                record["values"].get("title") is None
                for record in response.data[-2:]
            )
        )


    def test_order_records_by_date_ascending_nulls_last(self):
        """Проверяет сортировку дат по возрастанию с пустыми значениями в конце."""

        DataRecord.objects.create(
            table=self.table,
            values={"created_date": "2026-03-15"},
        )
        DataRecord.objects.create(
            table=self.table,
            values={"created_date": None},
        )
        DataRecord.objects.create(
            table=self.table,
            values={},
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "created_date"},
        )
        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            [
                record["values"]["created_date"]
                for record in response.data
                if record["values"].get("created_date") is not None
            ],
            ["2026-01-10", "2026-03-15"],
        )

        self.assertTrue(
            all(
                record["values"].get("created_date") is None
                for record in response.data[-2:]
            )
        )


    def test_order_records_by_date_descending_nulls_last(self):
        """Проверяет сортировку дат по убыванию с пустыми значениями в конце."""

        DataRecord.objects.create(
            table=self.table,
            values={"created_date": "2026-03-15"},
        )
        DataRecord.objects.create(
            table=self.table,
            values={"created_date": None},
        )
        DataRecord.objects.create(
            table=self.table,
            values={},
        )
        # DataRecord.objects.create(
        #     table=self.table,
        #     values={"created_date": "2026-01-10"},
        # )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "-created_date"},
        )
        self.assertEqual(response.status_code, 200)

        dates = [
            record["values"]["created_date"]
            for record in response.data
            if record["values"].get("created_date") is not None
        ]

        self.assertEqual(dates, ["2026-03-15", "2026-01-10"])

        self.assertTrue(
            all(
                record["values"].get("created_date") is None
                for record in response.data[-2:]
            )
        )


    def test_order_records_by_datetime_descending_nulls_last(self):
        """Проверяет сортировку даты и времени по убыванию с пустыми значениями в конце."""

        DataRecord.objects.create(
            table=self.table,
            values={"created_at": "2026-03-15T14:30:00"},
        )
        DataRecord.objects.create(
            table=self.table,
            values={"created_at": None},
        )
        DataRecord.objects.create(
            table=self.table,
            values={},
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "-created_at"},
        )
        self.assertEqual(response.status_code, 200)

        datetimes = [
            record["values"]["created_at"]
            for record in response.data
            if record["values"].get("created_at") is not None
        ]

        self.assertEqual(
            datetimes,
            [
                "2026-03-15T14:30:00",
                "2026-01-10T10:00:00",
            ],
        )

        self.assertTrue(
            all(
                record["values"].get("created_at") is None
                for record in response.data[-2:]
            )
        )


    def test_order_records_by_boolean_ascending_nulls_last(self):
        """Проверяет сортировку логических значений по возрастанию с пустыми в конце."""

        DataRecord.objects.create(
            table=self.table,
            values={"is_completed": True},
        )
        DataRecord.objects.create(
            table=self.table,
            values={"is_completed": None},
        )
        DataRecord.objects.create(
            table=self.table,
            values={},
        )
        DataRecord.objects.create(
            table=self.table,
            values={"is_completed": False},
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "is_completed"},
        )

        print(response.data)

        self.assertEqual(response.status_code, 200)

        boolean_values = [
            record["values"]["is_completed"]
            for record in response.data
            if record["values"].get("is_completed") is not None
        ]

        self.assertEqual(boolean_values, [False, True])

        self.assertTrue(
            all(
                record["values"].get("is_completed") is None
                for record in response.data[-2:]
            )
        )


    def test_order_records_by_boolean_descending_nulls_last(self):
        """Проверяет сортировку логических значений по возрастанию с пустыми в конце."""

        DataRecord.objects.create(
            table=self.table,
            values={"is_completed": True},
        )
        DataRecord.objects.create(
            table=self.table,
            values={"is_completed": None},
        )
        DataRecord.objects.create(
            table=self.table,
            values={},
        )
        DataRecord.objects.create(
            table=self.table,
            values={"is_completed": False},
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "-is_completed"},
        )

        print(response.data)

        self.assertEqual(response.status_code, 200)

        boolean_values = [
            record["values"]["is_completed"]
            for record in response.data
            if record["values"].get("is_completed") is not None
        ]

        self.assertEqual(boolean_values, [True, False,])

        self.assertTrue(
            all(
                record["values"].get("is_completed") is None
                for record in response.data[-2:]
            )
        )