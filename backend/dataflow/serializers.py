import json
import re
from datetime import date, datetime
from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from dataflow.models import DataField, DataRecord, DataTable
from dataflow.services.files import delete_file, save_files, validate_file
from dataflow.services.images import delete_image_and_thumbnail, save_images, validate_image_file
from dataflow.services.records import create_record
from dataflow.services.validation import validate_record_values


class DataTableSerializer(serializers.ModelSerializer):
    class Meta:
        model = DataTable
        fields = [
            "id",
            "name",
            "description",
            "settings",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class DataFieldSerializer(serializers.ModelSerializer):
    """Класс работы с полями таблицы."""

    name = serializers.CharField(
        max_length=50,
        trim_whitespace=False,
    )
    label = serializers.CharField(
        max_length=255,
        trim_whitespace=False,
    )

    class Meta:
        model = DataField
        fields = [
            "id",
            "name",
            "label",
            "field_type",
            "required",
            "order",
            "settings",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "created_at",
        ]

    def validate_settings(self, value):
        return value

    def validate(self, attrs):
        """Валидирование полей."""

        field_type = attrs.get("field_type", self.instance.field_type if self.instance else None)

        settings = attrs.get("settings", self.instance.settings if self.instance else {})

        # При обновлении используем переданные настройки целиком.
        if self.instance and self.partial and "settings" in attrs:
            settings = attrs["settings"]

        min_value = settings.get("min")
        max_value = settings.get("max")

        # Проверка настроек контроля срока
        if "deadline" in settings:
            deadline = settings["deadline"]

            if field_type not in ("date", "datetime"):
                raise serializers.ValidationError(
                    {"settings": ("Контроль срока доступен только для полей типа date и datetime.")}
                )

            if not isinstance(deadline, dict):
                raise serializers.ValidationError({"settings": "Настройки контроля срока должны быть объектом."})

            if "enabled" in deadline and not isinstance(deadline["enabled"], bool):
                raise serializers.ValidationError({"settings": "Параметр deadline.enabled должен быть true или false."})

        # Проверка числовых ограничений.
        if field_type in ("integer", "decimal"):
            for name, value in (
                ("min", min_value),
                ("max", max_value),
            ):
                if value is None:
                    continue

                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise serializers.ValidationError({"settings": f"Ограничение {name} должно быть числом."})

                if field_type == "integer" and not isinstance(value, int):
                    raise serializers.ValidationError({"settings": f"Ограничение {name} должно быть целым числом."})

        # Проверка ограничений даты и времени.
        if field_type in ("date", "datetime"):
            for name, value in (
                ("min", min_value),
                ("max", max_value),
            ):
                if value is None:
                    continue

                try:
                    if not isinstance(value, str):
                        raise ValueError

                    if field_type == "date":
                        date.fromisoformat(value)
                    else:
                        datetime.fromisoformat(value)

                except (ValueError, TypeError) as error:
                    raise serializers.ValidationError(
                        {"settings": (f"Ограничение {name} содержит некорректную дату.")}
                    ) from error

        # Проверка порядка минимального и максимального значений.
        if min_value is not None and max_value is not None:
            if field_type == "datetime":
                min_comparable = datetime.fromisoformat(min_value)
                max_comparable = datetime.fromisoformat(max_value)

                min_has_timezone = min_comparable.utcoffset() is not None
                max_has_timezone = max_comparable.utcoffset() is not None

                if min_has_timezone != max_has_timezone:
                    raise serializers.ValidationError(
                        {
                            "settings": (
                                "Ограничения min и max должны оба содержать часовой пояс или оба не содержать его."
                            )
                        }
                    )

            else:
                min_comparable = min_value
                max_comparable = max_value

            if min_comparable > max_comparable:
                raise serializers.ValidationError({"settings": "Минимальное значение не может превышать максимальное."})

        # Проверка настроек текстового поля.
        if field_type == "text":
            min_length = settings.get("min_length")
            max_length = settings.get("max_length")

            for name, value in (
                ("min_length", min_length),
                ("max_length", max_length),
            ):
                if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value < 0):
                    raise serializers.ValidationError({"settings": f"{name} должно быть целым неотрицательным числом."})

            if min_length is not None and max_length is not None and min_length > max_length:
                raise serializers.ValidationError(
                    {"settings": "Минимальная длина текста не может превышать максимальную."}
                )

        # Проверка количества знаков после запятой.
        if field_type == "decimal":
            decimal_places = settings.get("decimal_places")

            if decimal_places is not None and (
                isinstance(decimal_places, bool) or not isinstance(decimal_places, int) or decimal_places < 0
            ):
                raise serializers.ValidationError(
                    {"settings": ("Количество знаков после запятой должно быть целым неотрицательным числом.")}
                )

        # Проверка автоматической установки даты и времени.
        if field_type in ("date", "datetime"):
            if "auto_now" in settings and not isinstance(settings["auto_now"], bool):
                raise serializers.ValidationError({"settings": "Параметр auto_now должен быть true или false."})

        return attrs

    def update(self, instance, validated_data):
        """Обновление полей."""

        new_settings = validated_data.get("settings")

        if new_settings is not None:
            validated_data["settings"] = new_settings

        return super().update(instance, validated_data)

    def validate_name(self, value):
        """Проверяет техническое имя поля."""

        value = value.strip()

        if not value:
            raise serializers.ValidationError("Техническое имя не может быть пустым.")

        if not re.fullmatch(r"[a-z][a-z0-9_]*", value):
            raise serializers.ValidationError(
                "Используйте только строчные латинские буквы, цифры и символ _. Имя должно начинаться с буквы."
            )

        table = self.instance.table if self.instance else self.context.get("table")

        if table:
            queryset = DataField.objects.filter(
                table=table,
                name=value,
            )

            if self.instance:
                queryset = queryset.exclude(pk=self.instance.pk)

            if queryset.exists():
                raise serializers.ValidationError("Поле с таким техническим именем уже существует.")

        return value

    def validate_label(self, value):
        """Проверяет отображение названия поля."""

        value = value.strip()

        if not value:
            raise serializers.ValidationError("Название поля не может быть пустым.")

        table = self.instance.table if self.instance else self.context.get("table")

        if table:
            queryset = DataField.objects.filter(
                table=table,
                label__iexact=value,
            )

            if self.instance:
                queryset = queryset.exclude(pk=self.instance.pk)

            if queryset.exists():
                raise serializers.ValidationError("Поле с таким названием уже существует в этой таблице.")

        return value


