"""Seed a realistic local development workload.

Creates a non-destructive, idempotent set of active projects, project members,
tasks, assignments, submissions, workflow history, and task rates. The seed is
intended for the local ``oc_hq`` development database so dashboard and task UI
work can be reviewed with production-like density.

Run from backend/:

    .venv/bin/python scripts/seed_dev_workload.py

The script never deletes rows. Rows owned by this seed use deterministic UUIDs,
so re-running updates the same records instead of duplicating them.
"""

import asyncio
import sys
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from sqlalchemy import func, select  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.framework.models.auth import User  # noqa: E402
from app.core.framework.models.infrastructure import WorkflowLedger  # noqa: E402
from app.core.loader import load_modules  # noqa: E402
from app.modules.payroll.models.user_task_rate import UserTaskRate  # noqa: E402
from app.modules.project_tasks.models import (  # noqa: E402
    Project,
    ProjectMember,
    Task,
    TaskAssignment,
    TaskSubmission,
    TaskType,
)

LORENZ = "employee.bahandi.1"
SEED_NAMESPACE = "oc-hq/dev-workload/v1"

PROFILE_NAMES = {
    "employee.bahandi.1": "Lorenz Garcia",
    "employee.bahandi.2": "Jhason Lee",
    "supervisor.bahandi": "Kenneth Tan",
    "employee.oneheart.1": "Iven Rodriguez",
    "employee.oneheart.2": "Earl Santos",
    "supervisor.oneheart": "Roxanne Villanueva",
    "employee.fourthstreet.1": "Jim Navarro",
    "employee.fourthstreet.2": "Mika Reyes",
    "supervisor.fourthstreet": "Jen Cruz",
    "employee.ocmusic.1": "Aria Mendoza",
    "employee.ocmusic.2": "Noel Ramos",
    "supervisor.ocmusic": "Sofia Lim",
}

FALLBACK_TYPE_RATES = {
    "other": Decimal("150.00"),
    "Pitch Deck": Decimal("700.00"),
    "Reel": Decimal("300.00"),
    "Poster": Decimal("250.00"),
    "Caption": Decimal("100.00"),
}

