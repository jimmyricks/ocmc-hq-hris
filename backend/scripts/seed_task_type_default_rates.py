"""Upsert task types and their default_rate from the rate card.

Manual run only. This is not a migration and is not part of tests or CI.
Names are matched ignoring case and punctuation. Rows that exist get their
default_rate updated; rows that are missing are inserted (unit per_deliverable,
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

TEXT_SUBMISSION = {"PR - Normal Caption", "PR - Long Caption", "PR - Feature Article"}

RATE_CARD = {
    "Full Song": 500,
    "Reel": 300,
    "Posters": 300,
    "Photo - Manipulation/Edits": 500,
    "AVP/MV": 1500,
    "Lyric / Performance Video": 3500,
    "Set Assistant": 500,
    "Shooter Internal (Indoor)": 1500,
    "Shooter Internal (Outdoor)": 2000,
    "Highlights": 500,
    "Podcast Shoot": 3500,
    "Podcast Edit": 3000,
    "Podcast (10 Reels Package)": 3000,
    "Pitch Deck": 1500,
    "Mixing + Mastering": 2000,
    "Logo": 1500,
    "PR - Normal Caption": 35,
    "PR - Long Caption": 50,
    "PR - Feature Article": 200,
    "PR - Carousel Layout": 200,
    "PR - Video Edit": 350,
    "Audio Revisions": 100,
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
                            unit="per_deliverable",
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
