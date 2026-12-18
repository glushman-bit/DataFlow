from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile

from dataflow.models import DataField, DataRecord, DataTable
from dataflow.services.files import save_files
from dataflow.tests.conftest import TestsDataRecordViewSet


class TestsDataRecordFileDownload(TestsDataRecordViewSet):
    """Тестирование скачивания документов записей."""

    def test_download_file_authenticated(self):
        """Владелец таблицы может скачать документ своей записи."""

        file_field = DataField.objects.create(
            table=self.table,
            name="documents",
            label="Документы",
            field_type="file",
        )

        file_content = b"%PDF-1.4\nTest document content"
        uploaded_file = SimpleUploadedFile(
            name="report.pdf",
            content=file_content,
            content_type="application/pdf",
        )

        file_paths = save_files([uploaded_file], file_field.name)
        file_path = file_paths[0]

        self.record.values[file_field.name] = file_paths
        self.record.save(update_fields=["values"])

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/{self.record.id}/download-file/",
            {
                "field": file_field.name,
                "path": file_path,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertRegex(
            response["Content-Disposition"],
            r'filename="report.*\.pdf"',
        )

        try:
            downloaded_content = b"".join(response.streaming_content)
        finally:
            default_storage.delete(file_path)

        self.assertEqual(downloaded_content, file_content)

    def test_download_file_not_attached_to_record(self):
        """Нельзя скачать изображение, не привязанное к записи."""

        file_field = DataField.objects.create(
            table=self.table,
            name="files",
            label="Документ",
            field_type="file",
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/{self.record.id}/download-file/",
            {
                "field": file_field.name,
                "path": "files/not_attached.jpg",
            },
        )

        self.assertEqual(response.status_code, 404)

    def test_download_file_from_non_file_field(self):
        """Нельзя скачать документ через поле неподходящего типа."""

        text_field = DataField.objects.create(
            table=self.table,
            name="description",
            label="Описание",
            field_type="text",
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/{self.record.id}/download-file/",
            {
                "field": text_field.name,
                "path": "records/files/description/document.pdf",
            },
        )

        self.assertEqual(response.status_code, 404)

    def test_download_file_from_foreign_table(self):
        """Нельзя скачать документ из другой таблицы."""

        foreign_table = DataTable.objects.create(
            owner=self.user,
            name="Другая таблица",
        )

        file_field = DataField.objects.create(
            table=foreign_table,
            name="documents",
            label="Документы",
            field_type="file",
        )

        foreign_record = DataRecord.objects.create(
            table=foreign_table,
            values={file_field.name: ["records/files/documents/secret.pdf"]},
        )

        response = self.client.get(
            f"/api/tables/{foreign_table.id}/records/{foreign_record.id}/download-file/",
            {
                "field": file_field.name,
                "path": "records/files/documents/secret.pdf",
            },
        )

        self.assertEqual(response.status_code, 404)

    def test_download_file_unauthenticated(self):
        """Неавторизованный пользователь не может скачать документ."""

        file_field = DataField.objects.create(
            table=self.table,
            name="documents",
            label="Документы",
            field_type="file",
        )

        self.client.force_authenticate(user=None)

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/{self.record.id}/download-file/",
            {
                "field": file_field.name,
                "path": "records/files/documents/report.pdf",
            },
        )

        self.assertEqual(response.status_code, 401)