PROJECTS = [
    {
        "key": "midnight-sessions-ep",
        "name": "Midnight Sessions EP",
        "workspace_id": "workspace-bahandi",
        "project_type": "album_ep",
        "manager": "supervisor.bahandi",
        "description": "A five-track EP rollout covering recording, mixing, artwork, and launch content.",
        "color": "#7c3aed",
        "start_offset": -35,
        "end_offset": 45,
        "members": [
            ("supervisor.bahandi", "manager"),
            (LORENZ, "member"),
            ("employee.bahandi.2", "member"),
            ("employee.oneheart.1", "member"),
            ("employee.oneheart.2", "member"),
        ],
        "tasks": [
            ("finalize-harbor-vocal-comp", "Finalize vocal comp for “Harbor Lights”", "FULL SONG", LORENZ, "in_progress", "urgent", -1, "Comp the strongest vocal phrases, clean up breaths, and prepare the performance pass for final mix review.", True),
            ("mix-northbound-reference", "Mix “Northbound” reference pass", "FULL SONG", "employee.bahandi.2", "for_review", "high", 1, "Balance vocals, drums, and synth bass into a reference mix the supervisor can review on studio monitors.", False),
            ("design-ep-cover-typography", "Design EP cover typography", "POSTER (SIMPLE)", LORENZ, "to_do", "high", 3, "Explore two typography directions for the EP cover while keeping the artist name legible at streaming thumbnail size.", False),
            ("cut-ep-teaser", "Cut 30-second EP teaser", "PR - VIDEO EDIT", "employee.oneheart.1", "in_progress", "medium", 2, "Assemble studio footage and title cards into a concise teaser for the release announcement.", False),
            ("prepare-streaming-checklist", "Prepare streaming asset checklist", "other", "employee.bahandi.2", "approved", "medium", -3, "Confirm audio masters, cover artwork dimensions, metadata, and distributor deadlines for the EP release.", False),
        ],
    },
    {
        "key": "harbor-lights-video",
        "name": "Music Video: Harbor Lights",
        "workspace_id": "workspace-bahandi",
        "project_type": "general",
        "manager": "supervisor.bahandi",
        "description": "Post-production and release assets for the Harbor Lights performance video.",
        "color": "#0ea5e9",
        "start_offset": -21,
        "end_offset": 21,
        "members": [
            ("supervisor.bahandi", "manager"),
            (LORENZ, "member"),
            ("employee.bahandi.2", "member"),
            ("employee.oneheart.1", "member"),
        ],
        "tasks": [
            ("grade-performance-footage", "Grade performance footage", "PR - VIDEO EDIT", LORENZ, "for_review", "urgent", 0, "Apply the approved night exterior look, balance skin tones, and export the review cut for approval.", False),
            ("select-hero-stills", "Select hero stills from video shoot", "PHOTO - MANIPULATION/EDITS", "employee.oneheart.1", "in_progress", "high", 1, "Pull twelve expressive frames for press, cover art, and social use, then mark the strongest five.", False),
            ("edit-vertical-video-teaser", "Edit vertical teaser cutdown", "REELS", LORENZ, "to_do", "high", 2, "Create a 9:16 teaser using the chorus hook, ending on the release date card.", False),
            ("log-shoot-backups", "Log shoot drive backups", "SET ASSISTANT", "employee.bahandi.2", "approved", "low", -2, "Verify both backup drives, label folders by scene, and note missing or corrupted clips.", False),
            ("prepare-director-revisions", "Apply director revision notes", "AVP/MV- MAJOR REVISION (UP TO 10 REV)", LORENZ, "in_progress", "medium", 4, "Address pacing notes in the second verse, replace the wide shot, and tighten the ending transition.", True),
        ],
    },
    {
        "key": "artist-press-kit-refresh",
        "name": "Artist Press Kit Refresh",
        "workspace_id": "workspace-bahandi",
        "project_type": "general",
        "manager": "supervisor.bahandi",
        "description": "Continuous maintenance of press copy, photos, credentials, and downloadable assets.",
        "color": "#f97316",
        "start_offset": -60,
        "end_offset": None,
        "continuous": True,
        "members": [
            ("supervisor.bahandi", "manager"),
            (LORENZ, "member"),
            ("employee.bahandi.2", "member"),
            ("employee.oneheart.1", "member"),
            ("employee.oneheart.2", "member"),
        ],
        "tasks": [
            ("rewrite-artist-bio", "Rewrite short artist bio", "PR - FEATURE ARTICLE", LORENZ, "for_review", "high", 0, "Refresh the 150-word bio with the current sound, recent milestones, and a concise booking angle.", False),
            ("retouch-press-photos", "Retouch press photo selects", "PHOTO - MANIPULATION/EDITS", "employee.oneheart.1", "in_progress", "medium", 2, "Clean up color, crop variance, and minor distractions across the approved press photo selects.", False),
            ("update-press-kit-layout", "Update press kit layout", "PITCH DECK - NEW", "employee.oneheart.2", "to_do", "urgent", 1, "Rebuild the kit with the new bio, fresh photos, streaming links, and booking contact details.", False),
            ("collect-press-quotes", "Collect latest press quotes", "PR - NORMAL CAPTION", LORENZ, "approved", "low", -1, "Gather the strongest recent review lines and organize them by outlet, date, and usage rights.", False),
            ("export-web-ready-kit", "Export web-ready press kit", "other", "employee.bahandi.2", "to_do", "medium", 5, "Package the final kit as compressed images, PDF copy, and clearly labeled download folders.", False),
        ],
    },
    {
        "key": "community-popup-tour",
        "name": "Community Pop-Up Tour",
        "workspace_id": "workspace-bahandi",
        "project_type": "event",
        "manager": "supervisor.bahandi",
        "description": "Neighborhood pop-up performances with content capture, merch, and local partner coordination.",
        "color": "#16a34a",
        "start_offset": -14,
        "end_offset": 35,
        "members": [
            ("supervisor.bahandi", "manager"),
            (LORENZ, "member"),
            ("employee.bahandi.2", "member"),
            ("employee.oneheart.2", "member"),
        ],
        "tasks": [
            ("confirm-venue-run-sheets", "Confirm venue run sheets", "SET ASSISTANT", LORENZ, "in_progress", "urgent", 0, "Verify load-in windows, power access, set times, and contact persons for the next two pop-up venues.", False),
            ("design-event-poster-variants", "Design event poster variants", "POSTER (MULTIPLE REV)", "employee.oneheart.2", "for_review", "high", 1, "Prepare venue-specific poster variants with correct dates, addresses, and partner logos.", False),
            ("prepare-merch-count", "Prepare merchandise inventory count", "other", "employee.bahandi.2", "to_do", "high", 2, "Count shirts, stickers, and display stock before the first leg and flag items that need restocking.", False),
            ("capture-rehearsal-content", "Capture rehearsal content", "REELS", LORENZ, "in_progress", "medium", 3, "Film tight rehearsal moments, crowd-call practice, and behind-the-scenes clips for tour promotion.", False),
            ("close-first-leg-receipts", "Close out first-leg expense receipts", "other", LORENZ, "approved", "low", -2, "Match transport, meals, printing, and venue receipts to the first pop-up leg for finance review.", False),
        ],
    },
    {
        "key": "social-content-calendar",
        "name": "Bahandi Social Content Calendar",
        "workspace_id": "workspace-bahandi",
        "project_type": "general",
        "manager": "supervisor.bahandi",
        "description": "Rolling weekly content pipeline for reels, captions, carousels, and campaign reporting.",
        "color": "#db2777",
        "start_offset": -90,
        "end_offset": None,
        "continuous": True,
        "members": [
            ("supervisor.bahandi", "manager"),
            (LORENZ, "member"),
            ("employee.bahandi.2", "member"),
            ("employee.oneheart.1", "member"),
        ],
        "tasks": [
            ("edit-january-launch-reel", "Edit January launch reel", "REELS", LORENZ, "in_progress", "urgent", -2, "Cut the main January announcement reel with cleaner pacing, captions, and a stronger opening frame.", True),
            ("write-release-week-captions", "Write release week captions", "PR - LONG CAPTION", LORENZ, "for_review", "medium", 1, "Draft captions for announcement, release day, behind-the-scenes, and fan engagement posts.", False),
            ("schedule-carousel-posts", "Schedule carousel posts", "PR - CAROUSEL LAYOUT", "employee.bahandi.2", "to_do", "low", 4, "Lay out approved carousel assets in the weekly scheduler and confirm copy order.", False),
            ("cut-podcast-audiogram", "Cut podcast audiogram", "PODCAST EDIT", "employee.oneheart.1", "in_progress", "medium", 2, "Turn the strongest interview excerpt into a captioned audiogram with waveform and episode branding.", False),
            ("compile-performance-report", "Compile December performance report", "other", LORENZ, "approved", "low", -1, "Summarize reach, saves, completion rates, and follower growth for December content.", False),
        ],
    },
    {
        "key": "year-end-fan-showcase",
        "name": "Year-End Fan Showcase",
        "workspace_id": "workspace-bahandi",
        "project_type": "event",
        "manager": "supervisor.bahandi",
        "description": "A fan appreciation showcase with live performances, shoutout videos, sponsors, and venue production.",
        "color": "#ca8a04",
        "start_offset": -28,
        "end_offset": 12,
        "members": [
            ("supervisor.bahandi", "manager"),
            (LORENZ, "member"),
            ("employee.bahandi.2", "member"),
            ("employee.oneheart.2", "member"),
        ],
        "tasks": [
            ("finalize-lighting-cues", "Finalize stage lighting cues", "SET ASSISTANT", LORENZ, "to_do", "urgent", 1, "Confirm cue order, blackout moments, and lighting notes for every performance segment.", False),
            ("edit-fan-shoutout-video", "Edit fan shoutout video", "PR - VIDEO EDIT", "employee.bahandi.2", "in_progress", "high", 2, "Combine fan clips into a warm intermission video with name captions and music-bed timing.", False),
            ("print-signage-passes", "Print signage and accreditation passes", "POSTER (SIMPLE)", "employee.oneheart.2", "to_do", "medium", 4, "Prepare stage directions, sponsor signage, staff passes, and performer accreditation prints.", False),
            ("coordinate-soundcheck", "Coordinate soundcheck schedule", "SET ASSISTANT", LORENZ, "for_review", "high", 0, "Confirm performer arrival order, backline needs, and the final soundcheck sequence with the venue team.", False),
            ("archive-sponsor-deliverables", "Archive sponsor deliverables", "other", LORENZ, "approved", "low", -3, "Save sponsor logo usage, approved posts, and proof-of-placement captures in the campaign archive.", False),
        ],
    },
    {
        "key": "merch-drop-lookbook",
        "name": "Merch Drop Lookbook",
        "workspace_id": "workspace-bahandi",
        "project_type": "general",
        "manager": "supervisor.bahandi",
        "description": "Photo, layout, copy, and launch assets for the next merchandise capsule.",
        "color": "#475569",
        "start_offset": -10,
        "end_offset": 25,
        "members": [
            ("supervisor.bahandi", "manager"),
            (LORENZ, "member"),
            ("employee.bahandi.2", "member"),
            ("employee.oneheart.1", "member"),
        ],
        "tasks": [
            ("retouch-lookbook-selects", "Retouch lookbook selects", "PHOTO - MANIPULATION/EDITS", LORENZ, "in_progress", "high", 0, "Retouch the approved garment photos while preserving fabric texture and consistent color treatment.", False),
            ("layout-product-spread", "Layout product spread", "POSTER (MULTIPLE REV)", "employee.oneheart.1", "for_review", "urgent", 1, "Compose the two-page product spread with pricing, garment details, and release information.", False),
            ("write-product-copy", "Write product copy", "PR - NORMAL CAPTION", LORENZ, "to_do", "medium", 3, "Write concise product descriptions for shirts, caps, stickers, and bundle offers.", False),
            ("prepare-bts-reel", "Prepare behind-the-scenes reel", "REELS", "employee.bahandi.2", "to_do", "low", 5, "Cut a casual behind-the-scenes reel from fitting, styling, and photo shoot clips.", False),
            ("approve-cover-crop", "Approve final cover crop", "other", "employee.bahandi.2", "approved", "medium", -1, "Confirm the strongest cover crop for storefront, social, and newsletter use.", False),
        ],
    },
    {
        "key": "live-session-series-v2",
        "name": "Live Session Series: Volume II",
        "workspace_id": "workspace-fourth-street",
        "project_type": "album_ep",
        "manager": "supervisor.fourthstreet",
        "description": "A studio live-session series capturing stripped-down performances with coordinated audio and video releases.",
        "color": "#2563eb",
        "start_offset": -18,
        "end_offset": 40,
        "members": [
            ("supervisor.fourthstreet", "manager"),
            ("employee.fourthstreet.1", "member"),
            (LORENZ, "member"),
            ("employee.oneheart.1", "member"),
        ],
        "tasks": [
            ("record-homebound-acoustic", "Record acoustic version of “Homebound”", "FULL SONG", "employee.fourthstreet.1", "in_progress", "high", 0, "Capture vocal and acoustic guitar passes, then mark the strongest takes for comping.", False),
            ("mix-live-session-audio", "Mix live session audio", "AUDIO REVISIONS", LORENZ, "for_review", "urgent", 1, "Balance the live vocal, room ambience, and instrument stems while keeping the performance natural.", False),
            ("color-session-footage", "Color correct session footage", "PR - VIDEO EDIT", LORENZ, "to_do", "medium", 4, "Match cameras, correct mixed lighting, and prepare a consistent studio look for the session video.", False),
            ("design-thumbnail-template", "Design series thumbnail template", "POSTER (SIMPLE)", "employee.oneheart.1", "in_progress", "low", 6, "Create a repeatable thumbnail system with episode number, artist name, and strong image crops.", False),
            ("publish-volume-recap", "Publish volume one recap reel", "REELS", "employee.fourthstreet.1", "approved", "medium", -2, "Cut and release a short recap of the strongest moments from volume one.", False),
        ],
    },
    {
        "key": "northline-coffee-campaign",
        "name": "Brand Campaign: Northline Coffee",
        "workspace_id": "workspace-one-heart",
        "project_type": "general",
        "manager": "supervisor.oneheart",
        "description": "A lifestyle campaign for Northline Coffee covering concept, shoot, social cutdowns, and launch copy.",
        "color": "#92400e",
        "start_offset": -12,
        "end_offset": 30,
        "members": [
            ("supervisor.oneheart", "manager"),
            ("employee.oneheart.1", "member"),
            ("employee.oneheart.2", "member"),
            (LORENZ, "member"),
        ],
        "tasks": [
            ("storyboard-morning-ritual", "Storyboard morning ritual sequence", "PITCH DECK - NEW", LORENZ, "to_do", "high", 2, "Break the hero video into a simple morning ritual sequence with product, pour, texture, and lifestyle shots.", False),
            ("shoot-tabletop-pass", "Shoot product tabletop pass", "SHOOTER INTERNAL (INDOOR)", LORENZ, "in_progress", "urgent", 0, "Capture controlled tabletop shots of the packaging, pouring details, and condensation textures.", False),
            ("edit-fifteen-second-cutdown", "Edit fifteen-second cutdown", "PR - VIDEO EDIT", "employee.oneheart.1", "for_review", "high", 1, "Cut a fast social version that opens with the product and lands on the campaign line.", False),
            ("write-launch-captions", "Write campaign launch captions", "PR - NORMAL CAPTION", "employee.oneheart.2", "to_do", "medium", 5, "Draft concise launch captions for the hero video, carousel, and behind-the-scenes posts.", False),
            ("organize-brand-handoff", "Organize brand asset handoff", "other", LORENZ, "approved", "low", -1, "Label final exports, raw selects, copy decks, and usage notes for client handoff.", False),
        ],
    },
    {
        "key": "holiday-capsule-shoot",
        "name": "Holiday Capsule Shoot",
        "workspace_id": "workspace-oc-clothing",
        "project_type": "event",
        "manager": "supervisor.bahandi",
        "description": "A one-day capsule collection shoot with hero looks, retouching, launch video, and wardrobe coordination.",
        "color": "#dc2626",
        "start_offset": -7,
        "end_offset": 18,
        "members": [
            ("supervisor.bahandi", "manager"),
            (LORENZ, "member"),
            ("employee.bahandi.2", "member"),
            ("employee.oneheart.1", "member"),
            ("employee.ocmusic.1", "member"),
        ],
        "tasks": [
            ("build-capsule-shot-list", "Build capsule shot list", "PITCH DECK - NEW", LORENZ, "approved", "medium", -3, "Organize hero looks, detail shots, group compositions, and backup setups by priority.", False),
            ("photograph-hero-looks", "Photograph hero looks", "SHOOTER INTERNAL (INDOOR)", LORENZ, "in_progress", "urgent", -1, "Capture the priority hero looks with consistent framing, clean light, and enough variants for cropping.", False),
            ("retouch-campaign-selects", "Retouch campaign selects", "PHOTO - MANIPULATION/EDITS", "employee.ocmusic.1", "to_do", "high", 2, "Clean up skin, lint, wrinkles, and color consistency across the final campaign selects.", False),
            ("cut-capsule-teaser", "Cut capsule launch teaser", "REELS", "employee.oneheart.1", "for_review", "medium", 1, "Edit a fast launch teaser using fit checks, garment details, and behind-the-scenes movement.", False),
            ("prepare-wardrobe-checklist", "Prepare wardrobe return checklist", "SET ASSISTANT", "employee.bahandi.2", "to_do", "low", 4, "List every pulled garment, accessory, and shoe with condition notes before returns.", False),
        ],
    },
    {
        "key": "ecommerce-content-refresh",
        "name": "E-commerce Content Refresh",
        "workspace_id": "workspace-oc-clothing",
        "project_type": "general",
        "manager": "supervisor.bahandi",
        "description": "Ongoing cleanup of product imagery, mobile banners, descriptions, and archived campaign assets.",
        "color": "#0891b2",
        "start_offset": -45,
        "end_offset": None,
        "continuous": True,
        "members": [
            ("supervisor.bahandi", "manager"),
            ("employee.ocmusic.1", "member"),
            ("employee.ocmusic.2", "member"),
            ("employee.oneheart.1", "member"),
            ("employee.oneheart.2", "member"),
        ],
        "tasks": [
            ("audit-product-imagery", "Audit product page imagery", "PHOTO - MANIPULATION/EDITS", "employee.ocmusic.1", "in_progress", "medium", 2, "Identify missing, inconsistent, or outdated product images and prepare the replacement priority list.", False),
            ("rewrite-product-descriptions", "Rewrite product descriptions", "PR - NORMAL CAPTION", "employee.ocmusic.2", "to_do", "high", 5, "Refresh product descriptions for fit, fabric, care instructions, and sizing clarity.", False),
            ("crop-mobile-banners", "Crop mobile banner set", "PHOTO - MANIPULATION/EDITS", "employee.oneheart.1", "for_review", "urgent", 1, "Prepare mobile-safe banner crops for the current homepage and collection pages.", False),
            ("prepare-size-guide", "Prepare size-guide graphics", "POSTER (SIMPLE)", "employee.oneheart.2", "to_do", "low", 8, "Design clear size-guide graphics for tops, bottoms, and oversized fits.", False),
            ("archive-old-campaigns", "Archive old campaign files", "other", "employee.ocmusic.1", "approved", "low", -2, "Move retired campaign assets into labeled archive folders and remove duplicates from active drives.", False),
        ],
    },
    {
        "key": "studio-operations-reset",
        "name": "Studio Operations Reset",
        "workspace_id": "workspace-fourth-street",
        "project_type": "general",
        "manager": "supervisor.fourthstreet",
        "description": "A practical reset of studio files, equipment inventory, rate cards, and promotional room photography.",
        "color": "#65a30d",
        "start_offset": -9,
        "end_offset": 28,
        "members": [
            ("supervisor.fourthstreet", "manager"),
            ("employee.fourthstreet.1", "member"),
            ("employee.fourthstreet.2", "member"),
            (LORENZ, "member"),
        ],
        "tasks": [
            ("label-session-drives", "Label session drives", "SET ASSISTANT", "employee.fourthstreet.1", "in_progress", "medium", 1, "Label active drives by client, month, and backup status so engineers can find sessions quickly.", False),
            ("update-rate-card-deck", "Update rate card deck", "PITCH DECK - REVISION", "employee.fourthstreet.1", "for_review", "high", 3, "Refresh studio package rates, add overtime notes, and align the deck with the current brand template.", False),
            ("inventory-cables-microphones", "Inventory cables and microphones", "SET ASSISTANT", "employee.fourthstreet.2", "to_do", "medium", 6, "Count cables, microphones, stands, and accessories; flag damaged or missing items for replacement.", False),
            ("edit-studio-tour-reel", "Edit studio tour reel", "REELS", LORENZ, "to_do", "low", 9, "Cut a short vertical tour showing the control room, live room, vocal booth, and client lounge.", False),
            ("photograph-control-room", "Photograph control room", "PHOTO - MANIPULATION/EDITS", "employee.fourthstreet.1", "approved", "low", -2, "Capture clean wide and detail photos of the control room for the website and booking deck.", False),
        ],
    },
]


