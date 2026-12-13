from io import BytesIO

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from PIL import Image, UnidentifiedImageError


def save_images(files, field_name):
    """Проверяет и сохраняет изображения, возвращает список путей."""

    image_paths = []
    saved_files = []

    try:
        for image in files:
            validate_image_file(image)

            file_path = f"records/images/{field_name}/{image.name}"
            saved_path = default_storage.save(file_path, image)

            image_paths.append(saved_path)
            saved_files.append(saved_path)

            thumbnail_path = create_thumbnail(image, saved_path)
            saved_files.append(thumbnail_path)

    except Exception:
        for path in saved_files:
            if default_storage.exists(path):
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


def create_thumbnail(image, original_path):
    """Создаёт миниатюру изображения в формате WebP."""

    image.seek(0)

    with Image.open(image) as source:
        source.thumbnail((200, 200))

        directory, filename = original_path.rsplit("/", 1)
        field_directory = directory.rsplit("/", 1)[-1]
        file_name = filename.rsplit(".", 1)[0]

        thumbnail_path = (
            f"records/thumbnails/{field_directory}/{file_name}.webp"
        )

        thumbnail = BytesIO()
        source.convert("RGBA").save(
            thumbnail,
            format="WEBP",
            quality=80,
        )

        thumbnail.seek(0)

        return default_storage.save(
            thumbnail_path,
            ContentFile(thumbnail.getvalue()),
        )


def get_thumbnail_path(original_path):
    """Возвращает путь к миниатюре по пути оригинального изображения."""

    directory, filename = original_path.rsplit("/", 1)
    field_directory = directory.rsplit("/", 1)[-1]
    file_name = filename.rsplit(".", 1)[0]

    return f"records/thumbnails/{field_directory}/{file_name}.webp"


def delete_image_and_thumbnail(original_path):
    """Удаляет оригинальное изображение и его миниатюру."""

    thumbnail_path = get_thumbnail_path(original_path)

    default_storage.delete(original_path)
    default_storage.delete(thumbnail_path)
