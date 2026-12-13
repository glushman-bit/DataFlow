
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile

from dataflow.models import DataField, DataRecord, DataTable
from dataflow.services.images import save_images
from dataflow.tests.conftest import DataRecordViewSetTests, create_test_image


class DataRecordImageDownloadTests(DataRecordViewSetTests):
    """Тестирование скачивания изображений записей."""

    # def tearDown(self):
    #     super().tearDown()

    def test_download_image_authenticated(self):
        """Владелец таблицы может скачать изображение своей записи."""

        image_field = DataField.objects.create(
            table=self.table,
            name="photos",
            label="Фотографии",
            field_type="image",
        )

        image = create_test_image("JPEG")
        uploaded_file = SimpleUploadedFile(
            name="photo.jpg",
            content=image.getvalue(),
            content_type="image/jpeg",
        )

        image_paths = save_images([uploaded_file], image_field.name)
        image_path = image_paths[0]

        self.record.values[image_field.name] = image_paths
        self.record.save(update_fields=["values"])

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/{self.record.id}/download-image/",
            {
                "field": image_field.name,
                "path": image_path,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertRegex(
            response["Content-Disposition"],
            r'filename="photo.*\.jpg"',
        )

        # try:
        downloaded_content = b"".join(response.streaming_content)
        # finally:
        #     response.close()
        default_storage.delete(image_path)

        self.assertEqual(downloaded_content, image.getvalue())

    def test_download_image_not_attached_to_record(self):
        """Нельзя скачать изображение, не привязанное к записи."""

        image_field = DataField.objects.create(
            table=self.table,
            name="photos",
            label="Фотографии",
            field_type="image",
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/{self.record.id}/download-image/",
            {
                "field": image_field.name,
                "path": "images/not_attached.jpg",
            },
        )

        self.assertEqual(response.status_code, 404)

    def test_download_image_from_foreign_table(self):
        """Нельзя скачать изображение из чужой таблицы."""

        foreign_table = DataTable.objects.create(
            owner=self.user,
            name="Чужая таблица",
        )

        foreign_record = DataRecord.objects.create(
            table=foreign_table,
            values={"photos": ["images/foreign.jpg"]},
        )

        response = self.client.get(
            f"/api/tables/{foreign_table.id}/records/{foreign_record.id}/download-image/",
            {
                "field": "photos",
                "path": "images/foreign.jpg",
            },
        )

        self.assertEqual(response.status_code, 404)

    def test_download_image_from_non_image_field(self):
        """Нельзя скачать файл через поле, которое не является изображением."""

        text_field = DataField.objects.create(
            table=self.table,
            name="description",
            label="Описание",
            field_type="text",
        )

        self.record.values[text_field.name] = ["images/photo.jpg"]
        self.record.save(update_fields=["values"])

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/{self.record.id}/download-image/",
            {
                "field": text_field.name,
                "path": "images/photo.jpg",
            },
        )

        self.assertEqual(response.status_code, 404)

    def test_download_image_unauthenticated(self):
        """Неавторизованный пользователь не может скачать изображение."""

        self.client.logout()

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/{self.record.id}/download-image/",
            {
                "field": "photos",
                "path": "images/photo.jpg",
            },
        )

        self.assertEqual(response.status_code, 401)

    def test_download_image_missing_parameters(self):
        """Запрос без обязательных параметров возвращает 400."""

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/{self.record.id}/download-image/"
        )

        self.assertEqual(response.status_code, 400)