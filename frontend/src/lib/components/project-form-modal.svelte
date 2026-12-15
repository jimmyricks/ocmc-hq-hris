<script lang="ts">
  import * as Field from "$lib/components/ui/field/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { Textarea } from "$lib/components/ui/textarea/index.js";
  import { Input } from "$lib/components/ui/input/index.js";
  import * as Select from "$lib/components/ui/select/index.js";
  import { untrack } from "svelte";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import * as Tabs from "$lib/components/ui/tabs/index.js";
  import DatePicker from "$lib/components/ui/date-picker.svelte";
  import UserCombobox from "$lib/components/user-combobox.svelte";
  import ProjectMembersPanel from "$lib/components/project-members-panel.svelte";
  import { lookupUsers } from "$lib/api/users";
  import { toast } from "svelte-sonner";
  import { createProject, updateProject } from "$lib/api/project-tasks";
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

  import FolderIcon from "@lucide/svelte/icons/folder";
  import BriefcaseIcon from "@lucide/svelte/icons/briefcase";
  import RocketIcon from "@lucide/svelte/icons/rocket";
  import CodeIcon from "@lucide/svelte/icons/code";
  import PaletteIcon from "@lucide/svelte/icons/palette";
  import MegaphoneIcon from "@lucide/svelte/icons/megaphone";
  import SettingsIcon from "@lucide/svelte/icons/settings";
  import UsersIcon from "@lucide/svelte/icons/users";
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

  const appState = useAppState();
  const workspaceContext = $derived(appState.workspaceContext);
  const instanceId = $props.id();
  const fieldId = (base: string) => `${base}-${instanceId}`;

  let isEdit = $derived(Boolean(project?.id));
  let saving = $state(false);
  let activeTab = $state<"details" | "members">("details");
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

  const ICON_OPTIONS = [
    { value: "folder", label: "Folder", icon: FolderIcon },
    { value: "briefcase", label: "Briefcase", icon: BriefcaseIcon },
    { value: "rocket", label: "Rocket", icon: RocketIcon },
    { value: "code", label: "Code", icon: CodeIcon },
    { value: "design", label: "Design", icon: PaletteIcon },
    { value: "marketing", label: "Marketing", icon: MegaphoneIcon },
  ];

  function resetForm() {
    name = project?.name ?? "";
    color = project?.color ?? "#45aeee";
    icon = ICON_OPTIONS.some((option) => option.value === project?.icon)
      ? (project?.icon ?? "folder")
      : "folder";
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

  function setStartDate(value: string) {
    startDate = value;
    dateError = "";
  }

  function setEndDate(value: string) {
    endDate = value;
    dateError = "";
  }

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
      document.getElementById(fieldId("project-end-date"))?.focus();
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

<Dialog.Root bind:open>
  <Dialog.Content
    class="max-h-[95dvh] max-w-2xl! overflow-y-auto"
  >
    <Dialog.Header class="mb-0">
      <Dialog.Title id={fieldId("project-form-title")}>
        {isEdit ? "Configure Project" : "New Project"}
      </Dialog.Title>
      <Dialog.Description>
        {isEdit
          ? "Update project details and manage the people assigned to it."
          : "Choose a type, manager, and schedule for this project."}
      </Dialog.Description>
    </Dialog.Header>

    <Tabs.Root bind:value={activeTab} class="mt-4">
      <Tabs.List class="w-full">
        <Tabs.Trigger value="details">
          <SettingsIcon aria-hidden="true" />
          Details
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
          onsubmit={handleSubmit}
        >
          <section
            aria-labelledby={fieldId("project-identity-heading")}
            class="space-y-4"
          >
            <div class="grid">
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
                Project Name <span aria-hidden="true">*</span>
              </Field.Label>
              <Input
                id={fieldId("project-name")}
                name="name"
                class={cn("project-field", showNameError && "border-destructive")}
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
                <p
                  id={fieldId("project-name-error")}
                  class="mt-1 text-sm text-destructive"
                  role="alert"
                >
                  Enter a project name.
                </p>
              {/if}
            </Field.Field>

            <Field.Field>
              <Field.Label for={fieldId("project-manager")}>
                Project Manager <span aria-hidden="true">*</span>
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
                <p
                  id={fieldId("project-manager-error")}
                  class="mt-1 text-sm text-destructive"
                  role="alert"
                >
                  {managerError}
                </p>
              {/if}
            </Field.Field>

            <Field.Set>
              <Field.Legend variant="label">Project Type</Field.Legend>
              <RadioGroup.Root bind:value={projectType} class="grid gap-2">
                {#each PROJECT_TYPE_OPTIONS as option (option.value)}
                  <label
                    class={cn(
                      "flex min-h-12 cursor-pointer items-start gap-3 rounded-xl border border-border p-3 transition-colors",
                      projectType === option.value &&
                        "border-primary bg-primary/5",
                    )}
                  >
                    <RadioGroup.Item
                      value={option.value}
                      class="mt-1"
                      aria-label={option.label}
                    />
                    <span>
                      <span class="block font-medium">{option.label}</span>
                      <span
                        class="mt-1 block text-sm leading-5 text-foreground/65"
                      >
                        {option.description}
                      </span>
                    </span>
                  </label>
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
                class="min-h-24 resize-none project-field"
                bind:value={description}
                placeholder="Add project details..."></Textarea>
            </Field.Field>
          </section>

          <section
            aria-labelledby={fieldId("project-schedule-heading")}
            class="space-y-4"
          >
            <h3 id={fieldId("project-schedule-heading")} class="font-semibold">
              Schedule
            </h3>
            <div class="grid gap-4">
              <Field.Field>
                <Field.Label for={fieldId("project-start-date")}>
                  Start Date
                </Field.Label>
                <DatePicker
                  id={fieldId("project-start-date")}
                  name="start_date"
                  label="Start Date"
                  value={startDate}
                  onValueChange={setStartDate}
                />
              </Field.Field>
              <Field.Field>
                <Field.Label for={fieldId("project-end-date")}>
                  End Date
                </Field.Label>
                {#if isContinuous}
                  <Input
                    id={fieldId("project-end-date")}
                    value="Ongoing project"
                    disabled
                    readonly
                  />
                {:else}
                  <DatePicker
                    id={fieldId("project-end-date")}
                    name="end_date"
                    min={startDate || undefined}
                    label="End Date"
                    value={endDate}
                    invalid={Boolean(dateError)}
                    ariaDescribedby={dateError
                      ? fieldId("project-date-error")
                      : undefined}
                    onValueChange={setEndDate}
                  />
                {/if}
                {#if dateError}
                  <p
                    id={fieldId("project-date-error")}
                    class="mt-1 text-sm text-destructive"
                    role="alert"
                  >
                    {dateError}
                  </p>
                {/if}
              </Field.Field>
            </div>
            <Field.Label class="w-fit cursor-pointer items-center gap-3 py-2">
              <Checkbox
                name="is_continuous"
                checked={isContinuous}
                onCheckedChange={(checked) => {
                  isContinuous = checked === true;
                  updateContinuous();
                }}
              />
              <span>
                <span class="block font-medium">Continuous project</span>
                <span class="block text-sm text-foreground/60">
                  No fixed end date
                </span>
              </span>
            </Field.Label>
          </section>

          <section
            aria-labelledby={fieldId("project-appearance-heading")}
            class="space-y-4"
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
                <div class="project-icon-grid">
                  {#each ICON_OPTIONS as option (option.value)}
                    {@const IconComponent = option.icon}
                    <button
                      type="button"
                      class={cn(
                        "flex min-h-12 flex-col items-center justify-center gap-1 rounded-lg border border-border px-2 py-2 text-sm transition-colors hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary",
                        icon === option.value &&
                          "border-primary bg-primary/5 text-primary",
                      )}
                      onclick={() => (icon = option.value)}
                      aria-pressed={icon === option.value}
                    >
                      <IconComponent class="size-5" aria-hidden="true" />
                      <span>{option.label}</span>
                    </button>
                  {/each}
                </div>
              </Field.Set>
            </div>
          </section>
        </form>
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

    <Dialog.Footer class="gap-2 mt-8">
      {#if activeTab === "details"}
        <Button variant="outline"
          type="button"
          onclick={() => (open = false)}
        >
          Cancel
        </Button>
        <Button
          type="submit"
          form={fieldId("project-form")}
          disabled={saving}
        >
          <SaveIcon class="size-4" aria-hidden="true" />
          {saving ? "Saving..." : isEdit ? "Save Changes" : "Create Project"}
        </Button>
      {:else}
        <Button
          type="button"
          onclick={() => (open = false)}
        >
          Done
        </Button>
      {/if}
    </Dialog.Footer>
  </Dialog.Content>
</Dialog.Root>

<style>
  .project-field:user-invalid {
    border-color: var(--color-destructive);
  }

  .project-icon-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(5.5rem, 100%), 1fr));
    gap: 0.5rem;
  }
</style>
