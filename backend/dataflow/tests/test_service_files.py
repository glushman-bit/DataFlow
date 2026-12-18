
import pytest
from django.core.exceptions import ValidationError
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile

from dataflow.models import DataField
from dataflow.services.files import (
    ALLOWED_FILE_EXTENSIONS,
    MAX_FILE_SIZE,
    delete_file,
    save_files,
    validate_file,
)
from dataflow.services.records import create_record
from dataflow.tests.conftest import TestsDataRecordViewSet


def create_test_file(name="document.pdf", content=b"Test document"):
    """Создаёт тестовый загруженный документ."""

    return SimpleUploadedFile(
        name=name,
        content=content,
        content_type="application/pdf",
    )


def test_validate_file_accepts_supported_extensions():
    """Принимает поддерживаемые расширения документов."""

    for extension in ALLOWED_FILE_EXTENSIONS:
        uploaded_file = create_test_file(name=f"document{extension}")
        validate_file(uploaded_file)


def test_validate_file_rejects_unsupported_extension():
    """Отклоняет неподдерживаемое расширение."""

    uploaded_file = create_test_file("document.jpg")

    with pytest.raises(ValidationError):
        validate_file(uploaded_file)


def test_validate_file_rejects_large_file():
    """Отклоняет файл размером больше 10 МБ."""

    uploaded_file = create_test_file(
        content=b"0" * (MAX_FILE_SIZE + 1),
    )

    with pytest.raises(ValidationError):
        validate_file(uploaded_file)


def test_save_files_saves_one_file():
    """Сохраняет один документ и возвращает его путь."""

    uploaded_file = create_test_file()

    paths = save_files([uploaded_file], "contracts")

    try:
        assert len(paths) == 1
        assert default_storage.exists(paths[0])
    finally:
        for path in paths:
            default_storage.delete(path)


def test_save_files_saves_multiple_files():
    """Сохраняет несколько документов и возвращает пути."""

    uploaded_files = [
        create_test_file("first.pdf"),
        create_test_file("second.docx"),
    ]

    paths = save_files(uploaded_files, "contracts")

    try:
        assert len(paths) == 2

        for path in paths:
            assert default_storage.exists(path)
    finally:
        for path in paths:
            default_storage.delete(path)


def test_save_files_uses_field_name_directory():
    """Сохраняет документы в директорию соответствующего поля."""

    uploaded_file = create_test_file()

    paths = save_files([uploaded_file], "documents")

    try:
        assert paths[0].startswith("records/files/documents/")
        assert default_storage.exists(paths[0])
    finally:
        default_storage.delete(paths[0])


def test_delete_file_removes_document():
    """Удаляет документ из хранилища."""

    uploaded_file = create_test_file()
    paths = save_files([uploaded_file], "contracts")

    delete_file(paths[0])

    assert not default_storage.exists(paths[0])


def test_delete_file_handles_missing_document():
    """Не вызывает ошибку при удалении отсутствующего документа."""

    delete_file("records/files/contracts/missing.pdf")


def test_save_files_removes_saved_files_on_validation_error():
    """Удаляет уже сохранённые документы, если следующий файл не прошёл проверку."""

    valid_file = create_test_file("valid.pdf")
    invalid_file = create_test_file("invalid.jpg")

    file_path = "records/files/contracts/valid.pdf"

    if default_storage.exists(file_path):
        default_storage.delete(file_path)

    with pytest.raises(ValidationError):
        save_files([valid_file, invalid_file], "contracts")

    assert not default_storage.exists(file_path)


class TestsDataRecordFileCreation(TestsDataRecordViewSet):
    """Тестирование создания записи с файлами."""

    def test_create_record_with_multiple_files(self):
        """Создаёт запись с несколькими документами в одном поле."""

        file_field = DataField.objects.create(
            table=self.table,
            name="documents",
            label="Документы",
            field_type="file",
        )

        uploaded_files = [
            create_test_file("first.pdf"),
            create_test_file("second.docx"),
        ]

        record = create_record(
            user=self.user,
            table=self.table,
            values={
                "title": "Тестовая запись",
                "quantity": 1,
            },
            file_files={
                file_field.name: uploaded_files,
            },
        )

        saved_paths = record.values[file_field.name]

        try:
            assert len(saved_paths) == 2

            for path in saved_paths:
                assert default_storage.exists(path)

            assert saved_paths[0].endswith("first.pdf")
            assert saved_paths[1].endswith("second.docx")
        finally:
            for path in saved_paths:
                if default_storage.exists(path):
                    default_storage.delete(path)

    def test_create_record_without_required_file_raises_validation_error(self):
        """Не создаёт запись без обязательного документа."""

        DataField.objects.create(
            table=self.table,
            name="documents",
            label="Документы",
            field_type="file",
            required=True,
        )

        with pytest.raises(ValidationError):
            create_record(
                user=self.user,
                table=self.table,
                values={
                    "title": "Тестовая запись",
                    "quantity": 1,
                },
            )