def stable_id(kind: str, key: str) -> str:
    return str(uuid5(NAMESPACE_URL, f"{SEED_NAMESPACE}/{kind}/{key}"))


def now_utc_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def due_from_today(offset: int) -> datetime:
    return now_utc_naive() + timedelta(days=offset, hours=2)


def split_name(full_name: str) -> tuple[str, str]:
    first, _, last = full_name.partition(" ")
    return first, last


async def upsert_project(db: AsyncSession, spec: dict, actor_id: str) -> tuple[Project, bool]:
    project_id = stable_id("project", spec["key"])
    project = await db.get(Project, project_id)
    created = project is None
    start_date = date.today() + timedelta(days=spec["start_offset"])
    end_offset = spec.get("end_offset")
    values = {
        "name": spec["name"],
        "project_type": spec["project_type"],
        "workspace_id": spec["workspace_id"],
        "description": spec["description"],
        "color": spec["color"],
        "icon": "folder",
        "manager_id": spec["manager_user"].id,
        "status": "active",
        "start_date": start_date,
        "end_date": None if spec.get("continuous") or end_offset is None else date.today() + timedelta(days=end_offset),
        "is_continuous": bool(spec.get("continuous")),
        "last_modified_by": actor_id,
    }
    if created:
        project = Project(id=project_id, created_by=actor_id, **values)
        db.add(project)
        await db.flush()
    else:
        for field, value in values.items():
            setattr(project, field, value)
    return project, created


