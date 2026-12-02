from django.db.models import DecimalField, IntegerField, DateField, BooleanField, F
from django.db.models.fields.json import KeyTextTransform
from django.db.models.functions import Cast

from rest_framework.exceptions import ValidationError

from dataflow.models import FieldType


# IntegerField и DecimalField — для корректной числовой сортировки.
# KeyTextTransform — для извлечения значения поля из JSON.
# Cast — для преобразования строки из JSON в число перед сортировкой.
# ValidationError — для возврата HTTP 400 при некорректном параметре.
# FieldType — для определения типа поля.


def order_records(queryset, table, ordering):
    """Сортирует записи таблицы по указанному полю."""

    if not ordering:
        return queryset

    descending = ordering.startswith("-")
    field_name = ordering[1:] if descending else ordering

    if not field_name:
        raise ValidationError({
            "ordering": "Необходимо указать поле для сортировки."
        })

    field = table.fields.filter(name=field_name).first()

    if field is None:
        raise ValidationError({
            "ordering": f"Поле «{field_name}» не существует."
        })

    annotation_name = "_ordering_value"

    if field.field_type == FieldType.INTEGER:
        queryset = queryset.annotate(
            **{
                annotation_name: Cast(
                    KeyTextTransform(field_name, "values"),
                    output_field=IntegerField(),
                )
            }
        )

    elif field.field_type == FieldType.DECIMAL:
        queryset = queryset.annotate(
            **{
                annotation_name: Cast(
                    KeyTextTransform(field_name, "values"),
                    output_field=DecimalField(),
                )
            }
        )

    elif field.field_type == FieldType.DATE:
        queryset = queryset.annotate(
            **{
                annotation_name: Cast(
                    KeyTextTransform(field_name, "values"),
                    output_field=DateField(),
                )
            }
        )

    elif field.field_type == FieldType.BOOLEAN:
        queryset = queryset.annotate(
            **{
                annotation_name: Cast(
                    KeyTextTransform(field_name, "values"),
                    output_field=BooleanField(),
                )
            }
        )

    else:
        queryset = queryset.annotate(
            **{
                annotation_name: KeyTextTransform(field_name, "values")
            }
        )

    ordering_expression = (
        F(annotation_name).desc(nulls_last=True)
        if descending
        else F(annotation_name).asc(nulls_last=True)
    )

    return queryset.order_by(ordering_expression)

# Если параметр сортировки не передан — возвращаем записи без изменений.
# Проверяем наличие - в начале параметра. Например, -quantity означает сортировку по убыванию.
# Получаем имя поля без знака -.
# Ищем поле в структуре таблицы.
# Если поле не найдено — возвращаем ошибку валидации.