class DataRecordSerializer(serializers.ModelSerializer):
    """Сериализатор записи данных."""

    def validate_values(self, values):
        """Валидация данных."""

        table = self.context.get("table")

        if table is None:
            raise serializers.ValidationError("Не указана таблица для записи.")

        image_files = getattr(self, "_image_files", {})
        file_files = getattr(self, "_file_files", {})

        provided_image_fields = {
            field_name
            for field_name, files in image_files.items()
            if files
        }

        provided_file_fields = {
            field_name
            for field_name, files in file_files.items()
            if files
        }

        return validate_record_values(
            table,
            values,
            provided_image_fields=provided_image_fields,
            provided_file_fields=provided_file_fields,
        )

    def create(self, validated_data):
        """Создание записи."""
        table = self.context.get("table")
        request = self.context.get("request")

        if request is None:
            raise serializers.ValidationError("Не передан HTTP-запрос.")

        return create_record(
            table=table,
            user=request.user,
            values=validated_data["values"],
            image_files=getattr(self, "_image_files", {}),
            file_files=getattr(self, "_file_files", {}),
        )

    def update(self, instance, validated_data):
        """Обновляет запись и удаляет изображения, исключённые из значений."""

        values = validated_data["values"]

        image_files = getattr(self, "_image_files", {})
        file_files = getattr(self, "_file_files", {})

        current_image_paths = []
        current_file_paths = []

        for field in instance.table.fields.filter(field_type="image"):
            current_image_paths.extend(instance.values.get(field.name, []))

        for field in instance.table.fields.filter(field_type="file"):
            current_file_paths.extend(instance.values.get(field.name, []))

        new_image_paths = []
        new_file_paths = []

        if image_files:
            for field_name, files in image_files.items():
                if files:
                    paths = save_images(files, field_name)
                    new_image_paths.extend(paths)

                    current_paths = values.get(field_name, [])
                    values[field_name] = current_paths + paths

        if file_files:
            for field_name, files in file_files.items():
                if files:
                    paths = save_files(files, field_name)
                    new_file_paths.extend(paths)

                    current_paths = values.get(field_name, [])
                    values[field_name] = current_paths + paths

        all_image_paths = []

        for field in instance.table.fields.filter(field_type="image"):
            all_image_paths.extend(values.get(field.name, []))

        deleted_image_paths = set(current_image_paths) - set(all_image_paths)

        all_file_paths = []

        for field in instance.table.fields.filter(field_type="file"):
            all_file_paths.extend(values.get(field.name, []))

        deleted_file_paths = set(current_file_paths) - set(all_file_paths)

        json_values = {
            name: str(value) if isinstance(value, Decimal) else value
            for name, value in values.items()
        }

        instance.values = json_values

        try:
            instance.save()

        except Exception:
            for path in new_image_paths:
                delete_image_and_thumbnail(path)

            for path in new_file_paths:
                delete_file(path)

            raise

        if deleted_image_paths:
            transaction.on_commit(
                lambda: [
                    delete_image_and_thumbnail(path)
                    for path in deleted_image_paths
                ]
            )

        if deleted_file_paths:
            transaction.on_commit(
                lambda: [
                    delete_file(path)
                    for path in deleted_file_paths
                ]
            )

        return instance

    def to_internal_value(self, data):
        """Объединяет актуальные значения с переданными при PATCH."""

        new_values = self._parse_values(data)

        if self.instance is not None and self.partial:
            table = self.context.get("table")

            valid_field_names = set(
                table.fields.values_list("name", flat=True)
            )

            current_values = {
                name: value
                for name, value in self.instance.values.items()
                if name in valid_field_names
            }

            new_values = {
                **current_values,
                **new_values,
            }

        if hasattr(data, "getlist"):
            data["values"] = json.dumps(new_values)

        else:
            data["values"] = new_values

        self._image_files = self._get_image_files(data)
        self._file_files = self._get_file_files(data)

        return super().to_internal_value(data)

    # Что изменилось:
    #     1. Получаем список актуальных технических имён полей таблицы.
    #     2. Из старой записи оставляем только значения существующих полей.
    #     3. Добавляем новые значения из запроса.
    #     4. Передаём результат стандартной проверке DRF.

    def to_representation(self, instance):
        """Преобразует десятичные значения в строки при выдаче записи."""

        representation = super().to_representation(instance)

        table = self.context.get("table")

        if table is None:
            return representation

        decimal_fields = table.fields.filter(field_type="decimal").values_list("name", flat=True)

        for field_name in decimal_fields:
            value = representation["values"].get(field_name)

            if value is not None:
                representation["values"][field_name] = str(value)

        return representation

    # super().to_representation(instance) получает стандартное представление записи.
    # Получаем из таблицы все поля типа decimal.
    # Проходим по ним и преобразуем значения в строки.
    # Остальные поля не затрагиваем.

    def _parse_values(self, data):
        """Преобразует values в словарь независимо от формата запроса."""

        values = data.get("values", {})

        if isinstance(values, str):
            try:
                values = json.loads(values)

            except json.JSONDecodeError as error:
                raise serializers.ValidationError(
                    {"values": "Некорректный формат JSON."}
                ) from error

        if not isinstance(values, dict):
            raise serializers.ValidationError(
                {"values": "Значения записи должны быть словарём."}
            )

        return values

    def _get_image_files(self, data):
        """Получает файлы изображений из multipart-запроса."""

        table = self.context.get("table")

        if table is None:
            return {}

        image_files = {}

        for key in data:
            if not key.startswith("images_"):
                continue

            field_name = key.removeprefix("images_")

            field = table.fields.filter(
                name=field_name,
                field_type="image",
            ).first()

            if field is None:
                raise serializers.ValidationError({
                    key: "Поле изображения не найдено в таблице."
                })

            files = data.getlist(key) if hasattr(data, "getlist") else []

            if files:
                try:
                    for image in files:
                        validate_image_file(image)

                except DjangoValidationError as error:
                    raise serializers.ValidationError({
                        key: error.messages,
                    }) from error

                image_files[field_name] = files

        return image_files

    def _get_file_files(self, data):
        """Получает документы из multipart-запроса."""

        table = self.context.get("table")

        if table is None:
            return {}

        file_files = {}

        for key in data:
            if not key.startswith("files_"):
                continue

            field_name = key.removeprefix("files_")

            field = table.fields.filter(
                name=field_name,
                field_type="file",
            ).first()

            if field is None:
                raise serializers.ValidationError({
                    key: "Поле документов не найдено в таблице."
                })

            files = data.getlist(key) if hasattr(data, "getlist") else []

            if files:
                try:
                    for file in files:
                        validate_file(file)

                except DjangoValidationError as error:
                    raise serializers.ValidationError({
                        key: error.messages,
                    }) from error

                file_files[field_name] = files

        return file_files


    class Meta:
        model = DataRecord
        fields = [
            "id",
            "values",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
