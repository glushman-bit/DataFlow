from django.db.models import Q

from dataflow.models import FieldType


def search_records(queryset, table, search_query):
    """Ищет записи по всем текстовым полям таблицы."""

    search_query = (search_query or "").strip()

    if not search_query:
        return queryset

    text_field_types = [
        FieldType.TEXT,
        FieldType.EMAIL,
        FieldType.PHONE,
        FieldType.URL,
    ]

    field_names = table.fields.filter(
        field_type__in=text_field_types
    ).values_list("name", flat=True)

    search_filter = Q()

    for field_name in field_names:
        search_filter |= Q(
            **{f"values__{field_name}__icontains": search_query}
        )

    if not search_filter:
        return queryset.none()

    return queryset.filter(search_filter)
