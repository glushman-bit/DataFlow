import json
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from dataflow.models import DataField, DataRecord, DataTable
from dataflow.services.images import save_images
from dataflow.tests.conftest import DataRecordViewSetTests, create_test_image


class DataRecordTest(DataRecordViewSetTests):
    """Класс тестирования записей."""

    def test_data_record_list_authenticated(self):
        """Проверка получения списка записей."""

        response = self.client.get(f"/api/tables/{self.table.id}/records/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)

        self.assertEqual(
            response.data["results"][0]["values"]["title"],
            "Тестовая заявка",
        )

        self.assertEqual(
            response.data["results"][0]["values"]["quantity"],
            10,
        )

    def test_data_record_create_authenticated(self):
        """Проверка создания новой записи."""

        data = {
            "values": {
                "title": "Новая заявка",
                "quantity": 25,
            }
        }

        response = self.client.post(
            f"/api/tables/{self.table.id}/records/",
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        self.assertEqual(
            response.data["values"]["title"],
            "Новая заявка",
        )

        self.assertEqual(
            response.data["values"]["quantity"],
            25,
        )

        self.assertEqual(
            DataRecord.objects.filter(table=self.table).count(),
            2,
        )

    def test_data_record_update_authenticated(self):
        """Проверка частичного обновления записи."""

        data = {
            "values": {
                "title": "Обновлённая заявка",
            }
        }

        response = self.client.patch(
            f"/api/tables/{self.table.id}/records/{self.record.id}/",
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["values"]["title"],
            "Обновлённая заявка",
        )

        # Проверяем, что quantity сохранилось.
        self.assertEqual(
            response.data["values"]["quantity"],
            10,
        )

        self.record.refresh_from_db()

        self.assertEqual(
            self.record.values["title"],
            "Обновлённая заявка",
        )

    def test_data_record_update_put(self):
        """Проверка полного обновления записи."""

        data = {
            "values": {
                "title": "Полностью обновлённая заявка",
                "quantity": 50,
            }
        }

        response = self.client.put(
            f"/api/tables/{self.table.id}/records/{self.record.id}/",
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["values"]["title"],
            "Полностью обновлённая заявка",
        )

        self.assertEqual(
            response.data["values"]["quantity"],
            50,
        )

        self.record.refresh_from_db()

        self.assertEqual(
            self.record.values["quantity"],
            50,
        )

    def test_data_record_delete_authenticated(self):
        """Проверка удаления записи."""

        response = self.client.delete(f"/api/tables/{self.table.id}/records/{self.record.id}/")

        self.assertEqual(response.status_code, 204)

        self.assertFalse(DataRecord.objects.filter(pk=self.record.id).exists())

    def test_data_record_list_foreign_table(self):
        """Проверка доступа к записям чужой таблицы."""

        User = get_user_model()
        another_user = User.objects.create_user(
            username="another_user",
            password="test_password",
        )

        another_table = DataTable.objects.create(
            owner=another_user,
            name="Чужая таблица",
        )

        DataRecord.objects.create(
            table=another_table,
            values={"title": "Чужая заявка"},
        )

        response = self.client.get(f"/api/tables/{another_table.id}/records/")

        self.assertEqual(response.status_code, 404)

    def test_data_record_detail_foreign_record(self):
        """Проверка доступа к чужой записи."""

        another_user = get_user_model().objects.create_user(
            username="another_user",
            password="test_password",
        )

        another_table = DataTable.objects.create(
            owner=another_user,
            name="Чужая таблица",
        )

        foreign_record = DataRecord.objects.create(
            table=another_table,
            values={
                "title": "Чужая заявка",
                "quantity": 50,
            },
        )

        response = self.client.get(f"/api/tables/{self.table.id}/records/{foreign_record.id}/")

        self.assertEqual(response.status_code, 404)

    def test_data_record_list_unauthenticated(self):
        """Проверка запрета доступа без авторизации."""

        self.client.force_authenticate(user=None)

        response = self.client.get(f"/api/tables/{self.table.id}/records/")

        self.assertEqual(response.status_code, 401)

    def test_data_record_create_unauthenticated(self):
        """Проверка запрета создания записи без авторизации."""

        self.client.force_authenticate(user=None)

        response = self.client.post(
            f"/api/tables/{self.table.id}/records/",
            {
                "values": {
                    "title": "Новая заявка",
                    "quantity": 25,
                }
            },
            format="json",
        )

        self.assertEqual(response.status_code, 401)

        self.assertEqual(
            DataRecord.objects.filter(table=self.table).count(),
            1,
        )

    def test_data_record_update_unauthenticated(self):
        """Проверка запрета обновления записи без авторизации."""

        self.client.force_authenticate(user=None)

        response = self.client.patch(
            f"/api/tables/{self.table.id}/records/{self.record.id}/",
            {
                "values": {
                    "title": "Изменённая заявка",
                }
            },
            format="json",
        )

        self.assertEqual(response.status_code, 401)

        self.record.refresh_from_db()

        self.assertEqual(
            self.record.values["title"],
            "Тестовая заявка",
        )

    def test_data_record_delete_unauthenticated(self):
        """Проверка запрета удаления записи без авторизации."""

        self.client.force_authenticate(user=None)

        response = self.client.delete(f"/api/tables/{self.table.id}/records/{self.record.id}/")

        self.assertEqual(response.status_code, 401)

        self.assertTrue(DataRecord.objects.filter(pk=self.record.id).exists())

    def test_overdue_returns_empty_list_when_no_overdue_records(self):
        """Возвращает пустой список, если просроченных записей нет."""

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/overdue/",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"], [])
        self.assertEqual(response.data["count"], 0)
        self.assertIsNone(response.data["next"])
        self.assertIsNone(response.data["previous"])


    def test_overdue_returns_overdue_records(self):
        """Возвращает просроченные записи с информацией о просроченных полях."""

        field = DataField.objects.create(
            table=self.table,
            name="due_date",
            label="Срок",
            field_type="date",
            settings={"deadline": {"enabled": True}},
        )

        overdue_date = timezone.localdate() - timedelta(days=1)

        record = DataRecord.objects.create(
            table=self.table,
            values={
                "title": "Просроченная запись",
                "quantity": 10,
                field.name: overdue_date.isoformat(),
            },
        )

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/overdue/",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(len(response.data["results"]), 1)

        result = response.data["results"][0]

        self.assertEqual(result["id"], record.id)
        self.assertIn("overdue_fields", result)
        self.assertEqual(
            result["overdue_fields"],
            [
                {
                    "name": field.name,
                    "label": field.label,
                    "value": overdue_date.isoformat(),
                }
            ],
        )

    def test_overdue_respects_limit_and_offset(self):
        """Проверяет пагинацию просроченных записей."""

        field = DataField.objects.create(
            table=self.table,
            name="due_date",
            label="Срок",
            field_type="date",
            settings={"deadline": {"enabled": True}},
        )

        overdue_date = timezone.localdate() - timedelta(days=1)

        records = [
            DataRecord.objects.create(
                table=self.table,
                values={
                    "title": f"Просроченная запись {number}",
                    "quantity": number,
                    field.name: overdue_date.isoformat(),
                },
            )
            for number in range(1, 6)
        ]

        response = self.client.get(
            f"/api/tables/{self.table.id}/records/overdue/?limit=2&offset=2",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 5)
        self.assertEqual(len(response.data["results"]), 2)

        result_ids = [item["id"] for item in response.data["results"]]

        self.assertEqual(
            result_ids,
            [records[2].id, records[1].id],
        )

        for item in response.data["results"]:
            self.assertIn("overdue_fields", item)
            self.assertEqual(len(item["overdue_fields"]), 1)

    def test_data_record_delete_removes_images(self):
        """Проверяет удаление изображений вместе с записью."""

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

        self.record.values[image_field.name] = image_paths
        self.record.save(update_fields=["values"])

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.delete(
                f"/api/tables/{self.table.id}/records/{self.record.id}/"
            )

        self.assertEqual(response.status_code, 204)
        self.assertFalse(
            DataRecord.objects.filter(pk=self.record.id).exists()
        )

        for path in image_paths:
            self.assertFalse(default_storage.exists(path))

    def test_data_record_delete_keeps_images_when_database_delete_fails(self):
        """Проверяет, что изображения сохраняются при ошибке удаления записи."""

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

        self.record.values[image_field.name] = image_paths
        self.record.save(update_fields=["values"])

        # Эта настройка отключает автоматическое повторное выбрасывание исключений тестовым клиентом Django.
        self.client.raise_request_exception = False

        try:
            with patch.object(DataRecord, "delete", side_effect=Exception("Database error")):
                with self.captureOnCommitCallbacks(execute=True):
                    response = self.client.delete(
                        f"/api/tables/{self.table.id}/records/{self.record.id}/"
                    )

            self.assertEqual(response.status_code, 500)
            self.assertTrue(DataRecord.objects.filter(pk=self.record.id).exists())

            for path in image_paths:
                self.assertTrue(default_storage.exists(path))

        finally:
            for path in image_paths:
                default_storage.delete(path)

    def test_data_record_delete_removes_images_from_multiple_fields(self):
        """Проверяет удаление изображений из нескольких IMAGE-полей."""

        image_fields = [
            DataField.objects.create(
                table=self.table,
                name="photos",
                label="Фотографии",
                field_type="image",
            ),
            DataField.objects.create(
                table=self.table,
                name="documents",
                label="Документы",
                field_type="image",
            ),
        ]

        image_paths = {}

        for field in image_fields:
            image = create_test_image("JPEG")
            uploaded_file = SimpleUploadedFile(
                name=f"{field.name}.jpg",
                content=image.getvalue(),
                content_type="image/jpeg",
            )

            image_paths[field.name] = save_images([uploaded_file], field.name)

        self.record.values = image_paths
        self.record.save(update_fields=["values"])

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.delete(
                f"/api/tables/{self.table.id}/records/{self.record.id}/"
            )

        self.assertEqual(response.status_code, 204)
        self.assertFalse(DataRecord.objects.filter(pk=self.record.id).exists())

        for paths in image_paths.values():
            for path in paths:
                self.assertFalse(default_storage.exists(path))

    def test_data_record_delete_without_images(self):
        """Проверяет удаление записи с пустыми IMAGE-полями."""

        DataField.objects.create(
            table=self.table,
            name="photos",
            label="Фотографии",
            field_type="image",
        )

        self.record.values["photos"] = []
        self.record.save(update_fields=["values"])

        response = self.client.delete(
            f"/api/tables/{self.table.id}/records/{self.record.id}/"
        )

        self.assertEqual(response.status_code, 204)
        self.assertFalse(DataRecord.objects.filter(pk=self.record.id).exists())

    def test_data_record_delete_with_missing_image_file(self):
        """Проверяет удаление записи, если файл изображения отсутствует."""

        image_field = DataField.objects.create(
            table=self.table,
            name="photos",
            label="Фотографии",
            field_type="image",
        )

        self.record.values[image_field.name] = ["records/images/photos/missing.jpg"]
        self.record.save(update_fields=["values"])

        response = self.client.delete(
            f"/api/tables/{self.table.id}/records/{self.record.id}/"
        )

        self.assertEqual(response.status_code, 204)
        self.assertFalse(DataRecord.objects.filter(pk=self.record.id).exists())

    def test_data_record_update_removes_selected_image(self):
        """Проверяет удаление выбранного изображения при обновлении записи."""

        image_field = DataField.objects.create(
            table=self.table,
            name="photos",
            label="Фотографии",
            field_type="image",
        )

        image_paths = []

        for filename in ("first.jpg", "second.jpg"):
            image = create_test_image("JPEG")
            uploaded_file = SimpleUploadedFile(
                name=filename,
                content=image.getvalue(),
                content_type="image/jpeg",
            )

            image_paths.extend(save_images([uploaded_file], image_field.name))

        self.record.values[image_field.name] = image_paths
        self.record.save(update_fields=["values"])

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.patch(
                f"/api/tables/{self.table.id}/records/{self.record.id}/",
                {"values": {image_field.name: [image_paths[0]]}},
                format="json",
            )

        self.assertEqual(response.status_code, 200)

        self.record.refresh_from_db()

        self.assertEqual(self.record.values[image_field.name], [image_paths[0]])
        self.assertTrue(default_storage.exists(image_paths[0]))
        self.assertFalse(default_storage.exists(image_paths[1]))

    def test_data_record_update_without_images_keeps_existing_images(self):
        """Проверяет, что обновление обычных полей не удаляет изображения."""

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

        self.record.values[image_field.name] = image_paths
        self.record.save(update_fields=["values"])

        response = self.client.patch(
            f"/api/tables/{self.table.id}/records/{self.record.id}/",
            {"values": {"title": "Новое значение"}},
            format="json",
        )

        print(response.data)

        self.assertEqual(response.status_code, 200)

        self.record.refresh_from_db()

        self.assertEqual(self.record.values[image_field.name], image_paths)
        self.assertTrue(default_storage.exists(image_paths[0]))

    def test_data_record_update_removes_all_images(self):
        """Проверяет удаление всех изображений при передаче пустого списка."""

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

        self.record.values[image_field.name] = image_paths
        self.record.save(update_fields=["values"])

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.patch(
                f"/api/tables/{self.table.id}/records/{self.record.id}/",
                {"values": {image_field.name: []}},
                format="json",
            )

        self.assertEqual(response.status_code, 200)

        self.record.refresh_from_db()

        self.assertEqual(self.record.values[image_field.name], [])
        self.assertFalse(default_storage.exists(image_paths[0]))

    def test_data_record_update_replaces_images(self):
        """Проверяет одновременное удаление старых и добавление новых изображений."""

        image_field = DataField.objects.create(
            table=self.table,
            name="photos",
            label="Фотографии",
            field_type="image",
        )

        old_image = create_test_image("JPEG")
        old_file = SimpleUploadedFile(
            name="old.jpg",
            content=old_image.getvalue(),
            content_type="image/jpeg",
        )
        old_paths = save_images([old_file], image_field.name)

        self.record.values[image_field.name] = old_paths
        self.record.save(update_fields=["values"])

        new_image = create_test_image("PNG")
        new_file = SimpleUploadedFile(
            name="new.png",
            content=new_image.getvalue(),
            content_type="image/png",
        )

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.patch(
                f"/api/tables/{self.table.id}/records/{self.record.id}/",
                {
                    "values": json.dumps({image_field.name: []}),
                    f"images_{image_field.name}": [new_file],
                },
                format="multipart",
            )

        self.assertEqual(response.status_code, 200)

        self.record.refresh_from_db()

        new_paths = self.record.values[image_field.name]

        self.assertEqual(len(new_paths), 1)
        self.assertNotEqual(new_paths, old_paths)
        self.assertFalse(default_storage.exists(old_paths[0]))
        self.assertTrue(default_storage.exists(new_paths[0]))

    def test_data_record_update_images_in_one_field_keeps_other_fields(self):
        """Проверяет, что обновление одного IMAGE-поля не затрагивает другое."""

        photos_field = DataField.objects.create(
            table=self.table,
            name="photos",
            label="Фотографии",
            field_type="image",
        )
        documents_field = DataField.objects.create(
            table=self.table,
            name="documents",
            label="Документы",
            field_type="image",
        )

        old_photo = create_test_image("JPEG")
        old_photo_file = SimpleUploadedFile(
            name="old_photo.jpg",
            content=old_photo.getvalue(),
            content_type="image/jpeg",
        )
        photo_paths = save_images([old_photo_file], photos_field.name)

        document = create_test_image("PNG")
        document_file = SimpleUploadedFile(
            name="document.png",
            content=document.getvalue(),
            content_type="image/png",
        )
        document_paths = save_images([document_file], documents_field.name)

        self.record.values.update({
            photos_field.name: photo_paths,
            documents_field.name: document_paths,
        })
        self.record.save(update_fields=["values"])

        new_photo = create_test_image("WEBP")
        new_photo_file = SimpleUploadedFile(
            name="new_photo.webp",
            content=new_photo.getvalue(),
            content_type="image/webp",
        )

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.patch(
                f"/api/tables/{self.table.id}/records/{self.record.id}/",
                {
                    "values": json.dumps({photos_field.name: []}),
                    f"images_{photos_field.name}": [new_photo_file],
                },
                format="multipart",
            )

        self.assertEqual(response.status_code, 200)

        self.record.refresh_from_db()

        new_photo_paths = self.record.values[photos_field.name]

        self.assertEqual(len(new_photo_paths), 1)
        self.assertFalse(default_storage.exists(photo_paths[0]))
        self.assertTrue(default_storage.exists(new_photo_paths[0]))

        self.assertEqual(self.record.values[documents_field.name], document_paths)
        self.assertTrue(default_storage.exists(document_paths[0]))

    def test_data_record_update_removes_new_images_when_database_save_fails(self):
        """Проверяет очистку новых изображений при ошибке сохранения записи."""

        image_field = DataField.objects.create(
            table=self.table,
            name="photos",
            label="Фотографии",
            field_type="image",
        )

        old_image = create_test_image("JPEG")
        old_file = SimpleUploadedFile(
            name="old_photo.jpg",
            content=old_image.getvalue(),
            content_type="image/jpeg",
        )
        old_paths = save_images([old_file], image_field.name)

        self.record.values[image_field.name] = old_paths
        self.record.save(update_fields=["values"])

        new_image = create_test_image("PNG")
        new_file = SimpleUploadedFile(
            name="new_photo.png",
            content=new_image.getvalue(),
            content_type="image/png",
        )

        self.client.raise_request_exception = False

        saved_paths = []

        def save_images_and_remember(files, field_name):
            paths = save_images(files, field_name)
            saved_paths.extend(paths)

            return paths

        with patch("dataflow.serializers.save_images", side_effect=save_images_and_remember):
            with patch.object(DataRecord, "save", side_effect=Exception("Database error")):
                response = self.client.patch(
                    f"/api/tables/{self.table.id}/records/{self.record.id}/",
                    {
                        "values": json.dumps({image_field.name: old_paths}),
                        f"images_{image_field.name}": [new_file],
                    },
                    format="multipart",
                )

        self.assertEqual(response.status_code, 500)

        new_paths = saved_paths

        self.assertTrue(default_storage.exists(old_paths[0]))
        self.assertFalse(default_storage.exists(new_paths[0]))

        self.record.refresh_from_db()
        self.assertEqual(self.record.values[image_field.name], old_paths)