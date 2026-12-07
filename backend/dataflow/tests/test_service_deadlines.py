from datetime import timedelta

from django.utils import timezone

from dataflow.models import DataField, DataRecord
from dataflow.services.deadlines import get_overdue_records


def test_get_overdue_records_returns_empty_without_deadline_fields(data_table):
    """Возвращает пустой список, если в таблице нет полей с дедлайнами."""

    result = get_overdue_records(data_table)

    assert result == []


def test_get_overdue_records_ignores_disabled_deadline_fields(data_table):
    """Игнорирует поля с выключенным дедлайном."""

    DataField.objects.create(
        table=data_table,
        name="due_date",
        label="Срок",
        field_type="date",
        settings={"deadline": {"enabled": False}},
    )

    result = get_overdue_records(data_table)

    assert result == []


def test_get_overdue_records_returns_record_with_overdue_date(data_table):
    """Возвращает запись с просроченной датой."""

    field = DataField.objects.create(
        table=data_table,
        name="due_date",
        label="Срок",
        field_type="date",
        settings={"deadline": {"enabled": True}},
    )

    overdue_date = timezone.localdate() - timedelta(days=1)

    record = DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Просроченная запись",
            "quantity": 10,
            field.name: overdue_date.isoformat(),
        },
    )

    result = get_overdue_records(data_table)

    assert len(result) == 1
    assert result[0]["record"] == record
    assert result[0]["overdue_fields"] == [
        {
            "name": field.name,
            "label": field.label,
            "value": overdue_date.isoformat(),
        }
    ]


def test_get_overdue_records_ignores_future_date(data_table):
    """Не возвращает запись с будущей датой."""

    field = DataField.objects.create(
        table=data_table,
        name="due_date",
        label="Срок",
        field_type="date",
        settings={"deadline": {"enabled": True}},
    )

    future_date = timezone.localdate() + timedelta(days=1)

    DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Будущая запись",
            "quantity": 10,
            field.name: future_date.isoformat(),
        },
    )

    result = get_overdue_records(data_table)

    assert result == []


def test_get_overdue_records_returns_record_with_overdue_datetime(data_table):
    """Возвращает запись с просроченными датой и временем."""

    field = DataField.objects.create(
        table=data_table,
        name="due_datetime",
        label="Срок выполнения",
        field_type="datetime",
        settings={"deadline": {"enabled": True}},
    )

    overdue_datetime = timezone.now() - timedelta(hours=1)

    record = DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Просроченная запись",
            "quantity": 10,
            field.name: overdue_datetime.isoformat(),
        },
    )

    result = get_overdue_records(data_table)

    assert len(result) == 1
    assert result[0]["record"] == record
    assert result[0]["overdue_fields"] == [
        {
            "name": field.name,
            "label": field.label,
            "value": overdue_datetime.isoformat(),
        }
    ]


def test_get_overdue_records_ignores_future_datetime(data_table):
    """Не возвращает запись с будущими датой и временем."""

    field = DataField.objects.create(
        table=data_table,
        name="due_datetime",
        label="Срок выполнения",
        field_type="datetime",
        settings={"deadline": {"enabled": True}},
    )

    future_datetime = timezone.now() + timedelta(hours=1)

    DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Будущая запись",
            "quantity": 10,
            field.name: future_datetime.isoformat(),
        },
    )

    result = get_overdue_records(data_table)

    assert result == []


def test_get_overdue_records_ignores_invalid_date_value(data_table):
    """Игнорирует некорректное значение даты."""

    field = DataField.objects.create(
        table=data_table,
        name="due_date",
        label="Срок",
        field_type="date",
        settings={"deadline": {"enabled": True}},
    )

    DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Запись с некорректной датой",
            "quantity": 10,
            field.name: "invalid-date",
        },
    )

    result = get_overdue_records(data_table)

    assert result == []


def test_get_overdue_records_ignores_invalid_datetime_value(data_table):
    """Игнорирует некорректное значение даты и времени."""

    field = DataField.objects.create(
        table=data_table,
        name="due_datetime",
        label="Срок выполнения",
        field_type="datetime",
        settings={"deadline": {"enabled": True}},
    )

    DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Запись с некорректным временем",
            "quantity": 10,
            field.name: "invalid-datetime",
        },
    )

    result = get_overdue_records(data_table)

    assert result == []


def test_get_overdue_records_returns_multiple_overdue_fields(data_table):
    """Возвращает все просроченные поля одной записи."""

    date_field = DataField.objects.create(
        table=data_table,
        name="due_date",
        label="Срок",
        field_type="date",
        settings={"deadline": {"enabled": True}},
    )

    datetime_field = DataField.objects.create(
        table=data_table,
        name="due_datetime",
        label="Время выполнения",
        field_type="datetime",
        settings={"deadline": {"enabled": True}},
    )

    overdue_date = timezone.localdate() - timedelta(days=1)
    overdue_datetime = timezone.now() - timedelta(hours=1)

    record = DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Просроченная запись",
            "quantity": 10,
            date_field.name: overdue_date.isoformat(),
            datetime_field.name: overdue_datetime.isoformat(),
        },
    )

    result = get_overdue_records(data_table)

    assert len(result) == 1
    assert result[0]["record"] == record
    assert result[0]["overdue_fields"] == [
        {
            "name": date_field.name,
            "label": date_field.label,
            "value": overdue_date.isoformat(),
        },
        {
            "name": datetime_field.name,
            "label": datetime_field.label,
            "value": overdue_datetime.isoformat(),
        },
    ]


def test_get_overdue_records_returns_only_overdue_records(data_table):
    """Возвращает только записи с просроченными дедлайнами."""

    field = DataField.objects.create(
        table=data_table,
        name="due_date",
        label="Срок",
        field_type="date",
        settings={"deadline": {"enabled": True}},
    )

    overdue_date = timezone.localdate() - timedelta(days=1)
    future_date = timezone.localdate() + timedelta(days=1)

    overdue_record = DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Просроченная запись",
            "quantity": 10,
            field.name: overdue_date.isoformat(),
        },
    )

    DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Актуальная запись",
            "quantity": 20,
            field.name: future_date.isoformat(),
        },
    )

    result = get_overdue_records(data_table)

    assert len(result) == 1
    assert result[0]["record"] == overdue_record


def test_get_overdue_records_handles_naive_datetime(data_table):
    """Корректно обрабатывает datetime без часового пояса."""

    field = DataField.objects.create(
        table=data_table,
        name="due_datetime",
        label="Срок выполнения",
        field_type="datetime",
        settings={"deadline": {"enabled": True}},
    )

    overdue_datetime = timezone.localtime() - timedelta(hours=1)
    naive_datetime = overdue_datetime.replace(tzinfo=None)

    record = DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Запись с наивным временем",
            "quantity": 10,
            field.name: naive_datetime.isoformat(),
        },
    )

    result = get_overdue_records(data_table)

    assert len(result) == 1
    assert result[0]["record"] == record


def test_get_overdue_records_ignores_empty_date_value(data_table):
    """Пустое значение даты не считается просроченным."""

    field = DataField.objects.create(
        table=data_table,
        name="deadline",
        label="Срок",
        field_type="date",
        settings={"deadline": {"enabled": True}},
    )

    DataRecord.objects.create(
        table=data_table,
        values={field.name: None},
    )

    assert get_overdue_records(data_table) == []
