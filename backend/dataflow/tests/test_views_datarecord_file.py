from unittest.mock import patch

from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile

from dataflow.models import DataField, DataRecord
from dataflow.services.files import save_files
from dataflow.tests.conftest import TestsDataRecordViewSet


class TestDataRecordFile(TestsDataRecordViewSet):
    """Тестирование документов."""

    def test_data_record_delete_removes_files(self):
        """Проверяет удаление документов вместе с записью."""

        file_field = DataField.objects.create(
            table=self.table,
            name="files",
            label="Документы",
            field_type="file",
        )

        uploaded_files = [
            SimpleUploadedFile(
                name="first.pdf",
                content=b"First document",
                content_type="application/pdf",
            ),
            SimpleUploadedFile(
                name="second.docx",
                content=b"Second document",
                content_type=(
                    "application/vnd.openxmlformats-officedocument."
                    "wordprocessingml.document"
                ),
            ),
        ]

        file_paths = save_files(uploaded_files, file_field.name)

        self.record.values[file_field.name] = file_paths
        self.record.save(update_fields=["values"])

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.delete(
                f"/api/tables/{self.table.id}/records/{self.record.id}/"
            )

        self.assertEqual(response.status_code, 204)
        self.assertFalse(
            DataRecord.objects.filter(pk=self.record.id).exists()
        )

        for path in file_paths:
            self.assertFalse(default_storage.exists(path))

    def test_files_are_not_deleted_if_record_deletion_fails(self):
        """Не удаляет документы, если удаление записи завершилось ошибкой."""

        file_field = DataField.objects.create(
            table=self.table,
            name="files",
            label="Документы",
            field_type="file",
        )

        uploaded_file = SimpleUploadedFile(
            name="document.pdf",
            content=b"Test document",
            content_type="application/pdf",
        )

        file_paths = save_files([uploaded_file], file_field.name)

        self.record.values[file_field.name] = file_paths
        self.record.save(update_fields=["values"])

        self.client.raise_request_exception = False

        try:
            with (
                patch.object(
                    DataRecord,
                    "delete",
                    side_effect=Exception("Database error"),
                ),
                self.captureOnCommitCallbacks(execute=True),
            ):
                response = self.client.delete(
                    f"/api/tables/{self.table.id}/records/{self.record.id}/"
                )

            self.assertEqual(response.status_code, 500)
            self.assertTrue(
                DataRecord.objects.filter(pk=self.record.id).exists()
            )

            for path in file_paths:
                self.assertTrue(default_storage.exists(path))

        finally:
            for path in file_paths:
                if default_storage.exists(path):
                    default_storage.delete(path)
