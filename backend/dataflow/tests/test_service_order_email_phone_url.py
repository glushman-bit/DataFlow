from dataflow.tests.config import TestOrderEmailPhoneUrl


class OrderEmailPhoneUrl(TestOrderEmailPhoneUrl):
    """Тестирование сортировки email, phone и url."""

    def test_order_records_by_email_ascending(self):
        """Проверяет сортировку email по возрастанию."""

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "email"},
        )

        self.assertEqual(response.status_code, 200)

        emails = [
            record["values"]["email"]
            for record in response.data
            if record["values"].get("email") is not None
        ]

        self.assertEqual(
            emails,
            [
                "admin@example.com",
                "info@example.com",
                "user@example.com",
            ],
        )


    def test_order_records_by_email_descending(self):
        """Проверяет сортировку email по убыванию."""

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "-email"},
        )

        self.assertEqual(response.status_code, 200)

        emails = [
            record["values"]["email"]
            for record in response.data
            if record["values"].get("email") is not None
        ]

        self.assertEqual(
            emails,
            [
                "user@example.com",
                "info@example.com",
                "admin@example.com",
            ],
        )


    def test_order_records_by_phone_ascending(self):
        """Проверяет сортировку телефонов по возрастанию."""

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "phone"},
        )

        self.assertEqual(response.status_code, 200)

        phones = [
            record["values"]["phone"]
            for record in response.data
            if record["values"].get("phone") is not None
        ]

        self.assertEqual(
            phones,
            [
                "+79990000001",
                "+79990000002",
                "+79990000003",
            ],
        )


    def test_order_records_by_phone_descending(self):
        """Проверяет сортировку телефонов по убыванию."""

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "-phone"},
        )

        self.assertEqual(response.status_code, 200)

        phones = [
            record["values"]["phone"]
            for record in response.data
            if record["values"].get("phone") is not None
        ]

        self.assertEqual(
            phones,
            [
                "+79990000003",
                "+79990000002",
                "+79990000001",
            ],
        )


    def test_order_records_by_url_ascending(self):
        """Тест сортировки URL по возрастанию."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "url"},
        )

        self.assertEqual(response.status_code, 200)

        urls = [
            record["values"]["url"]
            for record in response.data
            if "url" in record["values"]
        ]

        self.assertEqual(
            urls,
            [
                "https://example.com/a",
                "https://example.com/b",
                "https://example.com/c",
            ],
        )


    def test_order_records_by_url_descending(self):
        """Тест сортировки URL по убыванию."""
        response = self.client.get(
            f"/api/tables/{self.table.id}/records/",
            {"ordering": "-url"},
        )

        self.assertEqual(response.status_code, 200)

        urls = [
            record["values"]["url"]
            for record in response.data
            if "url" in record["values"]
        ]

        self.assertEqual(
            urls,
            [
                "https://example.com/c",
                "https://example.com/b",
                "https://example.com/a",
            ],
        )