async def upsert_member(
    db: AsyncSession,
    project: Project,
    user: User,
    role: str,
    actor_id: str,
) -> bool:
    member_id = stable_id("project-member", f"{project.id}:{user.username}")
    member = await db.get(ProjectMember, member_id)
    if member is None:
        db.add(
            ProjectMember(
                id=member_id,
                project_id=project.id,
                user_id=user.id,
                role=role,
                joined_at=now_utc_naive() - timedelta(days=14),
                is_active=True,
                created_by=actor_id,
                last_modified_by=actor_id,
            )
        )
        return True
    member.project_id = project.id
    member.user_id = user.id
    member.role = role
    member.is_active = True
    member.last_modified_by = actor_id
    return False


async def upsert_rate(
    db: AsyncSession,
    user: User,
    task_type: TaskType,
    actor_id: str,
) -> bool:
    rate_id = stable_id("user-task-rate", f"{user.username}:{task_type.id}")
    amount = Decimal(str(task_type.default_rate or FALLBACK_TYPE_RATES.get(task_type.name, Decimal("250.00"))))
    rate = await db.scalar(
        select(UserTaskRate).where(
            UserTaskRate.user_id == user.id,
            UserTaskRate.task_type_id == task_type.id,
        )
    )
    if rate is None:
        db.add(
            UserTaskRate(
                id=rate_id,
                user_id=user.id,
                task_type_id=task_type.id,
                rate=amount,
                is_assigned=True,
                created_by=actor_id,
                last_modified_by=actor_id,
            )
        )
        return True
    rate.is_assigned = True
    rate.last_modified_by = actor_id
    return False


