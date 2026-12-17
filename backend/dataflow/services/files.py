from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.files.storage import default_storage

ALLOWED_FILE_EXTENSIONS = {
    ".pfd",
    ".doc",
    ".docx",
    ".xls",
    ".xlsx",
    ".ppt",
    ".pptx",
    ".txt",
    ".csv",
    ".odt",
    ".ods",
    ".odp",
}

MAX_FILE_SIZE = 10 * 1024 * 1024

def validate_file(file):
    """Проверяет расширение и размер загружаемого документа."""
    extension = Path(file.name).suffix.lower()

    if extension not in ALLOWED_FILE_EXTENSIONS:
        raise ValidationError("Неподдерживаемый формат файла.")

    if file.size > MAX_FILE_SIZE:
        raise ValidationError("Размер файла не должен превышать 10 МБ.")

    return file


def save_files(files, field_name):
    """Сохраняет несколько документов и возвращает список путей."""
    saved_paths = []

    try:
        for file in files:
            validate_file(file)

            file_path = (
                f"records/files/{field_name}/{Path(field_name).name}"
            )

            saved_path = default_storage.save(file_path, file)
            saved_paths.append(saved_path)

    except Exception:
        for path in saved_paths:
            if default_storage.exists(path):
                default_storage.delete(path)

        raise


def delete_file(file_path):
    """Удаляет документ из хранилища."""
    if default_storage.exists(file_path):
        default_storage.delete(file_path)
