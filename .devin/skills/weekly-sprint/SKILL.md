---
name: weekly-sprint
description: Plan a Monday-Friday sprint around testable, end-to-end feature slices with a dated weekly index and daily files.
---

# Weekly sprint planning

Use this skill when the user asks to plan the week, create a sprint, or run
Monday kickoff. Also use its daily-task clarification process whenever the
user asks to implement work from a sprint day. Planning creates schedules only;
do not implement planned features unless separately requested. Organize work
by user-visible feature, not by backend/frontend phase.

1. Establish the sprint dates in the project's local calendar. If invoked
   Monday-Friday without a specified week, use that week's Monday-Friday; if
   invoked on a weekend, use the upcoming Monday-Friday. An explicit week from
   the user wins. Print full dates with year; do not infer dates from filenames
   in `epics/`.
2. Ask the user for **goals/priorities** if not supplied. Ask for owners,
   available capacity, deadlines, blockers, and must-ship outcomes only when
   these are necessary to make a useful schedule and cannot be inferred.
   Prefer a short grouped question; don't repeat facts already supplied. If
   no names are provided, assign role-based lanes and clearly label them
   provisional instead of inventing people.
3. Read `docs/INDEX.md`, existing `docs/sprints/` folders, relevant feature
   docs, and related `epics/` trackers. Identify overlap, unresolved work, and
   dependencies. Link to prior sources instead of copying their task lists.
   Check whether the requested date range already has a sprint folder; never
   overwrite or create a second plan for the same week without asking whether
   to update the existing one, unless the user already explicitly requested
   an update. When updating, keep actual check-ins, decisions, and test evidence;
   revise only the schedule and any assumptions superseded by the user.
4. Create `docs/sprints/YYYY-MM-DD_to_YYYY-MM-DD/` using the ISO Monday and
   Friday dates so folders sort chronologically. Inside it, create `INDEX.md`
   for the weekly goal, assumptions, dependencies, guardrails, and links to
   exactly five daily plans. Name them `01-mon-short-title.md`,
   `02-tue-short-title.md`, `03-wed-short-title.md`,
   `04-thu-short-title.md`, and `05-fri-short-title.md`. Use meaningful short
   titles; keep the numeric weekday prefixes unchanged for sorting. Do not
   put an extra standalone weekly sprint file directly under `docs/sprints/`.
   The folder holds `INDEX.md` and those five files only. Reference material
   (old plans, decisions, research) goes in `docs/planning/`, not the sprint
   folder. A day with no committed feature still gets its file: it becomes a
   closeout or verification day with explicit walkthroughs.
   Follow `docs/DEVIN.md` frontmatter on each Markdown file (`date_created`,
   `date_modified`, `title`, `description`). Use the actual day written for
   creation/modification dates, not the future sprint start. Add a link to
   the sprints directory in `docs/INDEX.md` if absent; preserve existing edits.
5. Plan a small vertical slice for **each day** that someone can exercise from
   its actual UI by the end of that day: required data/schema work, backend
   contract/permissions, frontend interaction, integration, and a smoke or
   regression check belong together. Existing backend work may be reused, but
   do not schedule a backend-only day with its first usable UI on a later day.
   If a feature needs multiple days, split it into independently testable
   user journeys, not backend day then frontend day. Right-size or defer
   secondary features rather than promise an untestable partial integration.
   In each daily file include the full date, a feature-specific goal, concrete
   assigned lanes, the route/role/test-data walkthrough (or other direct user
   entry point), an observable end-of-day checkpoint with pass/fail evidence,
   and space for completed work, blockers, decisions, and carryover. Sequence
   prerequisites within the day before the dependent UI, reserve review and
   regression time, distinguish decisions from deliverables, and mark risky or
   stretch work honestly. A blocked migration or missing UI means the feature
   checkpoint is blocked, not "backend done." Put cross-week context in the
   weekly `INDEX.md`, not in all five daily files. Friday must have a
   closeout/deferral rule. Do not claim planned work done.
6. Verify calendar dates, folder/filenames, all relative links, and that no
   existing sprint was duplicated. Check that every day has a working
   frontend-to-backend demo path and that the end-of-week goal is one or two
   substantial, integrated features rather than five disconnected layers.
   Report the index path, daily feature checkpoints, and key assumptions to
   the user. For subsequent weeks, use previous closeout and carryovers as
   input, not a fresh copy of last week's schedule.
7. Before implementing any day's sprint tasks:
   - Identify the exact sprint folder from the user's date/day, or ask which
     day if it is unclear. Read that day's file and its `INDEX.md`, including
     dependencies and guardrails. Do not work from a stale chat summary alone.
   - Compare each requested task against the repository and the sprint's
     acceptance/checkpoint notes. Surface ambiguity that could change
     behavior, scope, affected roles/pages/data, migration or compatibility
     handling, design choices, or what counts as done.
   - Ask concise, specific clarification questions and wait for the user's
     answers before changing code when any material ambiguity remains. Group
     related questions, offer concrete alternatives where helpful, and don't
     ask for details already clear in the file or repository. Do not silently
     choose a product behavior merely to keep moving.
   - Once clarified, restate the agreed scope and acceptance criteria briefly,
     then implement only that day's agreed tasks. Keep other days' work out of
     scope unless the user explicitly expands it. If the user says to proceed
     with reasonable assumptions, state those assumptions first and proceed
     within the specified scope.
   - Before calling the day done, verify the actual route and role can complete
     the feature journey against the backend on safe test data. Record the
     result (including failures) in that day's checkpoint; do not defer first
     UI integration or testing to tomorrow.

## Daily plan template

Every daily file uses these sections, in this order:

1. Front matter (`date_created`, `date_modified`, `title`, `description`).
2. `# <Weekday>, <Month> <day>, <year> - <feature title>`.
3. **Feature goal:** one sentence, a user-visible outcome.
4. **Status (date):** planned, partly verified, or verified. Say which parts
   were checked and how.
5. **Walkthrough (route, role, test data):** numbered steps a person can run,
   including at least one negative case (wrong role or invalid input).
6. **Assignments:** provisional lanes (Product/UX, Backend/API, Frontend/UI,
   Integration/review). Do not invent names.
7. **Decisions:** current decisions only. When a decision changes, mark the old
   one **Superseded** and point to the one that replaces it.
8. **End-of-day checkpoint:** a table with one row per walkthrough step:
   Check, Result (Pass, Fail, Partly verified, or Not run), Evidence.
9. **Completed work**, **Blockers and carryover**, and **Check-in** (owners,
   results).
10. Links to the previous and next day and the week index.

## Closeout and deferral rules

- Friday is a closeout day. It runs each earlier day's walkthroughs in the
  browser and records the evidence. It builds nothing new.
- A walkthrough that passes is closed with its evidence.
- A walkthrough that fails, or is not run by the end of Friday, moves to the
  next sprint's Monday, with the failing step and an owner.
- Work done after its planned day is recorded on the day it belongs to, with
  the real date. Never backdate. Do not create a retro day to hold late work.

## Rules that prevent drift

- Do not mark a checkpoint passed without evidence. Use "Partly verified" when
  only some checks ran.
- After a schema or API change, update the day that owns it, the week index,
  and every link that names a route or file.
- Keep the week index's table, status column, and open-decisions list in line
  with the daily files. Check every relative link before reporting done.
