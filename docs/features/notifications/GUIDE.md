---
date_created: 2026-12-15
date_modified: 2026-12-15
title: Notifications
description: In-site notification inbox, realtime delivery, read state, task links, and deadline reminders
---

# Notifications

OC HQ has an in-site notification inbox behind the bell button in the header.
Notifications are durable database records; realtime delivery only tells the
browser that the inbox changed. The browser then reloads the authoritative
inbox.

## What creates notifications

The first release uses the existing project-task notifications and task-deadline
reminders:

- a user is assigned to a task;
- a manager receives a new submission for review;
- an assignee receives an approval, rejection, or revision decision;
- a short link is deactivated by a security scan;
- the active assignee is reminded about an unfinished task deadline.

Payroll, planner activities, and other product events are not yet connected.
They should use the integration contract below when product rules are defined.

## Task deadline reminders

Task dates are date-only in the current interface. A reminder is sent once to
the active assignee at 9:00 AM on the day before the task's calendar due date.
The project's department timezone determines that calendar time. A project with
no department uses UTC.

The job runs every five minutes. If a task is assigned or given a deadline after
9:00 AM on the previous day but before the deadline, the next job run sends the
reminder. Tasks already past their deadline are not backfilled. A changed due
date or a new active assignment has a different deduplication key and can create
a new applicable reminder. Finished tasks (`approved`, `closed`, or
`cancelled`) do not receive reminders.

## Read state

Seen and read are the same state. Opening the bell dropdown marks the displayed
notifications read. A user can choose **Mark unread** on an item; that deliberate
state is preserved while the same dropdown opening remains active. Opening the
dropdown again marks displayed unread items read.

Read state is recipient-scoped and can only be changed by the signed-in owner.
It synchronizes across tabs through the same realtime invalidation stream.

## Realtime delivery and privacy

The browser uses an authenticated server-sent event stream. The stream carries
no token in the URL and no notification content. Database `pg_notify` messages
carry only the recipient routing identifier and are released only when the
surrounding database transaction commits; rollback discards them.

Streams expire with the access token and close after the session is revoked or
the user is deactivated. Reconnecting browsers always reconcile with the durable
inbox, so a missed realtime signal does not lose a notification.

Notification text is plain text. Opening an item asks the backend for an
authorized local target. If the underlying record was deleted or the recipient
can no longer access it, the inbox shows that the linked record is unavailable.

## In-app inbox and email subscriptions

The existing notification catalog and subscription routes manage email
subscriptions. They do not gate this first in-app inbox release. In-app
recipients are explicit user IDs chosen by the domain service that owns the
event; there is no broadcast-to-department fallback. If a future notification
kind needs user opt-out controls, define that behavior in the owning module and
document it before implementing it.

## Developer integration contract

Domain services create notifications inside the same transaction as the domain
event:

```python
await NotificationService.create_notification(
    db,
    user_id=recipient_user_id,
    reference_entity="task",
    reference_id=task.id,
    type="task_assigned",
    message="You have been assigned to a task.",
    actor_id=actor.id,
    dedupe_key=None,
)
```

Rules for new notification types:

1. Keep route handlers thin; decide recipients and text in a domain service.
2. Commit notification rows only with the state change they describe.
3. Do not include secrets, tokens, or sensitive details in messages.
4. Use a database-enforced `dedupe_key` for scheduled or retried events.
5. Resolve navigation targets through the notification target endpoint rather
   than trusting client-supplied URLs.
6. Recheck authorization when opening targets; receiving a notification never
   grants access to the referenced record.
