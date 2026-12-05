"""Pure Decimal payroll calculations; persistence and authorization stay in services."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any
from zoneinfo import ZoneInfo

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def money(value: Any) -> Decimal:
    amount = Decimal(str(value or 0))
    if not amount.is_finite():
        raise ValueError("Payroll amounts must be finite decimals")
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def period_dates(start: date, end: date, work_week: tuple[int, ...] = (0, 1, 2, 3, 4, 5)) -> list[date]:
    """Return configured working dates (Monday is 0); holidays are a next-sprint hook."""
    days = []
    current = start
    while current <= end:
        if current.weekday() in work_week:
            days.append(current)
        current += timedelta(days=1)
    # TODO next sprint: leave/holiday rules.
    return days


@dataclass(frozen=True)
class PayrollComputation:
    lines: list[dict[str, Any]]
    gross_pay: Decimal
    total_deductions: Decimal
    net_pay: Decimal
    dtr_daily: list[dict[str, Any]]
    anomalies: list[dict[str, Any]]
    rates: dict[str, Decimal]


def calculate_payroll(
    *,
    is_monthly: bool,
    base_rate: Decimal | str | None,
    rate_divisor: int = 313,
    hours_per_day: Decimal | str = Decimal("8"),
    start_date: date,
    end_date: date,
    punches: list[dict[str, Any]],
    adjustments: list[dict[str, Any]],
    tasks: list[dict[str, Any]],
    overrides: list[dict[str, Any]] = (),
    shift_start: time = time(9, 0),
    shift_end: time = time(18, 0),
    grace_minutes: int = 0,
    overtime_multiplier: Decimal = Decimal("1.25"),
    timezone_name: str = "Asia/Manila",
    work_week: tuple[int, ...] = (0, 1, 2, 3, 4, 5),
) -> PayrollComputation:
    """Compute rounded lines from immutable period inputs and approved HR adjustments."""
    lines: list[dict[str, Any]] = []
    daily: list[dict[str, Any]] = []
    anomalies: list[dict[str, Any]] = []
    base = money(base_rate) if base_rate is not None else ZERO
    divisor = Decimal(max(1, int(rate_divisor)))
    hours = Decimal(str(hours_per_day))
    daily_rate = base * Decimal(12) / divisor if base else ZERO
    hourly_rate = daily_rate / hours if hours else ZERO
    rates = {"base_rate": base, "daily_rate": daily_rate, "hourly_rate": hourly_rate}

    if is_monthly and base:
        lines.append(_line("earning", "base", "Semi-monthly base pay", money(base / 2)))

    punch_by_day = {p["work_date"]: p for p in punches}
    adjustment_by_day: dict[date, list[dict[str, Any]]] = {}
    for adjustment in adjustments:
        adjustment_by_day.setdefault(adjustment["work_date"], []).append(adjustment)

    absence_days = 0
    late_minutes = 0
    undertime_minutes = 0
    approved_overtime_minutes = 0
    zone = ZoneInfo(timezone_name)
    for work_date in period_dates(start_date, end_date, work_week):
        punch = punch_by_day.get(work_date)
        day_adjustments = adjustment_by_day.get(work_date, [])
        override = next((a for a in reversed(day_adjustments) if a["adjustment_type"] == "set_punch"), None)
        if override:
            punch = {"punch_in": override["punch_in_override"], "punch_out": override["punch_out_override"]}
        kinds = {a["adjustment_type"] for a in day_adjustments}
        day_anomalies: list[str] = []
        if punch and punch.get("punch_in") and not punch.get("punch_out"):
            day_anomalies.append("open_punch")
            anomalies.append({"work_date": work_date.isoformat(), "code": "open_punch"})

        late = undertime = potential_ot = worked = 0
        if punch and punch.get("punch_in") and punch.get("punch_out"):
            punch_in = _as_utc(punch["punch_in"]).astimezone(zone)
            punch_out = _as_utc(punch["punch_out"]).astimezone(zone)
            shift_in = datetime.combine(work_date, shift_start, tzinfo=zone)
            shift_out = datetime.combine(work_date, shift_end, tzinfo=zone)
            worked = max(0, int((punch_out - punch_in).total_seconds() // 60))
            late = max(0, int((punch_in - shift_in).total_seconds() // 60) - grace_minutes)
            undertime = max(0, int((shift_out - punch_out).total_seconds() // 60))
            potential_ot = max(0, int((punch_out - shift_out).total_seconds() // 60))

        add_minutes = sum(int(a.get("minutes") or 0) for a in day_adjustments if a["adjustment_type"] == "add_minutes")
        deduct_minutes = sum(int(a.get("minutes") or 0) for a in day_adjustments if a["adjustment_type"] == "deduct_minutes")
        raw_late = late
        late = max(0, raw_late - add_minutes)
        undertime = max(0, undertime - max(0, add_minutes - raw_late) + deduct_minutes)
        is_absent = "mark_absent" in kinds or (
            is_monthly
            and not punch
            and "mark_present" not in kinds
        )
        if "mark_present" in kinds:
            is_absent = False
        if is_monthly:
            absence_days += int(is_absent)
            late_minutes += late
            undertime_minutes += undertime
            if "approve_overtime" in kinds:
                approved = sum(
                    int(a.get("minutes") or potential_ot)
                    for a in day_adjustments
                    if a["adjustment_type"] == "approve_overtime"
                )
                approved_overtime_minutes += min(potential_ot, approved or potential_ot)
        daily.append({
            "work_date": work_date.isoformat(),
            "punch_in": punch.get("punch_in").isoformat() if punch and punch.get("punch_in") else None,
            "punch_out": punch.get("punch_out").isoformat() if punch and punch.get("punch_out") else None,
            "worked_minutes": worked,
            "late_minutes": late,
            "undertime_minutes": undertime,
            "potential_overtime_minutes": potential_ot,
            "absent": is_absent,
            "anomalies": day_anomalies,
            "adjustments": [
                {
                    "id": item.get("id"),
                    "adjustment_type": item.get("adjustment_type"),
                    "minutes": item.get("minutes"),
                    "reason": item.get("reason"),
                }
                for item in day_adjustments
            ],
        })

    if is_monthly:
        for label, source, amount in (
            ("Absence", "absence", daily_rate * absence_days),
            ("Late", "late", hourly_rate * late_minutes / 60),
            ("Undertime", "undertime", hourly_rate * undertime_minutes / 60),
        ):
            if amount:
                lines.append(_line("deduction", source, label, money(amount)))
        if approved_overtime_minutes:
            lines.append(_line(
                "earning",
                "overtime",
                "Approved overtime",
                money(hourly_rate * overtime_multiplier * approved_overtime_minutes / 60),
            ))

    for task in tasks:
        lines.append(_line(
            "earning", "task", task.get("description") or "Approved task",
            money(task["amount"]), "task", task.get("id"),
        ))
    for override in overrides:
        lines.append(_line(
            override["line_type"], "override", override["description"],
            money(override["amount"]), "override", override.get("id"),
            override.get("override_reason"),
        ))

    earnings = sum((line["amount"] for line in lines if line["line_type"] == "earning"), ZERO)
    attendance_deductions = sum(
        (line["amount"] for line in lines if line["line_type"] == "deduction" and line["source"] in {"absence", "late", "undertime"}),
        ZERO,
    )
    other_deductions = sum(
        (line["amount"] for line in lines if line["line_type"] == "deduction" and line["source"] not in {"absence", "late", "undertime"}),
        ZERO,
    )
    gross = money(earnings - attendance_deductions)
    deductions = money(attendance_deductions + other_deductions)
    return PayrollComputation(
        lines, gross, deductions, money(gross - other_deductions), daily, anomalies, rates
    )


def _line(line_type: str, source: str, description: str, amount: Decimal, reference_type=None, reference_id=None, override_reason=None):
    return {
        "line_type": line_type,
        "source": source,
        "description": description,
        "amount": money(amount),
        "reference_type": reference_type,
        "reference_id": reference_id,
        "override_reason": override_reason,
    }


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
