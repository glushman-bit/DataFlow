
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand

from dataflow.models import DataRecord
from dataflow.services.images import (
    create_thumbnail,
    get_thumbnail_path,
)


class Command(BaseCommand):
    help = "Создаёт миниатюры для существующих изображений без миниатюр."

    def handle(self, *args, **options):
        created = 0
        skipped = 0
        missing = 0
        failed = 0
        processed_paths = set()

        records = (
            DataRecord.objects
            .select_related("table")
            .prefetch_related("table__fields")
            .iterator(chunk_size=200)
        )

        for record in records:
            image_fields = {
                field.name
                for field in record.table.fields.all()
                if field.field_type == "image"
            }

            for field_name in image_fields:
                image_paths = record.values.get(field_name, [])

                if not isinstance(image_paths, list):
                    continue

                for image_path in image_paths:
                    if not isinstance(image_path, str):
                        continue

                    if image_path in processed_paths:
                        continue

                    processed_paths.add(image_path)

                    try:
                        if not default_storage.exists(image_path):
                            missing += 1
                            self.stdout.write(
                                self.style.WARNING(
                                    f"Оригинал не найден: {image_path}"
                                )
                            )
                            continue

                        thumbnail_path = get_thumbnail_path(image_path)

                        if default_storage.exists(thumbnail_path):
                            skipped += 1
                            continue

                        with default_storage.open(image_path, "rb") as image:
                            create_thumbnail(image, image_path)

                        created += 1

                    except Exception as error:
                        failed += 1
                        self.stdout.write(
                            self.style.ERROR(
                                f"Ошибка обработки {image_path}: {error}"
                            )
                        )

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("Обработка завершена."))
        self.stdout.write(f"Создано миниатюр: {created}")
        self.stdout.write(f"Уже существовало: {skipped}")
        self.stdout.write(f"Оригиналы не найдены: {missing}")
        self.stdout.write(f"Ошибок: {failed}")