async def upsert_task(
    db: AsyncSession,
    project: Project,
    task_type: TaskType,
    spec: tuple,
    actor_id: str,
) -> tuple[Task, bool]:
    (
        key,
        title,
        _type_name,
        _assignee_username,
        status,
        priority,
        due_offset,
        description,
        _revised,
    ) = spec
    task_id = stable_id("task", f"{project.id}:{key}")
    task = await db.get(Task, task_id)
    created = task is None
    values = {
        "project_id": project.id,
        "workspace_id": project.workspace_id,
        "task_type_id": task_type.id,
        "title": title,
        "description": description,
        "priority": priority,
        "status": status,
        "due_date": due_from_today(due_offset),
        "last_modified_by": actor_id,
    }
    if status in {"approved", "closed"}:
        values["approved_by"] = project.manager_id
        values["approved_at"] = now_utc_naive() - timedelta(days=1)
        values["pay_amount"] = Decimal(str(task_type.default_rate or FALLBACK_TYPE_RATES.get(task_type.name, Decimal("250.00"))))
    else:
        values["approved_by"] = None
        values["approved_at"] = None
        values["pay_amount"] = None
    if created:
        task = Task(id=task_id, created_by=actor_id, **values)
        db.add(task)
        await db.flush()
    else:
        for field, value in values.items():
            setattr(task, field, value)
    return task, created


