from decimal import Decimal, InvalidOperation

from rest_framework.exceptions import ValidationError

from django.core.exceptions import ValidationError as DjangoValidationError

from dataflow.models import FieldType
from django.db.models import DecimalField, DateField, DateTimeField

from datetime import date, datetime, timezone as datetime_timezone

from dataflow.services.validation import validate_field_value

from django.db.models.fields.json import KeyTextTransform
from django.db.models.functions import Cast



def filter_records(queryset, table, query_params):
    """Фильтрует записи по параметрам запроса."""

    filter_params = {
        key: value
        for key, value in query_params.items()
        if key.startswith("filter[") and key.endswith("]")
    }

    if not filter_params:
        return queryset

    lookup = {
        "eq": "",
        "gt": "__gt",
        "gte": "__gte",
        "lt": "__lt",
        "lte": "__lte",
    }

    for param, value in filter_params.items():
        filter_expression = param[7:-1]

        

        if "__" not in filter_expression:
            raise ValidationError({
                param: "Необходимо указать поле и оператор фильтрации."
            })

        field_name, operator = filter_expression.rsplit("__", 1)

        field = table.fields.filter(name=field_name).first()

        if field is None:
            raise ValidationError({
                param: f"Поле «{field_name}» не существует."
            })

        supported_operators = {"eq", "gt", "gte", "lt", "lte", "contains"}

        if (
            field.field_type in {FieldType.INTEGER, FieldType.DECIMAL}
            and operator == "contains"
        ):
            raise ValidationError({
                param: "Для числовых полей оператор contains не поддерживается."
            })

        if operator not in supported_operators:
            raise ValidationError({
                param: f"Оператор «{operator}» пока не поддерживается."
            })

        if field.field_type == FieldType.INTEGER:
            try:
                value = int(value)
            except (TypeError, ValueError):
                raise ValidationError({
                    param: "Ожидается целое число."
                })

        elif field.field_type == FieldType.DECIMAL:

            try:
                value = Decimal(value)
            except (TypeError, ValueError,InvalidOperation):
                raise ValidationError({
                    param: "Ожидается десятичное число."
                })

        elif field.field_type in {
            FieldType.TEXT,
            FieldType.EMAIL,
            FieldType.PHONE,
            FieldType.URL,
        }:
            if operator == "eq":
                queryset = queryset.filter(
                    **{f"values__{field_name}": value}
                )

            elif operator == "contains":
                queryset = queryset.filter(
                    **{f"values__{field_name}__icontains": value}
                )

            else:
                raise ValidationError({
                    param: "Для текстовых полей поддерживается только оператор contains."
                })

            continue

        # Ветка обработки поля Date
        elif field.field_type == FieldType.DATE:
            if operator not in {"eq", "gt", "gte", "lt", "lte"}:
                raise ValidationError({
                    param: "Для полей даты поддерживаются операторы eq, gt, gte, lt и lte."
                })

            try:
                value = validate_field_value(field, value)
                value = date.fromisoformat(value)

            except DjangoValidationError as error:
                raise ValidationError({
                    param: error.messages
                })

            annotation_name = f"_date_filter_{field_name}"

            queryset = queryset.annotate(
                **{
                    annotation_name: Cast(
                        KeyTextTransform(field_name, "values"),
                        output_field=DateField(),
                    )
                }
            )

            queryset = queryset.filter(
                **{
                    f"{annotation_name}{lookup[operator]}": value
                }
            )

            continue



        # Ветка обработки поля Datetime
        elif field.field_type == FieldType.DATETIME:
            if operator not in {"eq", "gt", "gte", "lt", "lte"}:
                raise ValidationError({
                    param: (
                        "Для полей даты и времени поддерживаются "
                        "операторы eq, gt, gte, lt и lte."
                    )
                })

            try:
                value = validate_field_value(field, value)
                value = datetime.fromisoformat(value)

                if value.tzinfo is None:
                    value = value.replace(tzinfo=datetime_timezone.utc)

            except DjangoValidationError as error:
                raise ValidationError({
                    param: error.messages
                })

            except (ValueError, TypeError):
                raise ValidationError({
                    param: "Ожидается дата и время в формате ISO."
                })

            annotation_name = f"_datetime_filter_{field_name}"

            queryset = queryset.annotate(
                **{
                    annotation_name: Cast(
                        KeyTextTransform(field_name, "values"),
                        output_field=DateTimeField(),
                    )
                }
            )

            queryset = queryset.filter(
                **{
                    f"{annotation_name}{lookup[operator]}": value
                }
            )

            continue

            # validate_field_value() проверяет формат и настройки (поля.
            # datetime.fromisoformat()) преобразует значение в объект datetime.
            # Cast(..., DateTimeField()) обеспечивает сравнение по дате и времени.
            # continue не даёт обработать поле повторно в нижней части функции.

        # Ветка обработки поля Boolean
        elif field.field_type == FieldType.BOOLEAN:
            if operator != "eq":
                raise ValidationError({
                    param: "Для логических полей поддерживается только оператор eq."
                })

            if value.lower() == "true":
                value = True
            elif value.lower() == "false":
                value = False
            else:
                raise ValidationError({
                    param: "Ожидается логическое значение true или false."
                })

            value = validate_field_value(field, value)

        else:
            raise ValidationError({
                param: "Оператор eq пока поддерживается только для числовых полей."
            })

        if field.field_type == FieldType.DECIMAL:
            annotation_name = f"_decimal_filter_{field_name}"

            queryset = queryset.annotate(
                **{
                    annotation_name: Cast(
                        KeyTextTransform(field_name, "values"),
                        output_field=DecimalField(),
                    )
                }
            )

            queryset = queryset.filter(
                **{f"{annotation_name}{lookup[operator]}": value}
            )


        else:
            queryset = queryset.filter(
                **{f"values__{field_name}{lookup[operator]}": value}
            )

    return queryset
