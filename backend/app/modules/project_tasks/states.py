"""Canonical and legacy task state groupings used by task list queries."""

TASK_STATE_STATUSES: dict[str, set[str]] = {
    "to_do": {"to_do", "draft", "draft_assigned"},
    "draft_assigned": {"pending", "draft", "draft_assigned"},
    "in_progress": {"in_progress", "pending", "needs_revision"},
    "for_review": {"submitted", "for_review", "for_approval"},
    "needs_revision": {"needs_revision"},
    "approved": {"approved"},
    "closed": {"closed", "approved", "cancelled"},
}

# Legacy rows may still use ``submitted`` or ``for_approval``; both are review states.
TASK_REVIEW_STATUSES = frozenset({"submitted", "for_review", "for_approval"})

# States in which the assignee still has work to perform. ``needs_revision`` is a
# legacy persisted state; the canonical workflow moves revised work back to in_progress.
TASK_ACTIONABLE_ASSIGNED_STATUSES = frozenset({
    "to_do",
    "in_progress",
    "needs_revision",
    "draft",
    "draft_assigned",
    "pending",
})
