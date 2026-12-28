"""Upsert task types and their default_rate from the rate card.

Manual run only. This is not a migration and is not part of tests or CI.
Names are matched ignoring case and punctuation. Rows that exist get their
default_rate updated; rows that are missing are inserted (unit per_task,
approval required, link submission, or text submission for captions and
articles). The dry run prints UPDATE or INSERT for each row — review it
before applying, especially in production:

    cd backend && .venv/bin/python -m scripts.seed_task_type_default_rates
    cd backend && .venv/bin/python -m scripts.seed_task_type_default_rates --apply
"""

import argparse
import asyncio
import re
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select

from app.core.database import async_session_maker
from app.modules.project_tasks.models import TaskType

TEXT_SUBMISSION = {"PR - NORMAL CAPTION", "PR - LONG CAPTION", "PR - FEATURE ARTICLE"}

RATE_CARD = {
    "FULL SONG": 500,
    "REELS": 300,
    "POSTER (SIMPLE)": 200,
    "POSTER (MULTIPLE REV)": 500,
    "PHOTO - MANIPULATION/EDITS": 500,
    "AVP- NEW": 1500,
    "AVP/MV- MAJOR REVISION (UP TO 10 REV)": 1000,
    "AVP/MV - MINOR REVISION (UP TO 5 REV)": 500,
    "LYRIC / PREFORMANCE VIDEO": 3500,
    "SET ASSISTANT": 500,
    "SHOOTER INTERNAL (INDOOR)": 1500,
    "SHOOTER INTERNAL (OUTDOOR)": 2000,
    "HIGHLIGHTS": 500,
    "PODCAST SHOOT": 3500,
    "PODCAST EDIT": 3000,
    "PODCAST 10 REELS": 3000,
    "PODCAST 10 REELS (OH MY CHIKA)": 3000,
    "PITCH DECK - NEW": 1500,
    "PITCH DECK - REVISION": 200,
    "LOGO": 1500,
    "PR - NORMAL CAPTION": 35,
    "PR - LONG CAPTION": 50,
    "PR - FEATURE ARTICLE": 200,
    "PR - CAROUSEL LAYOUT": 200,
    "PR - POSTER": 150,
    "PR - VIDEO EDIT": 350,
    "AUDIO REVISIONS": 100,
}


def normalize(value: str) -> str:
    return re.sub(r"[^A-Z0-9]+", " ", value.upper()).strip()


async def seed(apply: bool) -> None:
    async with async_session_maker() as db:
        task_types = (
            await db.scalars(select(TaskType).where(TaskType.superseded_by.is_(None)))
        ).all()
        by_name = {normalize(task_type.name): task_type for task_type in task_types if task_type.name}
        for name, rate in RATE_CARD.items():
            task_type = by_name.get(normalize(name))
            if task_type is None:
                print(f"INSERT {name}: default_rate {rate}")
                if apply:
                    db.add(
                        TaskType(
                            id=str(uuid4()),
                            name=name,
                            unit="per_task",
                            requires_approval=True,
                            submission_mode="text" if name in TEXT_SUBMISSION else "link",
                            default_rate=Decimal(rate),
                        )
                    )
                continue
            print(f"UPDATE {task_type.name}: {task_type.default_rate} -> {rate}")
            if apply:
                task_type.default_rate = Decimal(rate)
        if apply:
            await db.commit()
            print("Applied.")
        else:
            print("Dry run. Pass --apply to write.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true", help="write the rates to the database")
    asyncio.run(seed(parser.parse_args().apply))


if __name__ == "__main__":
    main()
