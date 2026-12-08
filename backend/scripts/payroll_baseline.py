"""Payroll baseline: fixed inputs run through the payroll services, printed as JSON.

Run from backend/ on the old code, save the output as docs/migration/payroll_baseline.json,
and run again after each payroll change. Any difference is a regression, not a baseline edit.

    TEST_DATABASE_URL=postgresql+asyncpg://localhost:5432/oc_hq_test \
        .venv/bin/python scripts/payroll_baseline.py > ../docs/migration/payroll_baseline.json

The database name must end in `_test`. Every table is truncated first, as the test suite does.
Random ids and timestamps are removed from the output so that runs can be diffed.
"""

import asyncio
import contextlib
import json
import os
import sys
from datetime import date, datetime, time, timezone
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))
os.environ.setdefault("REFRESH_TOKEN_COOKIE_SECURE", "false")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")

from sqlalchemy import select, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.database import Base  # noqa: E402
from app.core.framework.models.auth import User  # noqa: E402
from app.core.loader import load_modules  # noqa: E402
from app.entities import load_all_entities  # noqa: E402
from app.infrastructure.database.repositories.entity_repository import register_core_models  # noqa: E402
from app.modules.payroll.calculations import calculate_payroll  # noqa: E402
from app.modules.payroll.core_service import PayrollCoreService  # noqa: E402
from app.modules.payroll.models import PayrollPeriod, PayrollRun, Payslip, PayslipLine, TimePunch  # noqa: E402
from app.modules.project_tasks.models import Task, TaskAssignment  # noqa: E402

DATABASE_URL = os.getenv("TEST_DATABASE_URL", "postgresql+asyncpg://localhost:5432/oc_hq_test")
ACTOR = "baseline-hr-actor"
PERIOD = "baseline-period-mar-01-14"
ZONE = ZoneInfo(settings.PAYROLL_TIMEZONE)
EMP_A = "baseline-emp-a"
EMP_B = "baseline-emp-b"
EMP_C = "baseline-emp-c"
TASK_B1 = "baseline-task-b1"
TASK_B2 = "baseline-task-b2"
TASK_C1 = "baseline-task-c1"
TASK_C2 = "baseline-task-c2"
TASK_OLD = "baseline-task-old"

# Ids and timestamps are removed from the output; these keys carry no business value.
DROP_KEYS = {"id", "payroll_period_id", "payroll_run_id", "payslip_id", "reference_id",
             "locked_at", "adjustment_ids", "employee_name"}


def d(month: int, day: int) -> date:
    return date(2026, month, day)


def local(day: date, clock: str | None) -> datetime | None:
    if clock is None:
        return None
    return datetime.combine(day, time.fromisoformat(clock), tzinfo=ZONE).astimezone(timezone.utc)


def scrub(value):
    if isinstance(value, dict):
        return {k: scrub(v) for k, v in value.items() if k not in DROP_KEYS}
    if isinstance(value, list):
        return [scrub(v) for v in value]
    if isinstance(value, Decimal):
        return str(value)
    return value


def line_view(lines) -> list[dict]:
    rows = []
    for line in lines:
        get = line.get if isinstance(line, dict) else (lambda k, _l=line: getattr(_l, k))
        rows.append({
            "line_type": get("line_type"),
            "source": get("source"),
            "description": get("description"),
            "amount": str(get("amount")),
            "reference_type": get("reference_type"),
        })
    return sorted(rows, key=lambda r: (r["line_type"], r["source"], r["description"], r["amount"]))


def draft_view(computed) -> dict:
    return {
        "rates": {k: str(v) for k, v in computed.rates.items()},
        "gross_pay": str(computed.gross_pay),
        "total_deductions": str(computed.total_deductions),
        "net_pay": str(computed.net_pay),
        "lines": line_view(computed.lines),
        "daily_summary": scrub(computed.dtr_daily),
        "anomalies": scrub(computed.anomalies),
    }


def pure_view(computed) -> dict:
    return {
        "rates": {k: str(v) for k, v in computed.rates.items()},
        "gross_pay": str(computed.gross_pay),
        "total_deductions": str(computed.total_deductions),
        "net_pay": str(computed.net_pay),
        "lines": line_view(computed.lines),
        "daily_summary": scrub(computed.dtr_daily),
        "anomalies": scrub(computed.anomalies),
    }