async def upsert_assignment(
    db: AsyncSession,
    task: Task,
    user: User,
    actor_id: str,
) -> tuple[TaskAssignment, bool]:
    assignment_id = stable_id("task-assignment", f"{task.id}:{user.username}")
    assignment = await db.get(TaskAssignment, assignment_id)
    if assignment is None:
        assignment = TaskAssignment(
            id=assignment_id,
            task_id=task.id,
            user_id=user.id,
            idx=1,
            assigned_by=actor_id,
            assigned_at=now_utc_naive() - timedelta(days=5),
            unassigned_at=None,
            is_active=True,
            status="active",
            created_by=actor_id,
            last_modified_by=actor_id,
        )
        db.add(assignment)
        await db.flush()
        return assignment, True
    assignment.user_id = user.id
    assignment.is_active = True
    assignment.status = "active"
    assignment.unassigned_at = None
    assignment.last_modified_by = actor_id
    return assignment, False


async def upsert_submission(
    db: AsyncSession,
    task: Task,
    assignment: TaskAssignment,
    assignee: User,
    revised: bool,
    actor_id: str,
) -> bool:
    if task.status not in {"in_progress", "for_review", "approved", "closed"}:
        return False
    if task.status == "in_progress" and not revised:
        return False
    submission_id = stable_id("task-submission", task.id)
    submission = await db.get(TaskSubmission, submission_id)
    status = "needs_revision" if revised else "submitted"
    if task.status in {"approved", "closed"}:
        status = "approved"
    values = {
        "task_assignment_id": assignment.id,
        "version": 2 if revised else 1,
        "notes": "Seed submission representing the current work handoff.",
        "status": status,
        "submitted_by": assignee.id,
        "submitted_at": now_utc_naive() - timedelta(days=1),
        "external_link": None,
        "content": f"Work ready for review: {task.title}",
        "last_modified_by": actor_id,
    }
    if status == "approved":
        values["approved_rate"] = task.pay_amount
        values["approved_quantity"] = Decimal("1.00")
        values["approved_amount"] = task.pay_amount
    else:
        values["approved_rate"] = None
        values["approved_quantity"] = None
        values["approved_amount"] = None
    if submission is None:
        db.add(TaskSubmission(id=submission_id, created_by=actor_id, **values))
        return True
    for field, value in values.items():
        setattr(submission, field, value)
    return False


