---
date_created: 2026-12-26
date_modified: 2026-12-26
title: Wednesday - Song Approval Follows Its Stages
description: December 30 the song is approved only when every stage is approved
---

# Wednesday, December 30, 2026 - Song Approval Follows Its Stages

**Feature goal:** A song moves to Approved only after every stage is approved,
and the board shows the song as in progress until then.

**Status (Dec 26):** Implemented and verified on the scratch databases.

## Walkthrough (route, role, test data)

1. Sign in as a project manager on a song with several subtasks (created
   through Monday's feature; four if Tuesday's quick-add landed).
2. Approve all but the last subtask. Confirm the song is still In Progress
   on the board.
3. Approve the last subtask. Confirm the song moves to Approved.
4. Reject one stage with a note. Confirm the song returns to In Progress and
   the rejected stage shows the note.
5. Negative case: try to set the song to Approved by hand and confirm the
   control is not offered and the API refuses.
6. Negative case: approve a stage as a reviewer who is not on the project and
   confirm it is refused.

## Assignments

- **Backend/API:** Roll up the parent status from its subtasks, inside the
  same transaction as the review decision. Never bypass the review step.
- **Frontend/UI:** Stage status on the song and on the project board. Hide the
  manual Approved control for songs with stages.
- **Integration/review:** Walkthrough steps 1-6. Confirm approval history
  still records each decision.

## Decisions

- The parent is approved only when every subtask is approved. It is never set
  by hand (see the [index](INDEX.md)).

## End-of-day checkpoint

| Check | Result | Evidence |
| --- | --- | --- |
| Step 2: song stays In Progress until all stages approved | Passed | `test_partial_stage_approvals_keep_song_in_progress` passed; the browser board also showed `API Unapproved Stage Song 1798295494` as In Progress while its stage remained unfinished. |
| Step 3: song moves to Approved after the last stage | Passed | `test_final_stage_approval_makes_song_approved` passed; browser task detail for `API Stage Rollup Song 1798295494` showed Approved and `4 of 4 approved`. |
| Step 4: rejection returns song to In Progress with note | Passed | `test_rejection_after_full_approval_returns_song_to_in_progress` passed; browser showed `Mastering polish needs a cleaner vocal chain.` under the rejected stage and `0 of 1 approved`. |
| Step 5: no manual Approved control; API refuses | Passed | `test_submit_on_song_with_stages_refused` and `test_approve_on_song_with_stages_refused` passed; approval transitions are filtered from the detail modal and kanban for stage-backed songs. |
| Step 6: reviewer outside the project refused | Passed | `test_outside_reviewer_cannot_approve_stage` passed. |
| Approval history and attribution | Passed | `test_activity_history_includes_rollup_attribution` passed; browser activity showed `Song status rolled up from its stage subtasks` with the triggering stage task attribution. |

## Completed work

- Parent approval is derived transactionally from stage approvals in
  `TaskApprovalService.rollup_parent_status`; a parent song with stages is
  approved only when every stage is approved.
- Direct submit/approval paths for stage-backed parent songs are rejected by
  the API, and approval transitions are hidden or blocked in the task detail
  modal and project kanban.
- Stage reversal after approval returns the parent to In Progress, keeps the
  submission's original pay snapshot fields intact, clears the task's active
  approval/pay fields, and writes a compensating `credit_reversal` ledger row.
- Rollup activity entries carry triggering task attribution and readable notes;
  the Comments/Activity UI renders those notes.
- Stage rows show approval progress (`N of M approved`) and the latest
  rejection/revision note.
- Verification: `tests/api/test_subtasks_api.py` passed 19/19; the full
  backend suite passed 655/655 after the payroll audit additions.

## Blockers and carryover

- Re-approving the same previously reversed submission can replace its stored
  approved-rate snapshot. Reversal itself does not mutate the snapshot, but the
  re-approval path needs a product decision and regression coverage.
- Browser verification used the scratch `oc_hq_journey_test` database through
  backend port 8007 and frontend port 5174.

## Check-in

Owners, results, and decisions: backend, frontend, API negative cases, and the
browser walkthrough passed on December 26. Parent song approval is derived
only; it is not a manual payroll or workflow shortcut.

Previous: [Tuesday, December 29](02-tue-multi-assignee-subtasks.md) · Next: [Thursday, December 31](04-thu-stage-payroll.md) · Week index: [INDEX](INDEX.md)
