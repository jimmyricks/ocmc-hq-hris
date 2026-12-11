<script lang="ts">
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import { workspaceApi } from "$lib/workspaces/api";
  import { listWorkspaceTeams } from "$lib/api/workspaces";
  import { useAppState } from "$lib/app-state.svelte.js";

  interface Props {
    open?: boolean;
    onCreated?: () => void | Promise<void>;
  }

  let { open = $bindable(false), onCreated }: Props = $props();

  const appState = useAppState();
  const workspaceContext = $derived(appState.workspaceContext);
  const canManage = $derived(
    Boolean(
      workspaceContext?.capabilities?.can_manage_active_workspace ??
        workspaceContext?.can_manage,
    ),
  );
  let activityWorkspaceId = $state("");
  const composerWorkspaceId = $derived(activityWorkspaceId);

  let activitySaving = $state(false);
  let composerError = $state("");
  let activityTitle = $state("");
  let activityDescription = $state("");
  let activityType = $state("plan");
  let activityAllDay = $state(false);
  let activityTeamId = $state("");
  let activityResourceId = $state("");
  let activityStartsAt = $state("");
  let activityEndsAt = $state("");
  let recurrence = $state("none");
  let recurrenceUntil = $state("");
  let recurrenceInterval = $state("1");
  let wasOpen = false;
  let resources = $state<
    Array<{
      id: string;
      workspace_id: string | null;
      name: string;
      resource_type: string;
    }>
  >([]);
  let teams = $state<Array<{ id: string; name: string }>>([]);
  const filteredResources = $derived(
    resources.filter(
      (resource) => (resource.workspace_id ?? "") === composerWorkspaceId,
    ),
  );
  const selectedComposerWorkspace = $derived(
    workspaceContext?.workspaces.find(
      (workspace) => workspace.id === composerWorkspaceId,
    ),
  );

  function dateKey(date: Date) {
    const year = date.getFullYear();
    const monthValue = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");
    return `${year}-${monthValue}-${day}`;
  }

  function localDateTimeValue(date: Date) {
    const local = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
    return local.toISOString().slice(0, 16);
  }

  function finalAllDayDate() {
    if (!activityEndsAt) return "";
    const end = new Date(activityEndsAt);
    end.setDate(end.getDate() - 1);
    return dateKey(end);
  }

  function enableAllDay() {
    const startDate = activityStartsAt.slice(0, 10) || dateKey(new Date());
    const start = new Date(`${startDate}T00:00`);
    activityStartsAt = localDateTimeValue(start);
    start.setDate(start.getDate() + 1);
    activityEndsAt = localDateTimeValue(start);
    recurrence = "none";
  }

  function setActivityDateTimePart(
    field: "start" | "end",
    part: "date" | "time",
    value: string,
  ) {
    const current = field === "start" ? activityStartsAt : activityEndsAt;
    const date = part === "date" ? value : current.slice(0, 10);
    const time =
      part === "time"
        ? value
        : current.slice(11, 16) || (part === "date" ? "09:00" : "");
    const next = date ? `${date}T${time || "00:00"}` : "";
    if (field === "start") activityStartsAt = next;
    else activityEndsAt = next;
  }

  function setAllDayEndDate(value: string) {
    if (!value) {
      activityEndsAt = "";
      return;
    }
    const endDate = new Date(`${value}T00:00`);
    endDate.setDate(endDate.getDate() + 1);
    activityEndsAt = localDateTimeValue(endDate);
  }

  function activityTypeLabel(kind: string) {
    if (kind === "non_working") return "Special non-working day";
    const label = kind.replaceAll("_", " ");
    return label.charAt(0).toUpperCase() + label.slice(1);
  }

  function resetForm() {
    activityTitle = "";
    activityDescription = "";
    activityType = "plan";
    activityAllDay = false;
    activityTeamId = "";
    activityResourceId = "";
    const starts = new Date();
    starts.setMinutes(0, 0, 0);
    starts.setHours(starts.getHours() + 1);
    const ends = new Date(starts);
    ends.setHours(ends.getHours() + 1);
    activityStartsAt = localDateTimeValue(starts);
    activityEndsAt = localDateTimeValue(ends);
    recurrence = "none";
    const until = new Date(starts);
    until.setDate(until.getDate() + 28);
    recurrenceUntil = dateKey(until);
    recurrenceInterval = "1";
    composerError = "";
  }

  async function initializeForm() {
    resetForm();
    activityWorkspaceId = "";
    try {
      resources = await workspaceApi.getResources();
    } catch (error: any) {
      composerError = error.message || "Resources could not be loaded.";
    }
  }

  async function createActivity() {
    if (!activityTitle.trim() || !activityStartsAt || !activityEndsAt) return;
    const workspaceId = composerWorkspaceId || undefined;
    if (new Date(activityEndsAt) <= new Date(activityStartsAt)) {
      composerError = "The activity end must be later than its start.";
      return;
    }

    activitySaving = true;
    composerError = "";
    try {
      const common = {
        title: activityTitle.trim(),
        description: activityDescription.trim() || undefined,
        team_id: activityTeamId || undefined,
        workspace_id: workspaceId,
        starts_at: activityAllDay
          ? `${activityStartsAt.slice(0, 10)}T00:00:00`
          : new Date(activityStartsAt).toISOString(),
        ends_at: activityAllDay
          ? `${activityEndsAt.slice(0, 10)}T00:00:00`
          : new Date(activityEndsAt).toISOString(),
        timezone: selectedComposerWorkspace?.timezone ?? "UTC",
        resource_id: activityResourceId || undefined,
      };
      if (recurrence === "none") {
        await workspaceApi.createEvent({
          ...common,
          event_type: activityType,
          all_day: activityAllDay,
        });
      } else {
        const startWeekday = (new Date(activityStartsAt).getDay() + 6) % 7;
        await workspaceApi.createSeries({
          ...common,
          event_type: ["lesson", "recording", "event"].includes(activityType)
            ? activityType
            : "event",
          frequency: recurrence,
          interval: Number(recurrenceInterval) || 1,
          weekdays: recurrence === "weekly" ? [startWeekday] : [],
          until_date: recurrenceUntil,
        });
      }
      open = false;
      await onCreated?.();
    } catch (error: any) {
      composerError = error.message || "The activity could not be saved.";
    } finally {
      activitySaving = false;
    }
  }

  $effect(() => {
    if (open && !wasOpen) void initializeForm();
    wasOpen = open;
  });

  $effect(() => {
    if (!open || !composerWorkspaceId) {
      teams = [];
      return;
    }
    listWorkspaceTeams(composerWorkspaceId)
      .then((rows) => (teams = rows))
      .catch(() => (teams = []));
  });
