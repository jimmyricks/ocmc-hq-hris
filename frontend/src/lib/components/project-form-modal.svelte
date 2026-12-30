<script lang="ts">
  import * as Field from "$lib/components/ui/field/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { Textarea } from "$lib/components/ui/textarea/index.js";
  import { Input } from "$lib/components/ui/input/index.js";
  import * as Select from "$lib/components/ui/select/index.js";
  import { untrack } from "svelte";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import * as Drawer from "$lib/components/ui/drawer/index.js";
  import { MediaQuery } from "svelte/reactivity";
  import * as Tabs from "$lib/components/ui/tabs/index.js";
  import DateRangePicker from "$lib/components/ui/date-range-picker.svelte";
  import UserCombobox from "$lib/components/user-combobox.svelte";
  import ProjectMembersPanel from "$lib/components/project-members-panel.svelte";
  import { lookupUsers } from "$lib/api/users";
  import { toast } from "svelte-sonner";
  import { createProject, updateProject } from "$lib/api/project-tasks";
  import { dispatchEntityInvalidation } from "$lib/entity-sync.js";
  import { listWorkspaceTeams } from "$lib/api/workspaces";
  import { useAppState } from "$lib/app-state.svelte.js";
  import {
    PROJECT_TYPE_OPTIONS,
    projectTypeOf,
    type ProjectType,
  } from "$lib/task-manager/project-types.js";
  import type {
    Project,
    ProjectMember,
    User,
  } from "$lib/task-manager/types.js";
  import { cn } from "$lib/utils.js";

  import {
    ICON_OPTIONS,
    PROJECT_TYPE_DEFAULT_ICONS,
  } from "$lib/task-manager/project-icons.js";
  import SettingsIcon from "@lucide/svelte/icons/settings";
  import UsersIcon from "@lucide/svelte/icons/users";
  import CalendarIcon from "@lucide/svelte/icons/calendar";
  import SaveIcon from "@lucide/svelte/icons/save";
  import CheckIcon from "@lucide/svelte/icons/check";
  import { Checkbox } from "$lib/components/ui/checkbox/index.js";
  import * as RadioGroup from "$lib/components/ui/radio-group/index.js";

  interface Props {
    open?: boolean;
    project?: Project | null;
    users?: User[];
    initialTab?: "details" | "members";
    onSaved?: (project: Project) => void;
    onMembersChanged?: (members: ProjectMember[]) => void;
  }

  let {
    open = $bindable(false),
    project = null,
    users = [],
    initialTab = "details",
    onSaved,
    onMembersChanged,
  }: Props = $props();

  const isMobile = new MediaQuery("max-width: 49.999rem");
  const Ui = $derived(isMobile.current ? Drawer : Dialog);

  const appState = useAppState();
  const workspaceContext = $derived(appState.workspaceContext);
  const instanceId = $props.id();
  const fieldId = (base: string) => `${base}-${instanceId}`;

  let isEdit = $derived(Boolean(project?.id));
  let saving = $state(false);
  let activeTab = $state<"details" | "schedule" | "members">("details");
  let name = $state("");
  let color = $state("#45aeee");
  let icon = $state("folder");
  let managerId = $state("");
  let managerError = $state("");

  function searchManagers(search: string) {
    return lookupUsers({ search, pageSize: 8 });
  }

  function selectManager(user: User) {
    managerId = user.id;
    managerError = "";
  }
  let description = $state("");
  let projectType = $state<ProjectType>("general");
  let workspaceId = $state("");
  let teamId = $state("");
  let startDate = $state("");
  let endDate = $state("");
  let isContinuous = $state(false);
  let teams = $state<Array<{ id: string; name: string }>>([]);
  let loadingTeams = $state(false);
  let nameTouched = $state(false);
  let iconTouched = $state(false);
  let dateError = $state("");
  let teamsRequestId = 0;
  let wasOpen = false;

  const canChooseDepartment = $derived(Boolean(workspaceContext?.can_manage));
  const showNameError = $derived(nameTouched && !name.trim());

  const COLORS = [
    "#45aeee",
    "#e8488a",
    "#ee8134",
    "#3db95c",
    "#4ba8c0",
    "#e93f33",
    "#1a1a1a",
    "#54b8f7",
    "#fb5d9b",
    "#eee455",
  ];

  function resetForm() {
    name = project?.name ?? "";
    color = project?.color ?? "#45aeee";
    const savedIconValid = ICON_OPTIONS.some(
      (option) => option.value === project?.icon,
    );
    icon = savedIconValid ? (project?.icon ?? "folder") : "folder";
    iconTouched = savedIconValid;
    managerId = project?.manager_id ?? "";
    managerError = "";
    projectType = projectTypeOf(project?.project_type);
    description = project?.description ?? "";
    teamId = project?.team_id ?? "";
    workspaceId = project?.workspace_id ?? "";
    startDate = project?.start_date?.slice(0, 10) ?? "";
    endDate = project?.end_date?.slice(0, 10) ?? "";
    isContinuous = project?.is_continuous ?? false;
    nameTouched = false;
    dateError = "";
    activeTab = isEdit && initialTab === "members" ? "members" : "details";
  }

  $effect(() => {
    if (open && !wasOpen) untrack(resetForm);
    wasOpen = open;
  });

  $effect(() => {
    const type = projectType;
    if (!iconTouched) {
      icon = PROJECT_TYPE_DEFAULT_ICONS[type] ?? "folder";
    }
  });

  $effect(() => {
    const id = workspaceId;
    if (!open || !id) {
      teams = [];
      loadingTeams = false;
      teamsRequestId += 1;
      return;
    }
    const request = ++teamsRequestId;
    loadingTeams = true;
    listWorkspaceTeams(id)
      .then((rows) => {
        if (request === teamsRequestId) teams = rows;
      })
      .catch(() => {
        if (request === teamsRequestId) teams = [];
      })
      .finally(() => {
        if (request === teamsRequestId) loadingTeams = false;
      });
  });

  function updateContinuous() {
    if (isContinuous) endDate = "";
    dateError = "";
  }

  function contrastColor(hex: string): string {
    const value = hex.replace("#", "");
    if (!/^[0-9a-f]{6}$/i.test(value)) return "#ffffff";
    const red = parseInt(value.slice(0, 2), 16) / 255;
    const green = parseInt(value.slice(2, 4), 16) / 255;
    const blue = parseInt(value.slice(4, 6), 16) / 255;
    const luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue;
    return luminance > 0.62 ? "#1a1a1a" : "#ffffff";
  }

  function validateForm(): boolean {
    if (!managerId) {
      managerError = "Select a project manager.";
      document.getElementById(fieldId("project-manager"))?.focus();
      return false;
    }
    if (!isContinuous && startDate && endDate && endDate < startDate) {
      dateError = "End date must be the same as or after the start date.";
      activeTab = "schedule";
      return false;
    }
    return true;
  }

  async function handleSave() {
    if (!validateForm()) return;
    if (!isEdit && !workspaceContext?.can_manage) {
      toast.error("Supervisor access is required to create projects");
      return;
    }
    saving = true;
    try {
      const data = {
        name: name.trim(),
        project_type: projectType,
        color,
        icon,
        manager_id: managerId || undefined,
        description: description.trim() || undefined,
        team_id: teamId || null,
        workspace_id: workspaceId || null,
        start_date: startDate || null,
        end_date: isContinuous ? null : endDate || null,
        is_continuous: isContinuous,
      };
      const saved =
        isEdit && project?.id
          ? (await updateProject(project.id, data)).data
          : (
              await createProject({
                ...data,
                manager_id: managerId,
                status: "active",
              })
            ).data;
      toast.success(isEdit ? "Project updated" : "Project created");
      open = false;
      dispatchEntityInvalidation("project");
      onSaved?.(saved);
    } catch (err: any) {
      toast.error(err.message || "Failed to save project");
    } finally {
      saving = false;
    }
  }

  function handleSubmit(event: SubmitEvent) {
    event.preventDefault();
    void handleSave();
  }
