from sqlalchemy import CheckConstraint

from sentinelops_api.models import Service


def test_service_model_registers_expected_table() -> None:
    table = Service.__table__

    assert table.name == "services"
    assert set(table.columns.keys()) == {
        "id",
        "name",
        "url",
        "check_interval_seconds",
        "is_active",
        "created_at",
        "updated_at",
    }
    assert table.primary_key.columns.keys() == ["id"]

    check_constraints = {
        constraint.name
        for constraint in table.constraints
        if isinstance(constraint, CheckConstraint)
    }
    assert "ck_services_check_interval_minimum" in check_constraints
    assert table.c.check_interval_seconds.server_default is not None
    assert table.c.is_active.server_default is not None