def pure_calculations() -> dict:
    utc = timezone.utc
    monthly = calculate_payroll(
        is_monthly=True,
        base_rate=Decimal("12345.67"),
        rate_divisor=313,
        hours_per_day=Decimal("8"),
        start_date=d(3, 1),
        end_date=d(3, 14),
        punches=[
            {"work_date": d(3, 2), "punch_in": datetime(2026, 3, 2, 1, 20, tzinfo=utc),
             "punch_out": datetime(2026, 3, 2, 10, 5, tzinfo=utc)},
            {"work_date": d(3, 3), "punch_in": datetime(2026, 3, 3, 1, 0, tzinfo=utc),
             "punch_out": None},
        ],
        adjustments=[
            {"id": "pa1", "work_date": d(3, 4), "adjustment_type": "mark_absent", "minutes": None,
             "reason": "Leave", "punch_in_override": None, "punch_out_override": None},
        ],
        tasks=[],
        overrides=[],
        timezone_name=settings.PAYROLL_TIMEZONE,
    )
    task_based = calculate_payroll(
        is_monthly=False,
        base_rate=None,
        start_date=d(3, 1),
        end_date=d(3, 14),
        punches=[],
        adjustments=[],
        tasks=[{"id": "pt1", "amount": Decimal("123.45"), "description": "Deliverable"}],
        overrides=[{"id": "po1", "line_type": "deduction", "amount": Decimal("10.005"),
                    "description": "Fee", "override_reason": "Fee"}],
        timezone_name=settings.PAYROLL_TIMEZONE,
    )
    return {"full_time_rounding": pure_view(monthly), "task_only_with_override": pure_view(task_based)}


def make_user(user_id: str, name: str, *, monthly: bool, task_based: bool, base_rate=None) -> User:
    return User(
        id=user_id, username=user_id, email=f"{user_id}@example.test", full_name=name,
        hashed_password="unused", is_active=True, is_monthly=monthly, is_task_based=task_based,
        base_rate=base_rate, rate_divisor=313, hours_per_day=Decimal("8.00"),
    )


def punch(employee_id: str, day: date, clock_in: str, clock_out: str | None) -> TimePunch:
    return TimePunch(
        id=f"baseline-punch-{employee_id}-{day.isoformat()}", employee_id=employee_id,
        punch_in=local(day, clock_in), punch_out=local(day, clock_out),
        work_date=day, source="employee", created_by=ACTOR,
    )


def seed_rows() -> list:
    period = PayrollPeriod(
        id=PERIOD, label="Baseline March 1-14", period_type="bi_monthly",
        start_date=d(3, 1), end_date=d(3, 14), cutoff=d(3, 14), pay_date=d(3, 14), status="OPEN",
    )
    actor = make_user(ACTOR, "Baseline HR", monthly=False, task_based=False)
    emp_a = make_user(EMP_A, "Full Time With DTR Review", monthly=True, task_based=False, base_rate=Decimal("30000.00"))
    emp_b = make_user(EMP_B, "Full Time Without Punches", monthly=True, task_based=False, base_rate=Decimal("25000.50"))
    emp_c = make_user(EMP_C, "Task Only Contractor", monthly=False, task_based=True)
    punches = [
        punch(EMP_A, d(3, 2), "09:00", "18:00"),
        punch(EMP_A, d(3, 3), "09:20", "18:30"),
        punch(EMP_A, d(3, 4), "09:00", "17:15"),
        punch(EMP_A, d(3, 6), "09:00", "18:00"),
        punch(EMP_A, d(3, 7), "09:00", None),
        punch(EMP_A, d(3, 9), "10:00", "19:00"),
        punch(EMP_A, d(3, 10), "09:00", "18:00"),
        punch(EMP_A, d(3, 11), "09:30", "18:00"),
        punch(EMP_A, d(3, 13), "09:00", "18:00"),
        punch(EMP_A, d(3, 14), "09:00", "18:00"),
    ]
    tasks = [
        Task(id=TASK_B1, title="Monthly report", status="approved", pay_amount=Decimal("500.00"),
             approved_by=ACTOR, approved_at=datetime(2026, 3, 10, 12, tzinfo=timezone.utc)),
        Task(id=TASK_B2, title="Duplicate report", status="approved", pay_amount=Decimal("150.75"),
             approved_by=ACTOR, approved_at=datetime(2026, 3, 11, 12, tzinfo=timezone.utc)),
        Task(id=TASK_C1, title="Website build", status="approved", pay_amount=Decimal("250.00"),
             approved_by=ACTOR, approved_at=datetime(2026, 3, 10, 12, tzinfo=timezone.utc)),
        Task(id=TASK_C2, title="Client hold deliverable", status="approved", pay_amount=Decimal("123.45"),
             approved_by=ACTOR, approved_at=datetime(2026, 3, 12, 12, tzinfo=timezone.utc)),
        Task(id=TASK_OLD, title="Before the period", status="approved", pay_amount=Decimal("99.00"),
             approved_by=ACTOR, approved_at=datetime(2026, 2, 20, 12, tzinfo=timezone.utc)),
    ]
    assignments = [
        TaskAssignment(id=f"baseline-assign-{task.id}", task_id=task.id, user_id=user_id,
                       assigned_by=ACTOR, assigned_at=datetime(2026, 3, 1), is_active=True, status="active")
        for task, user_id in (
            (tasks[0], EMP_B), (tasks[1], EMP_B), (tasks[2], EMP_C), (tasks[3], EMP_C), (tasks[4], EMP_C),
        )
    ]
    return [period, actor, emp_a, emp_b, emp_c, *punches, *tasks, *assignments]