async def upsert_ledger(
    db: AsyncSession,
    task: Task,
    revised: bool,
    actor_id: str,
) -> int:
    transitions = []
    if task.status in {"in_progress", "for_review", "approved", "closed"}:
        transitions.append(("start", "to_do", "in_progress", 4))
    if task.status in {"for_review", "approved", "closed"} or revised:
        transitions.append(("submit", "in_progress", "for_review", 2))
    if revised:
        transitions.append(("revise", "for_review", "in_progress", 1))
    elif task.status in {"approved", "closed"}:
        transitions.append(("approve", "for_review", "approved", 1))
    if task.status == "closed":
        transitions.append(("close", "approved", "closed", 0))

    created = 0
    for action, previous, next_state, days_ago in transitions:
        ledger_id = stable_id("workflow-ledger", f"{task.id}:{action}")
        entry = await db.get(WorkflowLedger, ledger_id)
        values = {
            "entity_type": "task",
            "record_id": task.id,
            "previous_state": previous,
            "next_state": next_state,
            "action": action,
            "changed_by": actor_id,
            "changed_at": now_utc_naive() - timedelta(days=days_ago),
            "notes": "Development seed workflow history",
        }
        if entry is None:
            db.add(WorkflowLedger(id=ledger_id, **values))
            created += 1
        else:
            for field, value in values.items():
                setattr(entry, field, value)
    return created


AVATAR_COLORS = [
    ("#2563eb", "#7c3aed"),
    ("#0891b2", "#2563eb"),
    ("#16a34a", "#65a30d"),
    ("#ca8a04", "#ea580c"),
    ("#dc2626", "#db2777"),
    ("#7c3aed", "#db2777"),
]


def avatar_initials(full_name: str) -> str:
    parts = [part for part in full_name.split() if part]
    return "".join(part[0].upper() for part in parts[:2]) or "OC"


