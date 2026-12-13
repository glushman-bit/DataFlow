from io import BytesIO

import pytest
from django.core.exceptions import ValidationError
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from dataflow.models import DataField
from dataflow.services.images import create_thumbnail, save_images, validate_image, validate_image_file
from dataflow.services.records import create_record
from dataflow.tests.conftest import create_test_image


def test_validate_image_accepts_list_of_paths():
    """Принимает список путей к изображениям."""

    paths = [
        "records/images/photos/image1.jpg",
        "records/images/photos/image2.png",
    ]

    assert validate_image(None, paths) == paths


def test_validate_image_rejects_non_list():
    """Отклоняет значение, которое не является списком."""

    with pytest.raises(ValidationError):
        validate_image(None, "records/images/photos/image1.jpg")


def test_validate_image_rejects_non_string_paths():
    """Отклоняет список с элементами, не являющимися строками."""

    with pytest.raises(ValidationError):
        validate_image(None, ["image1.jpg", 123])


@pytest.mark.django_db
def test_save_images_saves_multiple_files():
    """Сохраняет несколько изображений и возвращает пути."""

    image = create_test_image("JPEG")

    uploaded_file = [
        SimpleUploadedFile(
            name="image1.jpg",
            content=image.getvalue(),
            content_type="image/jpeg"),
        SimpleUploadedFile(
            name="image2.png",
            content=image.getvalue(),
            content_type="image/png"),
    ]

    paths = save_images(uploaded_file, "photos")

    assert len(paths) == 2

    for path in paths:
        assert default_storage.exists(path)
        default_storage.delete(path)


@pytest.mark.django_db
def test_save_images_uses_field_name_directory():
    """Сохраняет изображения в директорию соответствующего поля."""

    image = create_test_image("JPEG")

    uploaded_file = SimpleUploadedFile(
        name="photo.jpg",
        content=image.getvalue(),
        content_type="image/jpeg",
    )

    paths = save_images([uploaded_file], "documents")

    assert paths[0].startswith("records/images/documents/")

    default_storage.delete(paths[0])


@pytest.mark.django_db
def test_create_record_with_multiple_images(data_table):
    """Создаёт запись с несколькими изображениями."""

    image = create_test_image("png")

    files = {
        "photos": [
            SimpleUploadedFile(
                name="image1.jpg",
                content=image.getvalue(),
                content_type="image/jpeg",
            ),
            SimpleUploadedFile(
                name="image2.jpg",
                content=image.getvalue(),
                content_type="image/jpeg",
            ),
        ]
    }

    image_field = DataField.objects.create(
        table=data_table,
        name="photos",
        label="Фотографии",
        field_type="image",
    )

    record = create_record(
        user=data_table.owner,
        table=data_table,
        values={
            "title": "Тестовая запись",
            "quantity": 10,
        },
        image_files=files,
    )

    image_paths = record.values[image_field.name]

    assert len(image_paths) == 2

    for path in image_paths:
        assert default_storage.exists(path)
        default_storage.delete(path)


def test_validate_image_file_accepts_jpeg():
    """Принимает корректное JPEG-изображение."""

    image = create_test_image()

    uploaded_file = SimpleUploadedFile(
        "photo.jpg",
        image.read(),
        content_type="image/jpeg",
    )

    validate_image_file(uploaded_file)

    assert uploaded_file.size > 0


@pytest.mark.parametrize(
    ("image_format", "filename", "content_type"),
    [
        ("JPEG", "photo.jpg", "image/jpeg"),
        ("PNG", "photo.png", "image/png"),
        ("WEBP", "photo.webp", "image/webp"),
    ],
)
def test_validate_image_file_accepts_supported_formats(
    image_format,
    filename,
    content_type,
):
    """Принимает поддерживаемые форматы изображений."""

    image = create_test_image(format=image_format)

    uploaded_file = SimpleUploadedFile(
        filename,
        image.read(),
        content_type=content_type,
    )

    validate_image_file(uploaded_file)


@pytest.mark.parametrize(
    ("filename", "content_type", "content"),
    [
        ("document.pdf", "application/pdf", b"fake pdf content"),
        ("photo.gif", "image/gif", create_test_image("GIF").getvalue()),
    ],
)
def test_validate_image_file_rejects_unsupported_formats(filename, content_type, content):
    """Отклоняет неподдерживаемые форматы."""

    uploaded_file = SimpleUploadedFile(
        filename,
        content,
        content_type=content_type,
    )

    with pytest.raises(ValidationError):
        validate_image_file(uploaded_file)


