from dataflow.models import DataRecord
from dataflow.tests.conftest import DataRecordViewSetTests


class TestFilterTxtIntDec(DataRecordViewSetTests):
    """Тестирование фильтрации текста, числовых и десятичных значений."""

    def test_filter_records_by_integer_field_equal(self):
        """Тест фильтрации числовых значений."""
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Другая заявка",
                "quantity": 20,
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[quantity__eq]": "10"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["values"]["quantity"], 10)

    def test_filter_records_by_integer_field_invalid_value(self):
        """Тест на некорректное значение целочисленного фильтра."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[quantity__eq]": "abc"},
        )

        self.assertEqual(response.status_code, 400)

    def test_filter_records_by_integer_field_greater_than(self):
        """Тест фильтр gt должен возвращать только записи, у которых значение поля строго больше указанного."""
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Другая заявка",
                "quantity": 20,
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[quantity__gt]": "10"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["values"]["quantity"], 20)

    def test_filter_records_by_integer_field_greater_than_or_equal(self):
        """Тест фильтр gte должен возвращать только записи, у которых значение поля больше или равно указанного."""
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Другая заявка",
                "quantity": 20,
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[quantity__gte]": "10"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 2)

    def test_filter_records_by_integer_field_less_than(self):
        """Тест фильтр lt должен возвращать только записи, у которых значение поля строго меньше указанного."""
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Другая заявка",
                "quantity": 5,
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[quantity__lt]": "10"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["values"]["quantity"], 5)

    def test_filter_records_by_integer_field_less_than_or_equal(self):
        """Тест фильтр lte должен возвращать только записи, у которых значение поля меньше или равно указанного."""
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Другая заявка",
                "quantity": 5,
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[quantity__lte]": "10"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 2)

    def test_filter_records_by_multiple_conditions(self):
        """Тест несколько фильтров одновременно применяются через AND."""
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Большая заявка",
                "quantity": 20,
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {
                "filter[quantity__gte]": "10",
                "filter[quantity__lte]": "15",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["values"]["quantity"], 10)

    def test_filter_records_by_different_fields(self):
        """Тест фильтрация по различным полям."""
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Подходящая заявка",
                "quantity": 20,
                "price": 500,
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {
                "filter[quantity__gte]": "10",
                "filter[price__gt]": "100",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 2)
        self.assertEqual(
            response.data["results"][0]["values"]["title"],
            "Подходящая заявка",
        )

    def test_filter_records_by_decimal_field_invalid_value(self):
        """Проверяем некорректное десятичное значение."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[price__gt]": "abc"},
        )

        self.assertEqual(response.status_code, 400)

    def test_filter_records_by_decimal_field_greater_than(self):
        """Тест числового сравнения Decimal."""
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 1500",
                "quantity": 10,
                "price": "1500",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 2000",
                "quantity": 10,
                "price": "2000",
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[price__gt]": "1000"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 2)

    def test_filter_records_by_decimal_field_greater_than_with_different_digit_lengths(self):
        """Проверка значения меньше 1000."""
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 900",
                "quantity": 10,
                "price": "900",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 1200",
                "quantity": 10,
                "price": "1200",
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[price__gt]": "1000"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["values"]["title"], "Заявка 1200")

    def test_filter_records_by_decimal_field_greater_than_or_equal(self):
        """Тест работы оператора gte."""
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 900",
                "quantity": 10,
                "price": "900",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 1000",
                "quantity": 10,
                "price": "1000",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 1200",
                "quantity": 10,
                "price": "1200",
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[price__gte]": "1000"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 2)

    def test_filter_records_by_decimal_field_less_than(self):
        """Тест работы оператора lt."""
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 900",
                "quantity": 10,
                "price": "900",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 1200",
                "quantity": 10,
                "price": "1200",
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[price__lt]": "1000"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 2)

    def test_filter_records_by_decimal_field_less_than_or_equal(self):
        """Тест работы оператора lte."""
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 900",
                "quantity": 10,
                "price": "900",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 1000",
                "quantity": 10,
                "price": "1000",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 1200",
                "quantity": 10,
                "price": "1200",
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[price__lte]": "1000"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 3)

    def test_filter_records_by_decimal_field_equal(self):
        """Тест работы оператора eq."""
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 900",
                "quantity": 10,
                "price": "900",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка 1000",
                "quantity": 10,
                "price": "1000",
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[price__eq]": "1000"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["values"]["price"], "1000")

    def test_filter_records_by_text_field_contains(self):
        """Тест фильтрации текста без учета регистра."""
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка на поставку",
                "quantity": 10,
                "price": "500",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Договор с клиентом",
                "quantity": 5,
                "price": "300",
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[title__contains]": "ПОСТАВКУ"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["values"]["title"],
            "Заявка на поставку",
        )

    def test_filter_records_by_text_and_decimal_fields(self):
        """Тест несколько фильтров одновременно, один числовой, другой текстовый."""
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка на поставку",
                "quantity": 10,
                "price": "1500",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Заявка на поставку",
                "quantity": 10,
                "price": "500",
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {
                "filter[title__contains]": "поставку",
                "filter[price__gt]": "1000",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["values"]["price"],
            "1500",
        )

    def test_filter_records_by_unknown_field(self):
        """Тест несуществующее поле."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[unknown__eq]": "100"},
        )

        self.assertEqual(response.status_code, 400)

    def test_filter_records_by_unknown_operator(self):
        """Неизвестный оператор фильтрации."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[price__between]": "1000"},
        )

        self.assertEqual(response.status_code, 400)

    def test_filter_records_with_invalid_filter_format(self):
        """Неверный формат параметра фильтрации."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[price]": "1000"},
        )

        self.assertEqual(response.status_code, 400)

    def test_filter_text_field_with_unsupported_operator(self):
        """Тест применение числового оператора к текстовому полю."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[title__gt]": "Тестовая заявка"},
        )

        self.assertEqual(response.status_code, 400)

    def test_search_and_filter_records_together(self):
        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Поставка оборудования",
                "quantity": 5,
                "price": "1500",
            },
        )

        DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Поставка материалов",
                "quantity": 3,
                "price": "500",
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {
                "search": "поставка",
                "filter[price__gt]": "1000",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["values"]["title"],
            "Поставка оборудования",
        )

    def test_contains_operator_on_numeric_field(self):
        """Оператор contains не поддерживается для числовых полей."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[quantity__contains]": "10"},
        )

        self.assertEqual(response.status_code, 400)

    def test_filter_records_with_empty_value(self):
        """Пустое значение фильтра не должно приводить к ошибке."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"filter[title__contains]": ""},
        )

        self.assertEqual(response.status_code, 200)
