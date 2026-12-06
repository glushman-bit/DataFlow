from django.core.exceptions import ValidationError
from django.core.files.storage import default_storage


def save_images(files, field_name):
    """Сохраняет изображения и возвращает список путей к ним."""

    image_paths = []

    for image in files:
        file_path = f"records/images/{field_name}/{image.name}"
        saved_path = default_storage.save(file_path, image)
        image_paths.append(saved_path)

    return image_paths


def validate_image(field, value):
    """Проверяет список путей к изображениям."""

    if not isinstance(value, list):
        raise ValidationError("Изображения должны быть представлены списком.")

    if not all(isinstance(path, str) for path in value):
        raise ValidationError("Пути к изображениям должны быть строками.")

    return value
