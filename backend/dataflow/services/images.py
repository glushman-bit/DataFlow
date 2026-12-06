from django.core.exceptions import ValidationError
from django.core.files.storage import default_storage
from PIL import Image, UnidentifiedImageError


def save_images(files, field_name):
    """Проверяет и сохраняет изображения, возвращает список путей."""

    image_paths = []

    try:
        for image in files:
            validate_image_file(image)

            file_path = f"records/images/{field_name}/{image.name}"
            saved_path = default_storage.save(file_path, image)
            image_paths.append(saved_path)

    except Exception:
        for path in image_paths:
            default_storage.delete(path)

        raise

    return image_paths


def validate_image(field, value):
    """Проверяет список путей к изображениям."""

    if not isinstance(value, list):
        raise ValidationError("Изображения должны быть представлены списком.")

    if not all(isinstance(path, str) for path in value):
        raise ValidationError("Пути к изображениям должны быть строками.")

    return value


def validate_image_file(image):
    """Проверяет формат, размер и содержимое загружаемого изображения."""

    max_size = 5 * 1024 * 1024

    if image.size > max_size:
        raise ValidationError("Размер изображения не должен превышать 5 МБ.")

    allowed_formats = {
        "JPEG",
        "PNG",
        "WEBP",
    }

    try:
        image_file = Image.open(image)
        image_file.verify()

    except (UnidentifiedImageError, OSError) as error:
        raise ValidationError(
            "Загруженный файл не является корректным изображением."
        ) from error

    if image_file.format not in allowed_formats:
        raise ValidationError("Поддерживаются только форматы JPEG, PNG и WebP.")

    image.seek(0)

    return image