</script>

{#snippet plusIcon(className: string)}
  <svg
    xmlns="http://www.w3.org/2000/svg"
    viewBox="0 0 24 24"
    fill="currentColor"
    class={className}
    aria-hidden="true"
  >
    <path
      fill-rule="evenodd"
      clip-rule="evenodd"
      d="M12 3.75C12.4142 3.75 12.75 4.08579 12.75 4.5V11.25H19.5C19.9142 11.25 20.25 11.5858 20.25 12C20.25 12.4142 19.9142 12.75 19.5 12.75H12.75V19.5C12.75 19.9142 12.4142 20.25 12 20.25C11.5858 20.25 11.25 19.9142 11.25 19.5V12.75H4.5C4.08579 12.75 3.75 12.4142 3.75 12C3.75 11.5858 4.08579 11.25 4.5 11.25H11.25V4.5C11.25 4.08579 11.5858 3.75 12 3.75Z"
    />
  </svg>
{/snippet}

<Dialog.Root bind:open>
  <Dialog.Content
    class="max-h-[95vh] overflow-y-auto max-w-xl!"
    aria-labelledby="planned-activity-title"
  >
    <Dialog.Header class="mb-0!">
      <Dialog.Title id="planned-activity-title">
        Add Planned Activity
      </Dialog.Title>
      <Dialog.Description>
        Add an event, milestone, lesson, or recurring series.
      </Dialog.Description>
    </Dialog.Header>

    <form
      class="flex min-w-0 flex-col gap-4 py-4"
      aria-labelledby="planned-activity-title"
      onsubmit={(event) => {
        event.preventDefault();
        void createActivity();
      }}
    >
      <fieldset class="fieldset">
        <label class="label" for="planner-title">Title</label>
        <input
          type="text"
          id="planner-title"
          class="input w-full"
          placeholder="Activity name"
          bind:value={activityTitle}
          maxlength={255}
          required
        />
      </fieldset>

      <fieldset class="fieldset">
        <label class="label" for="planner-description">Description</label>
        <textarea
          id="planner-description"
          class="textarea w-full min-h-[96px] resize-none"
          placeholder="Add details..."
          bind:value={activityDescription}></textarea>
      </fieldset>

      <fieldset class="fieldset">
        <label class="label" for="planner-department">Department</label>
        <select
          id="planner-department"
          class="select w-full"
          bind:value={activityWorkspaceId}
          onchange={() => {
            activityTeamId = "";
            activityResourceId = "";
          }}
        >
          <option value="">No department</option>
          {#each workspaceContext?.workspaces ?? [] as workspace (workspace.id)}
            <option value={workspace.id}>{workspace.name}</option>
          {/each}
        </select>
      </fieldset>

      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <fieldset class="fieldset">
          <label class="label" for="planner-type">Activity type</label>
          <select
            id="planner-type"
            class="select w-full"
            bind:value={activityType}
            onchange={(event) => {
              const value = event.currentTarget.value;
              if (["holiday", "non_working"].includes(value)) {
                activityAllDay = true;
                enableAllDay();
              } else {
                activityAllDay = false;
              }
            }}
          >
            {#each ["plan", "milestone", "event", "lesson", "recording", "holiday", "non_working"] as kind (kind)}
              <option value={kind}>{activityTypeLabel(kind)}</option>
            {/each}
          </select>
        </fieldset>

        {#if !activityAllDay}
          <fieldset class="fieldset">
            <label class="label" for="planner-recurrence">Repeat</label>
            <select
              id="planner-recurrence"
              class="select w-full"
              bind:value={recurrence}
            >
              <option value="none">Does not repeat</option>
              <option value="daily">Daily</option>
              <option value="weekly">Weekly</option>
              <option value="monthly">Monthly</option>
            </select>
          </fieldset>
        {/if}
      </div>

      {#if teams.length > 0}
        <fieldset class="fieldset">
          <label class="label" for="planner-team">Team (optional)</label>
          <select
            id="planner-team"
            class="select w-full"
            bind:value={activityTeamId}
          >
            <option value="">No team</option>
            {#each teams as team (team.id)}
              <option value={team.id}>{team.name}</option>
            {/each}
          </select>
        </fieldset>
      {/if}

      {#if activityAllDay}
        <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <fieldset class="fieldset">
            <legend class="label">Starts</legend>
            <label class="sr-only" for="planner-start-date">Start date</label>
            <input
              type="date"
              id="planner-start-date"
              class="input w-full"
              value={activityStartsAt.slice(0, 10)}
              oninput={(event) =>
                setActivityDateTimePart(
                  "start",
                  "date",
                  event.currentTarget.value,
                )}
              required
            />
          </fieldset>
          <fieldset class="fieldset">
            <legend class="label">Ends</legend>
            <label class="sr-only" for="planner-end-date">End date</label>
            <input
              type="date"
              id="planner-end-date"
              class="input w-full"
              value={finalAllDayDate()}
              min={activityStartsAt.slice(0, 10)}
              oninput={(event) => setAllDayEndDate(event.currentTarget.value)}
              required
            />
          </fieldset>
        </div>
      {:else}
        <div class="grid grid-cols-1 gap-4">
          <fieldset class="fieldset">
            <legend class="label">Starts</legend>
            <div
              class="grid grid-cols-2 gap-2 sm:grid-cols-[minmax(0,1fr)_9rem]"
            >
              <div>
                <label class="sr-only" for="planner-start-date">
                  Start date
                </label>
                <input
                  type="date"
                  id="planner-start-date"
                  class="input w-full"
                  value={activityStartsAt.slice(0, 10)}
                  oninput={(event) =>
                    setActivityDateTimePart(
                      "start",
                      "date",
                      event.currentTarget.value,
                    )}
                  required
                />
              </div>
              <div>
                <label class="sr-only" for="planner-start-time">
                  Start time
                </label>
                <input
                  type="time"
                  id="planner-start-time"
                  class="input w-full"
                  value={activityStartsAt.slice(11, 16)}
                  oninput={(event) =>
                    setActivityDateTimePart(
                      "start",
                      "time",
                      event.currentTarget.value,
                    )}
                  required
                />
              </div>
            </div>
          </fieldset>

          <fieldset class="fieldset">
            <legend class="label">Ends</legend>
            <div
              class="grid grid-cols-2 gap-2 sm:grid-cols-[minmax(0,1fr)_9rem]"
            >
              <div>
                <label class="sr-only" for="planner-end-date">End date</label>
                <input
                  type="date"
                  id="planner-end-date"
                  class="input w-full"
                  value={activityEndsAt.slice(0, 10)}
                  min={activityStartsAt.slice(0, 10)}
                  oninput={(event) =>
                    setActivityDateTimePart(
                      "end",
                      "date",
                      event.currentTarget.value,
                    )}
                  required
                />
              </div>
              <div>
                <label class="sr-only" for="planner-end-time">End time</label>
                <input
                  type="time"
                  id="planner-end-time"
                  class="input w-full"
                  value={activityEndsAt.slice(11, 16)}
                  oninput={(event) =>
                    setActivityDateTimePart(
                      "end",
                      "time",
                      event.currentTarget.value,
                    )}
                  required
                />
              </div>
            </div>
          </fieldset>
        </div>
      {/if}

      <label class="flex items-center gap-3 text-sm" for="planner-all-day">
        <input
          id="planner-all-day"
          class="checkbox checkbox-sm"
          type="checkbox"
          bind:checked={activityAllDay}
          onchange={() => {
            if (activityAllDay) enableAllDay();
          }}
        />
        All-day activity
      </label>

      {#if recurrence !== "none" && !activityAllDay}
        <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <fieldset class="fieldset">
            <label class="label" for="planner-interval">Repeat every</label>
            <input
              id="planner-interval"
              type="number"
              min="1"
              max="52"
              class="input w-full"
              bind:value={recurrenceInterval}
              required
            />
          </fieldset>
          <fieldset class="fieldset">
            <label class="label" for="planner-until">Repeat through</label>
            <input
              id="planner-until"
              type="date"
              class="input w-full"
              bind:value={recurrenceUntil}
              required
            />
          </fieldset>
        </div>
      {/if}

      <fieldset class="fieldset">
        <label class="label" for="planner-resource">
          Reserve resource (optional)
        </label>
        <select
          id="planner-resource"
          class="select w-full"
          bind:value={activityResourceId}
        >
          <option value="">No resource</option>
          {#each filteredResources as resource (resource.id)}
            <option value={resource.id}>
              {resource.name} · {resource.resource_type}
            </option>
          {/each}
        </select>
      </fieldset>

      {#if composerError}
        <p
          class="rounded-lg border border-error/20 bg-error/5 px-3 py-2 text-sm text-error"
          role="alert"
        >
          {composerError}
        </p>
      {/if}

      <Dialog.Footer class="mt-2 gap-2">
        <button
          type="button"
          onclick={() => (open = false)}
          class="btn btn-outline border-base-300 btn-sm"
        >
          Cancel
        </button>
        <button
          type="submit"
          disabled={activitySaving || !canManage}
          class="btn btn-primary btn-sm gap-1.5"
        >
          {@render plusIcon("size-4")}
          {activitySaving ? "Saving…" : "Create activity"}
        </button>
      </Dialog.Footer>
    </form>
  </Dialog.Content>
</Dialog.Root>
