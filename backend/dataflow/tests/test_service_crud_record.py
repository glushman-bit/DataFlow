import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError

from dataflow.models import DataRecord, DataTable
from dataflow.services.records import create_record, delete_record, update_record


@pytest.mark.django_db
def test_create_record_success(data_table):
    """Проверяет успешное создание записи."""

    user_model = get_user_model()
    user = user_model.objects.create_user(
        username="test_user",
        password="test_password",
    )

    data_table.owner = user
    data_table.save(update_fields=["owner"])

    values = {
        "title": "Покраска деталей",
        "quantity": "25",
        "price": "1500.50",
    }

    record = create_record(user, data_table, values)

    assert record.pk is not None
    assert record.table == data_table
    assert record.values == {
        "title": "Покраска деталей",
        "quantity": 25,
        "price": "1500.50",
    }


@pytest.mark.django_db
def test_create_record_permission_denied(data_table):
    """Проверяет запрет создания записи в чужой таблице."""

    user_model = get_user_model()
    user = user_model.objects.create_user(
        username="another_user",
        password="test_password",
    )

    values = {
        "title": "Покраска деталей",
        "quantity": 25,
        "price": "1500.50",
    }

    with pytest.raises(PermissionDenied):
        create_record(user, data_table, values)


@pytest.mark.django_db
def test_create_record_validation_error(data_table):
    """Проверяет, что некорректные данные не сохраняются."""

    user_model = get_user_model()
    user = user_model.objects.create_user(
        username="validation_user",
        password="test_password",
    )

    data_table.owner = user
    data_table.save(update_fields=["owner"])

    values = {
        "title": "Покраска деталей",
        "quantity": "много",
        "price": "1500.50",
    }

    records_count = data_table.records.count()

    with pytest.raises(ValidationError):
        create_record(user, data_table, values)

    assert data_table.records.count() == records_count


@pytest.mark.django_db
def test_update_record_success(data_table):
    """Проверяет успешное обновление записи."""

    user = data_table.owner

    record = DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Старая заявка",
            "quantity": 5,
            "price": "1000.00",
        },
    )

    updated_record = update_record(
        user=user,
        table_id=data_table.pk,
        record_id=record.pk,
        values={
            "title": "Новая заявка",
            "quantity": "10",
            "price": "2500.50",
        },
    )

    assert updated_record.pk == record.pk
    assert updated_record.values == {
        "title": "Новая заявка",
        "quantity": 10,
        "price": "2500.50",
    }


@pytest.mark.django_db
def test_update_record_validation_error(data_table):
    """Проверяет, что при ошибке валидации запись не изменяется."""

    user = data_table.owner

    record = DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Старая заявка",
            "quantity": 5,
            "price": "1000.00",
        },
    )

    with pytest.raises(ValidationError):
        update_record(
            user=user,
            table_id=data_table.pk,
            record_id=record.pk,
            values={
                "title": "Новая заявка",
                "quantity": "много",
                "price": "2500.50",
            },
        )

    record.refresh_from_db()

    assert record.values == {
        "title": "Старая заявка",
        "quantity": 5,
        "price": "1000.00",
    }


@pytest.mark.django_db
def test_update_record_not_found(data_table):
    """Проверяет запрет обновления записи из чужой таблицы."""

    user_model = get_user_model()
    user = user_model.objects.create_user(
        username="update_user",
        password="test_password",
    )

    record = DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Чужая заявка",
            "quantity": 5,
            "price": "1000.00",
        },
    )

    with pytest.raises(DataTable.DoesNotExist):
        update_record(
            user=user,
            table_id=data_table.pk,
            record_id=record.pk,
            values={
                "title": "Изменённая заявка",
                "quantity": 10,
                "price": "2000.00",
            },
        )


@pytest.mark.django_db
def test_delete_record_success(data_table):
    """Проверяет успешное удаление записи."""

    user = data_table.owner

    record = DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Заявка на удаление",
            "quantity": 5,
            "price": "1000.00",
        },
    )

    record_id = record.pk

    delete_record(
        user=user,
        table_id=data_table.pk,
        record_id=record_id,
    )

    assert not DataRecord.objects.filter(pk=record_id).exists()


@pytest.mark.django_db
def test_delete_record_not_found(data_table):
    """Проверяет запрет удаления записи из чужой таблицы."""

    user_model = get_user_model()
    user = user_model.objects.create_user(
        username="delete_user",
        password="test_password",
    )

    record = DataRecord.objects.create(
        table=data_table,
        values={
            "title": "Чужая заявка",
            "quantity": 5,
            "price": "1000.00",
        },
    )

    with pytest.raises(DataTable.DoesNotExist):
        delete_record(
            user=user,
            table_id=data_table.pk,
            record_id=record.pk,
        )

    assert DataRecord.objects.filter(pk=record.pk).exists()