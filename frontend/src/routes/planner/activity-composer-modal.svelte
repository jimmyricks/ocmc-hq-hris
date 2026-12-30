<script lang="ts">
  import * as Field from "$lib/components/ui/field/index.js";
  import * as Alert from "$lib/components/ui/alert/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { Textarea } from "$lib/components/ui/textarea/index.js";
  import { Input } from "$lib/components/ui/input/index.js";
  import * as Select from "$lib/components/ui/select/index.js";
    import ResponsiveDialog from "$lib/components/responsive-dialog.svelte";
  import { dialogParts, isMobileDialog } from "$lib/components/responsive-dialog-parts.svelte.js";
  import DatePicker from "$lib/components/ui/date-picker.svelte";
  import DateRangePicker from "$lib/components/ui/date-range-picker.svelte";
  import DateTimePicker from "$lib/components/ui/date-time-picker.svelte";
  import { workspaceApi } from "$lib/workspaces/api";
  import { listWorkspaceTeams } from "$lib/api/workspaces";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { Checkbox } from "$lib/components/ui/checkbox/index.js";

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
    if (!activityTitle.trim()) {
      composerError = "Enter an activity title.";
      return;
    }
    if (!activityStartsAt || !activityEndsAt) {
      composerError = "Choose both the start and end.";
      return;
    }
    const workspaceId = composerWorkspaceId || undefined;
    if (new Date(activityEndsAt) <= new Date(activityStartsAt)) {
      composerError = "The activity end must be later than its start.";
      return;
    }
    if (recurrence !== "none" && !recurrenceUntil) {
      composerError = "Choose when the recurring activity ends.";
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
  const Ui = $derived(dialogParts());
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

<ResponsiveDialog bind:open class="max-h-[95dvh] overflow-y-auto max-w-xl!" labelledBy="planned-activity-title">
  {#snippet body()}
    <Ui.Header class="mb-0! max-[49.999rem]:p-0">
      <Ui.Title id="planned-activity-title">
        Add Planned Activity
      </Ui.Title>
      <Ui.Description class="max-[49.999rem]:hidden">
        Add an event, milestone, lesson, or recurring series.
      </Ui.Description>
    </Ui.Header>

    <form
      id="activity-form"
      class="flex min-w-0 flex-col gap-5 py-4"
      aria-labelledby="planned-activity-title"
      onsubmit={(event) => {
        event.preventDefault();
        void createActivity();
      }} novalidate>
      <Field.Field>
        <Field.Label for="planner-title">Title</Field.Label>
        <Input
          type="text"
          id="planner-title"
          class="text-sm"
          placeholder="Activity name"
          bind:value={activityTitle}
          maxlength={255}
          required
        />
      </Field.Field>

      <Field.Field>
        <Field.Label for="planner-description">Description</Field.Label>
        <Textarea
          id="planner-description"
          class="min-h-[96px] resize-none text-sm"
          placeholder="Add details..."
          bind:value={activityDescription}></Textarea>
      </Field.Field>

      <Field.Field>
        <Field.Label for="planner-department">Department</Field.Label>
        <Select.Root
          type="single"
          value={activityWorkspaceId || "none"}
          onValueChange={(v) => {
            activityWorkspaceId = v === "none" ? "" : v;
            activityTeamId = "";
            activityResourceId = "";
          }}
          items={[
            { value: "none", label: "No department" },
            ...(workspaceContext?.workspaces ?? []).map((workspace) => ({
              value: workspace.id,
              label: workspace.name,
            })),
          ]}
        >
          <Select.Trigger id="planner-department" class="w-full min-w-0">
            <Select.Value />
          </Select.Trigger>
          <Select.Content>
            <Select.Item value="none" label="No department">No department</Select.Item>
            {#each workspaceContext?.workspaces ?? [] as workspace (workspace.id)}
              <Select.Item value={workspace.id} label={workspace.name}>{workspace.name}</Select.Item>
            {/each}
          </Select.Content>
        </Select.Root>
      </Field.Field>

      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Field.Field>
          <Field.Label for="planner-type">Activity type</Field.Label>
          <Select.Root
            type="single"
            value={activityType}
            onValueChange={(value) => {
              activityType = value;
              if (["holiday", "non_working"].includes(value)) {
                activityAllDay = true;
                enableAllDay();
              } else {
                activityAllDay = false;
              }
            }}
            items={["plan", "milestone", "event", "lesson", "recording", "holiday", "non_working"].map((kind) => ({
              value: kind,
              label: activityTypeLabel(kind),
            }))}
          >
            <Select.Trigger id="planner-type" class="w-full min-w-0">
              <Select.Value />
            </Select.Trigger>
            <Select.Content>
              {#each ["plan", "milestone", "event", "lesson", "recording", "holiday", "non_working"] as kind (kind)}
                <Select.Item value={kind} label={activityTypeLabel(kind)}>{activityTypeLabel(kind)}</Select.Item>
              {/each}
            </Select.Content>
          </Select.Root>
        </Field.Field>

        {#if !activityAllDay}
          <Field.Field>
            <Field.Label for="planner-recurrence">Repeat</Field.Label>
            <Select.Root
              type="single"
              bind:value={recurrence}
              items={[
                { value: "none", label: "Does not repeat" },
                { value: "daily", label: "Daily" },
                { value: "weekly", label: "Weekly" },
                { value: "monthly", label: "Monthly" },
              ]}
            >
              <Select.Trigger id="planner-recurrence" class="w-full min-w-0">
                <Select.Value />
              </Select.Trigger>
              <Select.Content>
                <Select.Item value="none" label="Does not repeat">Does not repeat</Select.Item>
                <Select.Item value="daily" label="Daily">Daily</Select.Item>
                <Select.Item value="weekly" label="Weekly">Weekly</Select.Item>
                <Select.Item value="monthly" label="Monthly">Monthly</Select.Item>
              </Select.Content>
            </Select.Root>
          </Field.Field>
        {/if}
      </div>

      {#if teams.length > 0}
        <Field.Field>
          <Field.Label for="planner-team">Team (optional)</Field.Label>
          <Select.Root
            type="single"
            value={activityTeamId || "none"}
            onValueChange={(v) => (activityTeamId = v === "none" ? "" : v)}
            items={[
              { value: "none", label: "No team" },
              ...teams.map((team) => ({ value: team.id, label: team.name })),
            ]}
          >
            <Select.Trigger id="planner-team" class="w-full min-w-0">
              <Select.Value />
            </Select.Trigger>
            <Select.Content>
              <Select.Item value="none" label="No team">No team</Select.Item>
              {#each teams as team (team.id)}
                <Select.Item value={team.id} label={team.name}>{team.name}</Select.Item>
              {/each}
            </Select.Content>
          </Select.Root>
        </Field.Field>
      {/if}

      {#if activityAllDay}
        <Field.Field>
          <Field.Label for="planner-dates">Dates</Field.Label>
          <DateRangePicker
            id="planner-dates"
            label="Activity dates"
            start={activityStartsAt.slice(0, 10)}
            end={finalAllDayDate()}
            onValueChange={(start, end) => {
              setActivityDateTimePart("start", "date", start);
              setAllDayEndDate(end);
            }}
          />
        </Field.Field>
      {:else}
        <div class="grid gap-4 sm:grid-cols-2">
          <Field.Field>
            <Field.Label for="planner-start-date">Starts</Field.Label>
            <DateTimePicker
              id="planner-start"
              label="Starts"
              bind:value={activityStartsAt}
            />
          </Field.Field>

          <Field.Field>
            <Field.Label for="planner-end-date">Ends</Field.Label>
            <DateTimePicker
              id="planner-end"
              label="Ends"
              bind:value={activityEndsAt}
            />
          </Field.Field>
        </div>
      {/if}

      <Field.Field orientation="horizontal">
        <Checkbox
          id="planner-all-day"
          checked={activityAllDay}
          onCheckedChange={(checked) => {
            activityAllDay = checked === true;
            if (activityAllDay) enableAllDay();
          }}
        />
        <Field.Label for="planner-all-day" class="font-normal">All-day activity</Field.Label>
      </Field.Field>

      {#if recurrence !== "none" && !activityAllDay}
        <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <Field.Field>
            <Field.Label for="planner-interval">Repeat every</Field.Label>
            <Input
              id="planner-interval"
              class="text-sm"
              type="number"
              min="1"
              max="52"
              bind:value={recurrenceInterval}
              required
            />
          </Field.Field>
          <Field.Field>
            <Field.Label for="planner-until">Repeat through</Field.Label>
            <DatePicker
              id="planner-until"
              label="Repeat through"
              bind:value={recurrenceUntil}
            />
          </Field.Field>
        </div>
      {/if}

      <Field.Field>
        <Field.Label for="planner-resource">
          Reserve resource (optional)
        </Field.Label>
        <Select.Root
          type="single"
          value={activityResourceId || "none"}
          onValueChange={(v) => (activityResourceId = v === "none" ? "" : v)}
          items={[
            { value: "none", label: "No resource" },
            ...filteredResources.map((resource) => ({
              value: resource.id,
              label: `${resource.name} · ${resource.resource_type}`,
            })),
          ]}
        >
          <Select.Trigger id="planner-resource" class="w-full min-w-0">
            <Select.Value />
          </Select.Trigger>
          <Select.Content>
            <Select.Item value="none" label="No resource">No resource</Select.Item>
            {#each filteredResources as resource (resource.id)}
              <Select.Item value={resource.id} label={`${resource.name} · ${resource.resource_type}`}>
                {resource.name} · {resource.resource_type}
              </Select.Item>
            {/each}
          </Select.Content>
        </Select.Root>
      </Field.Field>

      {#if composerError}
        <Alert.Root variant="destructive">
          {composerError}
        </Alert.Root>
      {/if}

    </form>
  {/snippet}

  {#snippet footer()}
    <Ui.Footer class="mt-2 gap-2">
      <Button variant={isMobileDialog() ? "outline" : "ghost"}
        type="button"
        class="max-[49.999rem]:w-full"
        onclick={() => (open = false)}
      >
        Cancel
      </Button>
      <Button
        type="submit"
        form="activity-form"
        disabled={activitySaving || !canManage}
        class="max-[49.999rem]:order-first max-[49.999rem]:w-full"
      >
        {@render plusIcon("size-4")}
        {activitySaving ? "Saving…" : "Create activity"}
      </Button>
    </Ui.Footer>
  {/snippet}
</ResponsiveDialog>
