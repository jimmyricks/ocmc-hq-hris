from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.api.app.payroll_runs import EmployeeProfileIn


def profile(**overrides):
    data = {"is_monthly": False, "is_task_based": True}
    return EmployeeProfileIn(**{**data, **overrides})


@pytest.mark.parametrize(
    "overrides",
    [
        {"is_monthly": True, "is_task_based": False, "base_rate": Decimal("30000")},
        {"is_monthly": True, "is_task_based": True, "base_rate": Decimal("30000")},
        {"is_monthly": False, "is_task_based": True},
    ],
)
def test_pay_profile_accepts_monthly_task_or_both(overrides):
    accepted = profile(**overrides)
    assert (accepted.is_monthly, accepted.is_task_based) == (
        overrides["is_monthly"],
        overrides["is_task_based"],
    )


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"is_monthly": False, "is_task_based": False}, "Choose at least one pay type"),
        ({"is_monthly": True, "is_task_based": False}, "require a positive monthly base rate"),
        ({"is_monthly": False, "is_task_based": True, "base_rate": Decimal("500")}, "cannot have a base rate"),
    ],
)
def test_pay_profile_rejects_inconsistent_pay_types(overrides, message):
    with pytest.raises(ValidationError, match=message):
        profile(**overrides)