DTR_ADJUSTMENTS = [
    {"work_date": d(3, 6), "adjustment_type": "mark_absent", "reason": "Unpaid leave confirmed"},
    {"work_date": d(3, 9), "adjustment_type": "approve_overtime", "minutes": 30, "reason": "Client call after hours"},
    {"work_date": d(3, 10), "adjustment_type": "add_minutes", "minutes": 15, "reason": "Badge reader lag"},
    {"work_date": d(3, 11), "adjustment_type": "add_minutes", "minutes": 10, "reason": "Badge reader lag"},
    {"work_date": d(3, 12), "adjustment_type": "mark_present", "reason": "Field visit"},
    {"work_date": d(3, 13), "adjustment_type": "set_punch",
     "punch_in": datetime(2026, 3, 13, 9, 0), "punch_out": datetime(2026, 3, 13, 17, 0),
     "reason": "Left early, approved"},
    {"work_date": d(3, 14), "adjustment_type": "deduct_minutes", "minutes": 30, "reason": "Partial half day"},
]


async def attempt(log: list, name: str, awaitable):
    try:
        result = await awaitable
        log.append({"op": name, "ok": True})
        return result
    except Exception as exc:  # the baseline records every rejection, whatever its type
        log.append({"op": name, "error": type(exc).__name__, "message": str(exc)})
        return None


async def truncate_all(conn) -> None:
    tables = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)
    await conn.execute(text(f"TRUNCATE {tables} CASCADE"))


