from decimal import Decimal, InvalidOperation

from rest_framework.exceptions import ValidationError

from dataflow.models import FieldType
from django.db.models import DecimalField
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
            if operator != "contains":
                raise ValidationError({
                    param: "Для текстовых полей поддерживается только оператор contains."
                })

            queryset = queryset.filter(
                **{f"values__{field_name}__icontains": value}
            )

            continue

        else:
            raise ValidationError({
                param: "Оператор eq пока поддерживается только для числовых полей."
            })

        lookup = {
            "eq": "",
            "gt": "__gt",
            "gte": "__gte",
            "lt": "__lt",
            "lte": "__lte",
        }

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
