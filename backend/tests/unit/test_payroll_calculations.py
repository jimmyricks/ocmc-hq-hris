from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.core.exceptions import ConflictError
from app.modules.payroll.calculations import calculate_payroll, money
from app.modules.payroll.core_service import PERIOD_TRANSITIONS, transition


START = date(2026, 3, 1)
END = date(2026, 3, 31)
BASE_RATE = Decimal("31300.00")


def punches_for_period():
    punches = []
    current = START
    while current <= END:
        if current.weekday() < 6:
            punches.append({
                "work_date": current,
                "punch_in": datetime.combine(current, time(9), timezone.utc),
                "punch_out": datetime.combine(current, time(17), timezone.utc),
            })
        current += timedelta(days=1)
    return punches


def calculate(punches=None, adjustments=None, tasks=None, overrides=None, is_monthly=True, base_rate=BASE_RATE):
    return calculate_payroll(
        is_monthly=is_monthly,
        base_rate=base_rate,
        rate_divisor=313,
        hours_per_day=Decimal("8"),
        start_date=START,
        end_date=END,
        punches=punches if punches is not None else punches_for_period(),
        adjustments=adjustments or [],
        tasks=tasks or [],
        overrides=overrides or [],
        shift_start=time(9),
        shift_end=time(17),
        timezone_name="UTC",
    )


def test_full_period_without_absences_pays_half_monthly_base():
    result = calculate()
    assert result.gross_pay == Decimal("15650.00")
    assert result.net_pay == Decimal("15650.00")
    assert result.rates["daily_rate"] == Decimal("1200")


def test_absence_deducts_one_daily_rate():
    punches = punches_for_period()
    punches = [punch for punch in punches if punch["work_date"] != date(2026, 3, 2)]
    result = calculate(punches=punches)
    assert result.gross_pay == Decimal("14450.00")
    assert any(line["source"] == "absence" for line in result.lines)


def test_late_and_undertime_use_hourly_rate():
    punches = punches_for_period()
    punches[0] = {
        "work_date": date(2026, 3, 2),
        "punch_in": datetime(2026, 3, 2, 9, 30, tzinfo=timezone.utc),
        "punch_out": datetime(2026, 3, 2, 16, tzinfo=timezone.utc),
    }
    result = calculate(punches=punches)
    assert result.gross_pay == Decimal("15425.00")
    assert {line["source"] for line in result.lines}.issuperset({"late", "undertime"})


def test_overtime_is_unpaid_until_explicitly_approved():
    punches = punches_for_period()
    punches[0] = {
        "work_date": date(2026, 3, 2),
        "punch_in": datetime(2026, 3, 2, 9, tzinfo=timezone.utc),
        "punch_out": datetime(2026, 3, 2, 18, tzinfo=timezone.utc),
    }
    unpaid = calculate(punches=punches)
    approved = calculate(
        punches=punches,
        adjustments=[{
            "work_date": date(2026, 3, 2),
            "adjustment_type": "approve_overtime",
            "minutes": 60,
            "reason": "Approved overtime",
        }],
    )
    assert unpaid.net_pay == Decimal("15650.00")
    assert approved.net_pay == Decimal("15837.50")


def test_part_time_pay_is_limited_to_approved_task_amounts():
    result = calculate(
        is_monthly=False,
        base_rate=None,
        punches=[],
        tasks=[
            {"id": "task-1", "amount": Decimal("100.25")},
            {"id": "task-2", "amount": Decimal("200.75")},
        ],
    )
    assert result.gross_pay == Decimal("301.00")
    assert result.net_pay == Decimal("301.00")
    assert all(line["source"] == "task" for line in result.lines)


def test_override_deduction_is_a_positive_line_with_deduction_sign():
    result = calculate(overrides=[{
        "id": "override-1",
        "line_type": "deduction",
        "description": "Equipment charge",
        "amount": Decimal("50.25"),
        "override_reason": "Approved payroll correction",
    }])
    assert result.total_deductions == Decimal("50.25")
    assert result.net_pay == Decimal("15599.75")


def test_set_punch_replaces_open_punch_and_clears_anomaly():
    day = date(2026, 3, 2)
    punches = [p for p in punches_for_period() if p["work_date"] != day]
    punches.append({"work_date": day, "punch_in": datetime.combine(day, time(9), timezone.utc), "punch_out": None})
    assert calculate(punches=punches).anomalies == [{"work_date": "2026-03-02", "code": "open_punch"}]
    adjustment = {
        "id": "adj-set-punch", "work_date": day, "adjustment_type": "set_punch", "minutes": None,
        "reason": "Badge out missed", "punch_in_override": datetime.combine(day, time(9), timezone.utc),
        "punch_out_override": datetime.combine(day, time(17), timezone.utc),
    }
    result = calculate(punches=punches, adjustments=[adjustment])
    assert result.anomalies == []
    assert result.gross_pay == Decimal("15650.00")


def test_money_rounds_half_up_to_two_decimal_places():
    assert money(Decimal("1.005")) == Decimal("1.01")


@pytest.mark.parametrize(
    ("start", "target"),
    [
        ("OPEN", "LOCKED"),
        ("LOCKED", "IN_REVIEW"),
        ("IN_REVIEW", "APPROVED"),
        ("APPROVED", "PAID"),
    ],
)
def test_period_transition_accepts_only_next_state(start, target):
    period = SimpleNamespace(status=start, last_modified_by=None)
    transition(period, target, "hr-user")
    assert period.status == target
    assert period.last_modified_by == "hr-user"


def test_period_transition_rejects_skipping_states():
    with pytest.raises(ConflictError):
        transition(SimpleNamespace(status="OPEN", last_modified_by=None), "APPROVED", "hr-user")


@pytest.mark.parametrize(
    ("start", "target"),
    [
        (start, target)
        for start, allowed in PERIOD_TRANSITIONS.items()
        for target in PERIOD_TRANSITIONS
        if target not in allowed
    ],
)
def test_period_transition_rejects_every_illegal_state_change(start, target):
    period = SimpleNamespace(status=start, last_modified_by=None)
    with pytest.raises(ConflictError):
        transition(period, target, "hr-user")
    assert period.status == start