</script>

{#snippet formBody()}
    <Ui.Header class="mb-0 max-[49.999rem]:p-0">
      <Ui.Title id={fieldId("project-form-title")}>
        {isEdit ? "Configure Project" : "New Project"}
      </Ui.Title>
      <Ui.Description class="max-[49.999rem]:hidden">
        {isEdit
          ? "Update project details and manage the people assigned to it."
          : "Choose a type, manager, and schedule for this project."}
      </Ui.Description>
    </Ui.Header>

    <Tabs.Root bind:value={activeTab} class="mt-4">
      <Tabs.List class="w-full">
        <Tabs.Trigger value="details">
          <SettingsIcon aria-hidden="true" />
          Details
        </Tabs.Trigger>
        <Tabs.Trigger value="schedule">
          <CalendarIcon aria-hidden="true" />
          Schedule
        </Tabs.Trigger>
        {#if isEdit}
          <Tabs.Trigger value="members">
            <UsersIcon aria-hidden="true" />
            Members
          </Tabs.Trigger>
        {/if}
      </Tabs.List>

      <Tabs.Content value="details" class="pt-4">

        <form
          id={fieldId("project-form")}
          aria-labelledby={fieldId("project-form-title")}
          onsubmit={handleSubmit} novalidate>
          <section
            aria-labelledby={fieldId("project-identity-heading")}
            class="space-y-4"
          >
            <div class="grid gap-4 sm:grid-cols-2">
              {#if canChooseDepartment}
                <Field.Field>
                  <Field.Label for={fieldId("project-workspace")}>
                    Department
                  </Field.Label>
                  <Select.Root
                    type="single"
                    value={workspaceId || "none"}
                    onValueChange={(v) => {
                      workspaceId = v === "none" ? "" : v;
                      teamId = "";
                    }}
                    items={[
                      { value: "none", label: "No department" },
                      ...(workspaceContext?.workspaces ?? []).map((workspace) => ({
                        value: workspace.id,
                        label: workspace.name,
                      })),
                    ]}
                  >
                    <Select.Trigger id={fieldId("project-workspace")} class="w-full min-w-0 project-field">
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
              {/if}

              {#if teams.length > 0 || loadingTeams}
                <Field.Field>
                  <Field.Label for={fieldId("project-team")}>
                    Team
                  </Field.Label>
                  <Select.Root
                    type="single"
                    value={teamId || "none"}
                    onValueChange={(v) => (teamId = v === "none" ? "" : v)}
                    disabled={loadingTeams}
                    items={[
                      { value: "none", label: loadingTeams ? "Loading teams..." : "No team" },
                      ...teams.map((team) => ({ value: team.id, label: team.name })),
                    ]}
                  >
                    <Select.Trigger id={fieldId("project-team")} class="w-full min-w-0 project-field">
                      <Select.Value />
                    </Select.Trigger>
                    <Select.Content>
                      <Select.Item value="none" label={loadingTeams ? "Loading teams..." : "No team"}>
                        {loadingTeams ? "Loading teams..." : "No team"}
                      </Select.Item>
                      {#each teams as team (team.id)}
                        <Select.Item value={team.id} label={team.name}>{team.name}</Select.Item>
                      {/each}
                    </Select.Content>
                  </Select.Root>
                </Field.Field>
              {/if}
            </div>

            <Field.Field>
              <Field.Label for={fieldId("project-name")}>
                Project Name <span class="text-destructive" aria-hidden="true">*</span>
              </Field.Label>
              <Input
                id={fieldId("project-name")}
                name="name"
                class={cn("project-field text-sm", showNameError && "border-destructive")}
                bind:value={name}
                placeholder="Project name"
                required
                maxlength={255}
                aria-invalid={showNameError}
                aria-describedby={showNameError
                  ? fieldId("project-name-error")
                  : undefined}
                onblur={() => (nameTouched = true)}
                oninvalid={() => (nameTouched = true)}
              />
              {#if showNameError}
                <Field.Error
                  id={fieldId("project-name-error")}
                  class="mt-1"
                >
                  Enter a project name.
                </Field.Error>
              {/if}
            </Field.Field>

            <Field.Field>
              <Field.Label for={fieldId("project-manager")}>
                Project Manager <span class="text-destructive" aria-hidden="true">*</span>
              </Field.Label>
              <UserCombobox
                id={fieldId("project-manager")}
                bind:value={managerId}
                selectedLabel={users.find((u) => u.id === managerId)
                  ?.full_name ?? ""}
                fetchOptions={searchManagers}
                onSelect={selectManager}
                placeholder="Search managers..."
                size="md"
                showAvatars
                clearOnInput
                invalid={Boolean(managerError)}
                ariaDescribedby={managerError
                  ? fieldId("project-manager-error")
                  : undefined}
              />
              {#if managerError}
                <Field.Error
                  id={fieldId("project-manager-error")}
                  class="mt-1"
                >
                  {managerError}
                </Field.Error>
              {/if}
            </Field.Field>

            <Field.Set>
              <Field.Legend variant="label">Project Type</Field.Legend>
              <RadioGroup.Root bind:value={projectType} class="grid gap-2">
                {#each PROJECT_TYPE_OPTIONS as option (option.value)}
                  <Field.Label for={fieldId(`project-type-${option.value}`)}>
                    <Field.Field orientation="horizontal">
                      <RadioGroup.Item
                        value={option.value}
                        id={fieldId(`project-type-${option.value}`)}
                      />
                      <Field.Content>
                        <Field.Title>{option.label}</Field.Title>
                        <Field.Description>{option.description}</Field.Description>
                      </Field.Content>
                    </Field.Field>
                  </Field.Label>
                {/each}
              </RadioGroup.Root>
            </Field.Set>

            <Field.Field>
              <Field.Label for={fieldId("project-description")}>
                Description
              </Field.Label>
              <Textarea
                id={fieldId("project-description")}
                name="description"
                class="min-h-24 resize-none text-sm project-field"
                bind:value={description}
                placeholder="Add project details..."></Textarea>
            </Field.Field>
          </section>

          <section
            aria-labelledby={fieldId("project-appearance-heading")}
            class="mt-8 space-y-4"
          >
            <h3
              id={fieldId("project-appearance-heading")}
              class="font-semibold"
            >
              Appearance
            </h3>
            <div class="grid gap-4">
              <Field.Set>
                <Field.Legend variant="label">Color</Field.Legend>
                <div class="flex flex-wrap gap-2">
                  {#each COLORS as choice (choice)}
                    <button
                      type="button"
                      class="grid size-12 place-items-center rounded-full border-2 border-transparent transition-transform hover:scale-105 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
                      class:border-foreground={color === choice}
                      style:background-color={choice}
                      onclick={() => (color = choice)}
                      aria-label={`Select color ${choice}`}
                      aria-pressed={color === choice}
                    >
                      {#if color === choice}
                        <CheckIcon
                          class="size-5"
                          style={`color:${contrastColor(choice)}`}
                          aria-hidden="true"
                        />
                      {/if}
                    </button>
                  {/each}
                </div>
              </Field.Set>

              <Field.Set>
                <Field.Legend variant="label">Icon</Field.Legend>
                <div class="flex flex-wrap gap-2">
                  {#each ICON_OPTIONS as option (option.value)}
                    {@const IconComponent = option.icon}
                    <button
                      type="button"
                      class={cn(
                        "grid size-12 place-items-center rounded-lg border border-border transition-colors hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary",
                        icon === option.value &&
                          "border-primary bg-primary/5 text-primary",
                      )}
                      onclick={() => {
                        icon = option.value;
                        iconTouched = true;
                      }}
                      aria-label={`Select ${option.label} icon`}
                      title={option.label}
                      aria-pressed={icon === option.value}
                    >
                      <IconComponent weight="fill" class="size-5" aria-hidden="true" />
                    </button>
                  {/each}
                </div>
              </Field.Set>
            </div>
          </section>
        </form>
      </Tabs.Content>

      <Tabs.Content value="schedule" class="pt-4">
        <section
          aria-labelledby={fieldId("project-schedule-heading")}
          class="space-y-4"
        >
          <h3 id={fieldId("project-schedule-heading")} class="font-semibold">
            Schedule
          </h3>
          <Field.Field data-invalid={Boolean(dateError) || undefined}>
            <Field.Label for={fieldId("project-dates")}>
              Start and End Dates
            </Field.Label>
            <DateRangePicker
              id={fieldId("project-dates")}
              label="Start and End Dates"
              bind:start={startDate}
              bind:end={endDate}
              invalid={Boolean(dateError)}
              ariaDescribedby={dateError
                ? fieldId("project-date-error")
                : undefined}
              onValueChange={() => (dateError = "")}
            />
            {#if isContinuous}
              <Field.Description>
                Continuous projects use the start date only — pick just the first date.
              </Field.Description>
            {/if}
            {#if dateError}
              <Field.Error
                id={fieldId("project-date-error")}
                class="mt-1"
              >
                {dateError}
              </Field.Error>
            {/if}
          </Field.Field>
          <Field.Field orientation="horizontal">
            <Checkbox
              id={fieldId("project-continuous")}
              name="is_continuous"
              checked={isContinuous}
              onCheckedChange={(checked) => {
                isContinuous = checked === true;
                updateContinuous();
              }}
            />
            <Field.Content>
              <Field.Label for={fieldId("project-continuous")}>Continuous project</Field.Label>
              <Field.Description>No fixed end date</Field.Description>
            </Field.Content>
          </Field.Field>
        </section>
      </Tabs.Content>

      {#if isEdit}
        <Tabs.Content value="members" class="pt-4">

          <ProjectMembersPanel
            {project}
            {open}
            active={open && activeTab === "members"}
            onChanged={onMembersChanged}
          />
        </Tabs.Content>
      {/if}
    </Tabs.Root>
{/snippet}

{#snippet formFooter()}
    <Ui.Footer class="gap-2 mt-8 max-[49.999rem]:mt-0">
      {#if activeTab !== "members"}
        <Button
          variant={isMobile.current ? "outline" : "ghost"}
          type="button"
          class="max-[49.999rem]:w-full"
          onclick={() => (open = false)}
        >
          Cancel
        </Button>
        <Button
          type="submit"
          form={fieldId("project-form")}
          disabled={saving}
          class="max-[49.999rem]:order-first max-[49.999rem]:w-full"
        >
          <SaveIcon class="size-4" aria-hidden="true" />
          {saving ? "Saving..." : isEdit ? "Save Changes" : "Create Project"}
        </Button>
      {:else}
        <Button
          type="button"
          class="max-[49.999rem]:w-full"
          onclick={() => (open = false)}
        >
          Done
        </Button>
      {/if}
    </Ui.Footer>
{/snippet}

{#if isMobile.current}
  <Drawer.Root bind:open direction="bottom">
    <Drawer.Content class="max-h-[90dvh] gap-0 p-0 [&>div:first-child]:!hidden">
      <div class="flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto p-4 pb-10 [mask-image:linear-gradient(to_bottom,black_calc(100%_-_2rem),transparent)]">
        {@render formBody()}
      </div>
      {@render formFooter()}
    </Drawer.Content>
  </Drawer.Root>
{:else}
  <Dialog.Root bind:open>
    <Dialog.Content class="max-h-[95dvh] max-w-2xl! overflow-y-auto">
      {@render formBody()}
      {@render formFooter()}
    </Dialog.Content>
  </Dialog.Root>
{/if}

<style>
  .project-field:user-invalid {
    border-color: var(--color-destructive);
  }
</style>