def test_validate_image_file_rejects_large_file():
    """Отклоняет изображения размером больше 5 МБ."""

    image = create_test_image()

    image_content = image.read()
    image_content += b"0" * (5 * 1024 * 1024)

    uploaded_file = SimpleUploadedFile(
        "photo.jpg",
        image_content,
        content_type="image/jpeg",
    )

    with pytest.raises(ValidationError):
        validate_image_file(uploaded_file)


def test_validate_image_file_rejects_fake_image():
    """Отклоняет файл, который не является изображением."""

    uploaded_file = SimpleUploadedFile(
        "photo.jpg",
        b"This is not an image",
        content_type="image/jpeg",
    )

    with pytest.raises(ValidationError):
        validate_image_file(uploaded_file)


def test_save_images_removes_saved_files_on_validation_error():
    """Удаляет уже сохранённые файлы, если следующий файл не прошёл проверку."""

    valid_image = create_test_image("JPEG")

    valid_file = SimpleUploadedFile(
        name="valid.jpg",
        content=valid_image.getvalue(),
        content_type="image/jpeg",
    )

    invalid_file = SimpleUploadedFile(
        name="invalid.jpg",
        content=b"not an image",
        content_type="image/jpeg",
    )

    file_path = "records/images/photos/valid.jpg"

    if default_storage.exists(file_path):
        default_storage.delete(file_path)

    with pytest.raises(ValidationError):
        save_images([valid_file, invalid_file], "photos")

    assert not default_storage.exists("records/images/photos/valid.jpg")


def test_create_record_rejects_images_for_non_image_field(data_table):
    """Запрещает загружать изображения в поле другого типа."""

    image = create_test_image("JPEG")

    uploaded_file = SimpleUploadedFile(
        name="photo.jpg",
        content=image.getvalue(),
        content_type="image/jpeg",
    )

    with pytest.raises(ValidationError):
        create_record(
            user=data_table.owner,
            table=data_table,
            values={"title": "Тест"},
            image_files={"title": [uploaded_file]},
        )


def test_create_record_rejects_images_for_unknown_field(data_table):
    """Запрещает загружать изображения в несуществующее поле."""

    image = create_test_image("JPEG")

    uploaded_file = SimpleUploadedFile(
        name="photo.jpg",
        content=image.getvalue(),
        content_type="image/jpeg",
    )

    with pytest.raises(ValidationError):
        create_record(
            user=data_table.owner,
            table=data_table,
            values={"title": "Тест"},
            image_files={"unknown_field": [uploaded_file]},
        )


@pytest.mark.django_db
def test_create_record_with_required_image_field(data_table):
    """Создаёт запись с обязательным IMAGE-полем и загруженным изображением."""

    image = create_test_image("JPEG")

    uploaded_file = SimpleUploadedFile(
        name="photo.jpg",
        content=image.getvalue(),
        content_type="image/jpeg",
    )

    DataField.objects.create(
        table=data_table,
        name="photos",
        label="Фотографии",
        field_type="image",
        required=True,
    )

    record = create_record(
        user=data_table.owner,
        table=data_table,
        values={
            "title": "Тестовая запись",
            "quantity": 10,
        },
        image_files={
            "photos": [uploaded_file],
        },
    )

    try:
        assert len(record.values["photos"]) == 1

        image_path = record.values["photos"][0]
        assert default_storage.exists(image_path)

    finally:
        for image_path in record.values.get("photos", []):
            default_storage.delete(image_path)


def test_create_thumbnail_resizes_image_and_preserves_proportions():
    """Создаёт WebP-миниатюру размером не более 200 × 200."""

    image = BytesIO()
    Image.new("RGB", (800, 400), "red").save(image, format="JPEG")
    image.seek(0)

    thumbnail_path = create_thumbnail(
        image,
        "records/images/photos/photo.jpg",
    )

    try:
        assert default_storage.exists(thumbnail_path)

        with default_storage.open(thumbnail_path, "rb") as file:
            with Image.open(file) as thumbnail:
                assert thumbnail.format == "WEBP"
                assert thumbnail.size == (200, 100)
    finally:
        default_storage.delete(thumbnail_path)

def test_create_thumbnail_preserves_transparency():
    """Сохраняет прозрачность PNG при создании WebP."""

    image = BytesIO()
    Image.new("RGBA", (100, 100), (255, 0, 0, 0)).save(
        image,
        format="PNG",
    )
    image.seek(0)

    thumbnail_path = create_thumbnail(
        image,
        "records/images/photos/transparent.png",
    )

    try:
        with default_storage.open(thumbnail_path, "rb") as file:
            with Image.open(file) as thumbnail:
                assert thumbnail.format == "WEBP"
                assert thumbnail.mode == "RGBA"
                assert thumbnail.getchannel("A").getextrema() == (0, 0)
    finally:
        default_storage.delete(thumbnail_path)