async def run_scenario(session_maker) -> dict:
    log: list[dict] = []
    views: dict = {}
    async with session_maker() as db:
        db.add_all(seed_rows())
        await db.commit()

        runs = await PayrollCoreService.lock_period(db, PERIOD, ACTOR)
        run_by = {run.employee_id: run for run in runs}
        run_a, run_b, run_c = run_by[EMP_A].id, run_by[EMP_B].id, run_by[EMP_C].id
        views["period_status_after_lock"] = (await db.get(PayrollPeriod, PERIOD)).status

        for employee_id, run_id in ((EMP_A, run_a), (EMP_B, run_b), (EMP_C, run_c)):
            _, _, _, _, _, _, computed = await PayrollCoreService.get_run(db, run_id)
            views[f"draft_before_review:{employee_id}"] = draft_view(computed)

        await attempt(log, "dtr_adjustment_short_reason", PayrollCoreService.add_dtr_adjustment(
            db, run_a, ACTOR,
            {"work_date": d(3, 5), "adjustment_type": "mark_present", "reason": "x"},
        ))
        for adjustment in DTR_ADJUSTMENTS:
            await attempt(log, f"dtr_adjustment:{adjustment['adjustment_type']}:{adjustment['work_date']}",
                          PayrollCoreService.add_dtr_adjustment(db, run_a, ACTOR, adjustment))
        await attempt(log, "approve_run_before_dtr", PayrollCoreService.approve_run(db, run_a, ACTOR))
        await attempt(log, "approve_dtr_without_acknowledgement",
                      PayrollCoreService.approve_dtr(db, run_a, ACTOR, False, None))
        await attempt(log, "approve_dtr", PayrollCoreService.approve_dtr(
            db, run_a, ACTOR, True, "Open punch on March 7 reviewed with the employee"))
        await attempt(log, "add_override_short_reason", PayrollCoreService.add_override(
            db, run_a, ACTOR, {"line_type": "deduction", "description": "Loan", "amount": Decimal("100.00"), "reason": "x"}))
        await attempt(log, "add_override", PayrollCoreService.add_override(
            db, run_a, ACTOR, {"line_type": "deduction", "description": "Salary loan",
                               "amount": Decimal("100.00"), "reason": "Loan schedule"}))
        _, _, _, _, _, _, computed = await PayrollCoreService.get_run(db, run_a)
        views[f"draft_after_review:{EMP_A}"] = draft_view(computed)

        await attempt(log, "set_tasks_employee_b", PayrollCoreService.set_tasks(db, run_b, ACTOR, [
            {"task_id": TASK_B1, "included": True, "reason": "Delivered on schedule"},
            {"task_id": TASK_B2, "included": False, "reason": "Duplicate of prior report"},
        ]))
        await attempt(log, "approve_dtr_employee_b", PayrollCoreService.approve_dtr(db, run_b, ACTOR, False, None))
        await attempt(log, "approve_run_employee_b", PayrollCoreService.approve_run(db, run_b, ACTOR))

        await attempt(log, "set_tasks_employee_c", PayrollCoreService.set_tasks(db, run_c, ACTOR, [
            {"task_id": TASK_C1, "included": True, "reason": "Accepted"},
            {"task_id": TASK_C2, "included": False, "reason": "Client hold"},
        ]))
        await attempt(log, "approve_run_employee_a", PayrollCoreService.approve_run(db, run_a, ACTOR))
        await attempt(log, "approve_run_employee_c", PayrollCoreService.approve_run(db, run_c, ACTOR))
        await attempt(log, "carry_over_short_reason", PayrollCoreService.carry_over(
            db, run_c, TASK_C2, ACTOR, "x"))
        await attempt(log, "carry_over_excluded_task", PayrollCoreService.carry_over(
            db, run_c, TASK_C2, ACTOR, "Released to next period"))

        await attempt(log, "approve_period", PayrollCoreService.approve_period(db, PERIOD, ACTOR))
        views["period_status_after_approve"] = (await db.get(PayrollPeriod, PERIOD)).status
        await attempt(log, "mark_paid", PayrollCoreService.mark_paid(db, PERIOD, ACTOR))
        views["period_status_after_paid"] = (await db.get(PayrollPeriod, PERIOD)).status

        await attempt(log, "lock_paid_period", PayrollCoreService.lock_period(db, PERIOD, ACTOR))
        await attempt(log, "adjust_approved_run", PayrollCoreService.add_dtr_adjustment(
            db, run_a, ACTOR, {"work_date": d(3, 2), "adjustment_type": "mark_present", "reason": "Too late"}))
        await attempt(log, "override_approved_run", PayrollCoreService.add_override(
            db, run_a, ACTOR, {"line_type": "earning", "description": "Late bonus",
                               "amount": Decimal("100.00"), "reason": "Approved correction"}))

        for employee_id, run_id in ((EMP_A, run_a), (EMP_B, run_b), (EMP_C, run_c)):
            run = await db.get(PayrollRun, run_id)
            slip = await db.scalar(select(Payslip).where(Payslip.payroll_run_id == run_id))
            slip_lines = (await db.scalars(select(PayslipLine).where(PayslipLine.payslip_id == slip.id))).all()
            views[f"payslip:{employee_id}"] = {
                "run_status": run.status,
                "dtr_status": run.dtr_status,
                "base_rate_snapshot": str(run.base_rate_snapshot) if run.base_rate_snapshot is not None else None,
                "gross_pay": str(slip.gross_pay),
                "total_deductions": str(slip.total_deductions),
                "net_pay": str(slip.net_pay),
                "lines": line_view(slip_lines),
                "snapshot": scrub(slip.snapshot),
            }

        for task_id in (TASK_B1, TASK_B2, TASK_C1, TASK_C2, TASK_OLD):
            task = await db.get(Task, task_id)
            views[f"task:{task_id}"] = {
                "status": task.status,
                "payroll_period_id": task.payroll_period_id,
                "has_payslip": task.payslip_id is not None,
            }

        employee_a = await db.get(User, EMP_A)
        employee_a.base_rate = Decimal("50000.00")
        await db.commit()
        _, _, _, _, _, _, recomputed = await PayrollCoreService.get_run(db, run_a)
        views["net_after_live_rate_change"] = str(recomputed.net_pay)

    return {"period": views, "steps": log}


async def main() -> None:
    if not make_url(DATABASE_URL).database.endswith("_test"):
        raise SystemExit("TEST_DATABASE_URL must name a disposable database ending in '_test'")
    with contextlib.redirect_stdout(sys.stderr):
        load_modules()
        load_all_entities()
        register_core_models()
    engine = create_async_engine(DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await truncate_all(conn)
    session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    result = {"pure_calculations": pure_calculations(), **(await run_scenario(session_maker))}
    await engine.dispose()
    print(json.dumps(result, indent=2, sort_keys=True, default=str))


if __name__ == "__main__":
    asyncio.run(main())
