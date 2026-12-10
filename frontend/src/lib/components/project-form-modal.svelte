<script lang="ts">
  import { untrack } from "svelte";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import DatePicker from "$lib/components/ui/date-picker.svelte";
  import UserCombobox from "$lib/components/user-combobox.svelte";
  import ProjectMembersPanel from "$lib/components/project-members-panel.svelte";
  import { lookupUsers } from "$lib/api/users";
  import { toast } from "$lib/notifications";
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

  const canChooseWorkspace = $derived(
    Boolean(
      workspaceContext?.can_manage && workspaceContext.is_global && !isEdit,
    ),
  );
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
    workspaceId =
      project?.workspace_id ?? workspaceContext?.active_workspace_id ?? "";
    startDate = project?.start_date?.slice(0, 10) ?? "";
    endDate = project?.end_date?.slice(0, 10) ?? "";
    isContinuous = project?.is_continuous ?? false;
    nameTouched = false;
    dateError = "";
    activeTab =
      isEdit && initialTab === "members" ? "members" : "details";
  }

  $effect(() => {
    if (open && !wasOpen) untrack(resetForm);
    wasOpen = open;
  });

  $effect(() => {
    if (!open || workspaceId) return;
    const fallbackWorkspaceId =
      project?.workspace_id ?? workspaceContext?.active_workspace_id ?? "";
    if (fallbackWorkspaceId) workspaceId = fallbackWorkspaceId;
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

  function userName(id: string) {
    const user = users.find((user) => user.id === id);
    return user ? user.full_name || user.username || user.email : "";
  }

  function searchManagers(search: string) {
    return lookupUsers({ search, pageSize: 8 });
  }

  function selectManager(user: User) {
    managerId = user.id;
    managerError = "";
  }

  function setStartDate(value: string) {
    startDate = value;
    dateError = "";
  }

  function setEndDate(value: string) {
    endDate = value;
    dateError = "";
  }

  function updateContinuous(event: Event) {
    if ((event.currentTarget as HTMLInputElement).checked) endDate = "";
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
    if (!workspaceContext?.can_manage) {
      toast.error("Workspace supervisor access is required to manage projects");
      return;
    }
    if (!isEdit && !workspaceId) {
      toast.error("Select a workspace before creating a project");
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
        start_date: startDate || null,
        end_date: isContinuous ? null : endDate || null,
        is_continuous: isContinuous,
      };
      const saved = isEdit && project?.id
        ? (await updateProject(project.id, data)).data
        : (await createProject({
            ...data,
            manager_id: managerId,
            workspace_id: workspaceId,
            status: "active",
          })).data;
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
  <Dialog.Content class="max-h-[95vh] max-w-2xl! overflow-y-auto" resetScrollOnOpen>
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

    <div class="tabs tabs-border mt-4">
      <label class="tab gap-2">
        <input
          type="radio"
          name="project-tabs-{instanceId}"
          value="details"
          bind:group={activeTab}
        />
        <SettingsIcon class="size-4" aria-hidden="true" />
        Details
      </label>
      <div class="tab-content bg-base-100 border-t-base-300 rounded-t-none pt-2">
        <form
          id={fieldId("project-form")}
          aria-labelledby={fieldId("project-form-title")}
          class="space-y-5"
          onsubmit={handleSubmit}
        >
          <section aria-labelledby={fieldId("project-identity-heading")} class="space-y-4">
            <h3 id={fieldId("project-identity-heading")} class="font-semibold">
              Project identity
            </h3>
            <div class="grid gap-4">
              {#if canChooseWorkspace}
                <fieldset class="fieldset">
                  <label class="label" for={fieldId("project-workspace")}>Workspace</label>
                  <select
                    id={fieldId("project-workspace")}
                    class="select w-full project-field"
                    bind:value={workspaceId}
                    oninput={() => (teamId = "")}
                    required={!isEdit}
                  >
                    <option value="" disabled>Select workspace</option>
                    {#each workspaceContext?.workspaces ?? [] as workspace (workspace.id)}
                      <option value={workspace.id}>{workspace.name}</option>
                    {/each}
                  </select>
                </fieldset>
              {/if}

              {#if teams.length > 0 || loadingTeams}
                <fieldset class="fieldset">
                  <label class="label" for={fieldId("project-team")}>Team</label>
                  <select
                    id={fieldId("project-team")}
                    class="select w-full project-field"
                    bind:value={teamId}
                    disabled={loadingTeams}
                  >
                    <option value="">{loadingTeams ? "Loading teams..." : "No team"}</option>
                    {#each teams as team (team.id)}
                      <option value={team.id}>{team.name}</option>
                    {/each}
                  </select>
                </fieldset>
              {/if}
            </div>

            <fieldset class="fieldset">
              <label class="label" for={fieldId("project-name")}>
                Project Name <span aria-hidden="true">*</span>
              </label>
              <input
                id={fieldId("project-name")}
                name="name"
                class="input w-full project-field"
                class:border-error={showNameError}
                bind:value={name}
                placeholder="Project name"
                required
                maxlength={255}
                aria-invalid={showNameError}
                aria-describedby={showNameError ? fieldId("project-name-error") : undefined}
                onblur={() => (nameTouched = true)}
                oninvalid={() => (nameTouched = true)}
              />
              {#if showNameError}
                <p id={fieldId("project-name-error")} class="mt-1 text-sm text-error" role="alert">
                  Enter a project name.
                </p>
              {/if}
            </fieldset>

            <fieldset class="fieldset">
              <label class="label" for={fieldId("project-manager")}>
                Project Manager <span aria-hidden="true">*</span>
              </label>
              <UserCombobox
                id={fieldId("project-manager")}
                bind:value={managerId}
                selectedLabel={userName(managerId)}
                fetchOptions={searchManagers}
                onSelect={selectManager}
                placeholder="Search managers..."
                size="md"
                showAvatars
                clearOnInput
                invalid={Boolean(managerError)}
                ariaDescribedby={managerError ? fieldId("project-manager-error") : undefined}
              />
              {#if managerError}
                <p id={fieldId("project-manager-error")} class="mt-1 text-sm text-error" role="alert">
                  {managerError}
                </p>
              {/if}
            </fieldset>

            <fieldset class="fieldset">
              <legend class="label">Project Type</legend>
              <div class="grid gap-2">
                {#each PROJECT_TYPE_OPTIONS as option (option.value)}
                  <label
                    class={cn(
                      "flex min-h-12 cursor-pointer items-start gap-3 rounded-xl border border-base-300 p-3 transition-colors",
                      projectType === option.value && "border-primary bg-primary/5",
                    )}
                  >
                    <input
                      type="radio"
                      name={fieldId("project-type")}
                      value={option.value}
                      bind:group={projectType}
                      required
                      class="radio radio-primary mt-1"
                    />
                    <span>
                      <span class="block font-medium">{option.label}</span>
                      <span class="mt-1 block text-sm leading-5 text-base-content/65">
                        {option.description}
                      </span>
                    </span>
                  </label>
                {/each}
              </div>
            </fieldset>

            <fieldset class="fieldset">
              <label class="label" for={fieldId("project-description")}>Description</label>
              <textarea
                id={fieldId("project-description")}
                name="description"
                class="textarea min-h-24 w-full resize-none project-field"
                bind:value={description}
                placeholder="Add project details..."
              ></textarea>
            </fieldset>
          </section>

          <section aria-labelledby={fieldId("project-schedule-heading")} class="space-y-4">
            <h3 id={fieldId("project-schedule-heading")} class="font-semibold">Schedule</h3>
            <div class="grid gap-4">
              <fieldset class="fieldset">
                <label class="label" for={fieldId("project-start-date")}>Start Date</label>
                <DatePicker
                  id={fieldId("project-start-date")}
                  name="start_date"
                  label="Start Date"
                  value={startDate}
                  onValueChange={setStartDate}
                />
              </fieldset>
              <fieldset class="fieldset">
                <label class="label" for={fieldId("project-end-date")}>End Date</label>
                {#if isContinuous}
                  <div class="input flex w-full items-center border-base-300 bg-base-200/50 text-base-content/50">
                    Ongoing project
                  </div>
                {:else}
                  <DatePicker
                    id={fieldId("project-end-date")}
                    name="end_date"
                    min={startDate || undefined}
                    label="End Date"
                    value={endDate}
                    invalid={Boolean(dateError)}
                    ariaDescribedby={dateError ? fieldId("project-date-error") : undefined}
                    onValueChange={setEndDate}
                  />
                {/if}
                {#if dateError}
                  <p id={fieldId("project-date-error")} class="mt-1 text-sm text-error" role="alert">
                    {dateError}
                  </p>
                {/if}
              </fieldset>
            </div>
            <label class="label w-fit cursor-pointer items-center gap-3 py-2">
              <input
                type="checkbox"
                name="is_continuous"
                class="checkbox checkbox-primary"
                bind:checked={isContinuous}
                onchange={updateContinuous}
              />
              <span>
                <span class="block font-medium">Continuous project</span>
                <span class="block text-sm text-base-content/60">No fixed end date</span>
              </span>
            </label>
          </section>

          <section aria-labelledby={fieldId("project-appearance-heading")} class="space-y-4">
            <h3 id={fieldId("project-appearance-heading")} class="font-semibold">Appearance</h3>
            <div class="grid gap-4">
              <fieldset class="fieldset">
                <legend class="label">Color</legend>
                <div class="flex flex-wrap gap-2">
                  {#each COLORS as choice (choice)}
                    <button
                      type="button"
                      class="grid size-12 place-items-center rounded-full border-2 border-transparent transition-transform hover:scale-105 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
                      class:border-base-content={color === choice}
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
              </fieldset>

              <fieldset class="fieldset">
                <legend class="label">Icon</legend>
                <div class="project-icon-grid">
                  {#each ICON_OPTIONS as option (option.value)}
                    {@const IconComponent = option.icon}
                    <button
                      type="button"
                      class={cn(
                        "flex min-h-12 flex-col items-center justify-center gap-1 rounded-lg border border-base-300 px-2 py-2 text-sm transition-colors hover:bg-base-200 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary",
                        icon === option.value && "border-primary bg-primary/5 text-primary",
                      )}
                      onclick={() => (icon = option.value)}
                      aria-pressed={icon === option.value}
                    >
                      <IconComponent class="size-5" aria-hidden="true" />
                      <span>{option.label}</span>
                    </button>
                  {/each}
                </div>
              </fieldset>
            </div>
          </section>
        </form>
      </div>

      {#if isEdit}
        <label class="tab gap-2">
          <input
            type="radio"
            name="project-tabs-{instanceId}"
            value="members"
            bind:group={activeTab}
          />
          <UsersIcon class="size-4" aria-hidden="true" />
          Members
        </label>
        <div class="tab-content bg-base-100 border-t-base-300 rounded-t-none pt-2">
          <ProjectMembersPanel
            {project}
            {open}
            active={open && activeTab === "members"}
            onChanged={onMembersChanged}
          />
        </div>
      {/if}
    </div>

    <Dialog.Footer class="gap-2 mt-8">
      {#if activeTab === "details"}
        <button
          type="button"
          class="btn btn-outline border-base-300 btn-sm"
          onclick={() => (open = false)}
        >
          Cancel
        </button>
        <button
          type="submit"
          form={fieldId("project-form")}
          class="btn btn-primary btn-sm gap-1.5"
          disabled={saving}
        >
          <SaveIcon class="size-4" aria-hidden="true" />
          {saving ? "Saving..." : isEdit ? "Save Changes" : "Create Project"}
        </button>
      {:else}
        <button
          type="button"
          class="btn btn-primary btn-sm"
          onclick={() => (open = false)}
        >
          Done
        </button>
      {/if}
    </Dialog.Footer>
  </Dialog.Content>
</Dialog.Root>

<style>
  .project-field:user-invalid {
    border-color: var(--color-error);
  }

  .project-icon-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(5.5rem, 100%), 1fr));
    gap: 0.5rem;
  }
</style>