def avatar_font(size: int):
    for path in (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Supplemental/Helvetica Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def ensure_dev_avatars(users: dict[str, User]) -> int:
    """Create deterministic local avatar files for seeded users who have none."""
    created = 0
    upload_root = Path(settings.UPLOAD_DIR)
    for index, (username, full_name) in enumerate(PROFILE_NAMES.items()):
        user = users.get(username)
        if user is None or user.avatar_path:
            continue
        user_dir = upload_root / "avatars" / user.id
        user_dir.mkdir(parents=True, exist_ok=True)
        file_path = user_dir / "dev-seed.png"
        if not file_path.exists():
            start, end = AVATAR_COLORS[index % len(AVATAR_COLORS)]
            image = Image.new("RGB", (256, 256), start)
            draw = ImageDraw.Draw(image)
            draw.ellipse((-70, -60, 170, 180), fill=end)
            draw.ellipse((105, 90, 330, 315), fill=start)
            draw.ellipse((28, 28, 228, 228), fill=(255, 255, 255))
            draw.ellipse((36, 36, 220, 220), fill=start)
            initials = avatar_initials(full_name)
            font = avatar_font(92)
            left, top, right, bottom = draw.textbbox((0, 0), initials, font=font)
            draw.text(
                ((256 - (right - left)) / 2, (256 - (bottom - top)) / 2 - top),
                initials,
                fill=(255, 255, 255),
                font=font,
            )
            image.save(file_path, format="PNG")
            created += 1
        user.avatar_path = f"avatars/{user.id}/dev-seed.png"
    return created


async def enrich_users(db: AsyncSession, users: dict[str, User]) -> int:
    updated = 0
    for index, (username, full_name) in enumerate(PROFILE_NAMES.items()):
        user = users.get(username)
        if user is None:
            continue
        first, last = split_name(full_name)
        if user.full_name != full_name:
            user.full_name = full_name
            updated += 1
        user.first_name = first
        user.last_name = last
        user.nickname = user.nickname or first
        if username.startswith("employee."):
            user.is_task_based = True
            user.contact_number = user.contact_number or f"+63 917 555 {100 + index:04d}"
            if username == LORENZ:
                user.employee_id = user.employee_id or "OC-E-0101"
                user.department = user.department or "Creative Production"
                user.site = user.site or "Bahandi Studio"
    return updated


async def main() -> None:
    load_modules()
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    stats = {
        "projects_created": 0,
        "projects_updated": 0,
        "members_created": 0,
        "tasks_created": 0,
        "tasks_updated": 0,
        "assignments_created": 0,
        "rates_created": 0,
        "submissions_created": 0,
        "ledger_entries_created": 0,
    }

    async with session_factory() as db:
        users = {user.username: user for user in (await db.scalars(select(User))).all()}
        admin = users.get("admin")
        if admin is None:
            raise SystemExit("The admin user is required before seeding the development workload")
        actor_id = admin.id
        required_users = (
            {
                username
                for project in PROJECTS
                for username, _role in project["members"]
            }
            | {project["manager"] for project in PROJECTS}
            | {
                task[3]
                for project in PROJECTS
                for task in project["tasks"]
                if task[3]
            }
            | set(PROFILE_NAMES)
        )
        missing_users = sorted(required_users - set(users))
        if missing_users:
            raise SystemExit(
                "Missing quick-login users: " + ", ".join(sorted(missing_users))
            )

        avatars_created = ensure_dev_avatars(users)
        profiles_updated = await enrich_users(db, users)

        type_names = {
            task[2]
            for project in PROJECTS
            for task in project["tasks"]
        }
        type_rows = (
            await db.scalars(
                select(TaskType).where(
                    func.lower(TaskType.name).in_([name.lower() for name in type_names]),
                    TaskType.superseded_by.is_(None),
                )
            )
        ).all()
        task_types = {task_type.name.lower(): task_type for task_type in type_rows}
        missing_types = sorted(
            name for name in type_names if name.lower() not in task_types
        )
        if missing_types:
            raise SystemExit(
                "Missing task types; run the canonical task type seeds first: "
                + ", ".join(missing_types)
            )

        for project_spec in PROJECTS:
            project_spec["manager_user"] = users[project_spec["manager"]]
            project, created = await upsert_project(db, project_spec, actor_id)
            stats["projects_created" if created else "projects_updated"] += 1

            active_member_ids = set()
            for username, role in project_spec["members"]:
                user = users[username]
                active_member_ids.add(user.id)
                if await upsert_member(db, project, user, role, actor_id):
                    stats["members_created"] += 1

            for task_spec in project_spec["tasks"]:
                (
                    _key,
                    _title,
                    type_name,
                    assignee_username,
                    _status,
                    _priority,
                    _due_offset,
                    _description,
                    revised,
                ) = task_spec
                task_type = task_types[type_name.lower()]
                task, created = await upsert_task(db, project, task_type, task_spec, actor_id)
                stats["tasks_created" if created else "tasks_updated"] += 1
                if not assignee_username:
                    continue
                assignee = users[assignee_username]
                if assignee.id not in active_member_ids:
                    raise SystemExit(
                        f"Seed data error: {assignee_username} is assigned in {project.name} but is not a project member"
                    )
                if await upsert_rate(db, assignee, task_type, actor_id):
                    stats["rates_created"] += 1
                assignment, created = await upsert_assignment(db, task, assignee, actor_id)
                if created:
                    stats["assignments_created"] += 1
                if await upsert_submission(db, task, assignment, assignee, revised, actor_id):
                    stats["submissions_created"] += 1
                stats["ledger_entries_created"] += await upsert_ledger(db, task, revised, actor_id)

        await db.commit()

        project_count = await db.scalar(select(func.count()).select_from(Project))
        task_count = await db.scalar(select(func.count()).select_from(Task))
        member_count = await db.scalar(select(func.count()).select_from(ProjectMember))
        assignment_count = await db.scalar(select(func.count()).select_from(TaskAssignment))

    await engine.dispose()
    print("Development workload seeded")
    print(f"  users enriched: {profiles_updated}")
    print(f"  avatars created: {avatars_created}")
    for key, value in stats.items():
        print(f"  {key}: {value}")
    print(
        "  database totals: "
        f"{project_count} projects, {task_count} tasks, "
        f"{member_count} project members, {assignment_count} active/historical assignments"
    )
    print("  dense employee personas: employee.oneheart.1 (Iven Rodriguez), employee.bahandi.1 (Lorenz Garcia)")


if __name__ == "__main__":
    asyncio.run(main())
