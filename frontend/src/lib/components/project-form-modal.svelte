<script lang="ts">
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import * as Field from "$lib/components/ui/field/index.js";
  import * as Select from "$lib/components/ui/select/index.js";
  import DatePicker from "$lib/components/ui/date-picker.svelte";
  import { Input } from "$lib/components/ui/input/index.js";
  import { Textarea } from "$lib/components/ui/textarea/index.js";
  import { toast } from "$lib/notifications";
  import { saveEntity } from "$lib/api/index.js";
  import { listWorkspaceTeams } from "$lib/api/workspaces";
  import { useAppState } from "$lib/app-state.svelte.js";
  import {
    PROJECT_TYPE_OPTIONS,
    projectTypeOf,
    type ProjectType,
  } from "$lib/task-manager/project-types.js";
  import type { Project, User } from "$lib/task-manager/types.js";

  interface Props {
    open?: boolean;
    project?: Project | null;
    users?: User[];
    onSaved?: (project: Project) => void;
  }

  let {
    open = $bindable(false),
    project = null,
    users = [],
    onSaved,
  }: Props = $props();

  const appState = useAppState();
  const workspaceContext = $derived(appState.workspaceContext);
  let isEdit = $derived(!!project?.id);
  let saving = $state(false);
  let name = $state("");
  let color = $state("#45aeee");
  let icon = $state("folder");
  let managerId = $state("");
  let managerError = $state(false);
  let description = $state("");
  let projectType = $state<ProjectType>("general");
  let workspaceId = $state("");
  let teamId = $state("");
  let startDate = $state("");
  let endDate = $state("");
  let isContinuous = $state(false);
  let teams = $state<Array<{ id: string; name: string }>>([]);
  let loadingTeams = $state(false);
  const canChooseWorkspace = $derived(
    Boolean(
      workspaceContext?.can_manage && workspaceContext.is_global && !isEdit,
    ),
  );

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

  const ICONS = [
    "folder",
    "briefcase",
    "rocket",
    "code",
    "design",
    "marketing",
  ];

  $effect.pre(() => {
    name = project?.name ?? "";
    color = project?.color ?? "#45aeee";
    icon = project?.icon ?? "folder";
    managerId = project?.manager_id ?? "";
    managerError = false;
    projectType = projectTypeOf(project?.project_type);
    description = project?.description ?? "";
    teamId = project?.team_id ?? "";
    startDate = project?.start_date?.slice(0, 10) ?? "";
    endDate = project?.end_date?.slice(0, 10) ?? "";
    isContinuous = project?.is_continuous ?? false;
    if (project?.workspace_id) workspaceId = project.workspace_id;
  });

  $effect(() => {
    if (!open || workspaceId) return;
    workspaceId =
      project?.workspace_id ?? workspaceContext?.active_workspace_id ?? "";
  });

  $effect(() => {
    if (!open || !workspaceId) {
      teams = [];
      return;
    }
    loadingTeams = true;
    listWorkspaceTeams(workspaceId)
      .then((rows) => (teams = rows))
      .catch(() => (teams = []))
      .finally(() => (loadingTeams = false));
  });

  function userName(id: string) {
    return users.find((u) => u.id === id)?.full_name ?? "Select manager...";
  }

  function updateContinuous(event: Event) {
    if ((event.currentTarget as HTMLInputElement).checked) endDate = "";
  }

  async function handleSave() {
    if (!name.trim()) {
      toast.error("Project name is required");
      document.getElementById("project-name")?.focus();
      return;
    }
    if (!managerId) {
      managerError = true;
      toast.error("Select a project manager");
      document.getElementById("project-manager")?.focus();
      return;
    }
    if (!isContinuous && startDate && endDate && endDate < startDate) {
      toast.error("Project end date cannot be before its start date");
      document.getElementById("project-end-date")?.focus();
      return;
    }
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
      const data: Record<string, any> = {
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
      let saved: Project;
      if (isEdit && project?.id) {
        const res = await saveEntity(
          "project",
          { ...project, ...data },
          project.id,
        );
        saved = res.data as Project;
      } else {
        const res = await saveEntity("project", {
          ...data,
          workspace_id: workspaceId,
        });
        saved = res.data as Project;
      }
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
  <Dialog.Content class="max-w-lg">
    <Dialog.Header>
      <Dialog.Title id="project-form-title"
        >{isEdit ? "Configure Project" : "New Project"}</Dialog.Title
      >
      <Dialog.Description>
        {isEdit
          ? "Update project details."
          : "Choose a type, manager, and schedule for this project."}
      </Dialog.Description>
    </Dialog.Header>

    <form
      action={project?.id
        ? `/api/entity/project/${project.id}`
        : "/api/entity/project"}
      method="post"
      aria-labelledby="project-form-title"
      class="space-y-4 py-2"
      onsubmit={handleSubmit}
    >
      {#if canChooseWorkspace}
        <Field.Field class="gap-1">
          <Field.Label for="project-workspace">Workspace</Field.Label>
          <Select.Root
            type="single"
            value={workspaceId}
            onValueChange={(value) => {
              workspaceId = value ?? "";
              teamId = "";
            }}
          >
            <Select.Trigger id="project-workspace" class="w-full">
              <span class="truncate">
                {workspaceContext?.workspaces.find(
                  (workspace) => workspace.id === workspaceId,
                )?.name ?? "Select workspace..."}
              </span>
            </Select.Trigger>
            <Select.Content>
              <Select.Group>
                {#each workspaceContext?.workspaces ?? [] as workspace (workspace.id)}
                  <Select.Item value={workspace.id} label={workspace.name}>
                    {workspace.name}
                  </Select.Item>
                {/each}
              </Select.Group>
            </Select.Content>
          </Select.Root>
        </Field.Field>
      {/if}
      {#if teams.length > 0 || loadingTeams}
        <Field.Field class="gap-1">
          <Field.Label for="project-team">Team</Field.Label>
          <Select.Root
            type="single"
            value={teamId}
            onValueChange={(value) => (teamId = value ?? "")}
          >
            <Select.Trigger id="project-team" class="w-full">
              <span class="truncate">
                {teams.find((team) => team.id === teamId)?.name ??
                  (loadingTeams ? "Loading teams..." : "No team")}
              </span>
            </Select.Trigger>
            <Select.Content>
              <Select.Group>
                {#each teams as team (team.id)}
                  <Select.Item value={team.id} label={team.name}>
                    {team.name}
                  </Select.Item>
                {/each}
              </Select.Group>
            </Select.Content>
          </Select.Root>
        </Field.Field>
      {/if}
      <fieldset class="space-y-2">
        <legend class="text-sm font-medium">Project Type</legend>
        <div class="grid gap-2 sm:grid-cols-3">
          {#each PROJECT_TYPE_OPTIONS as option (option.value)}
            <label
              class={`flex cursor-pointer gap-2 rounded-lg border p-3 transition-colors ${
                projectType === option.value
                  ? "border-primary bg-primary/5"
                  : ""
              }`}
            >
              <input
                type="radio"
                name="project_type"
                value={option.value}
                bind:group={projectType}
                required
                class="radio radio-primary mt-0.5"
              />
              <span class="space-y-1">
                <span class="block font-medium">{option.label}</span>
                <span class="block text-sm text-base-content/65"
                  >{option.description}</span
                >
              </span>
            </label>
          {/each}
        </div>
      </fieldset>
      <Field.Field class="gap-1">
        <Field.Label for="project-name"
          >Project Name <span aria-hidden="true">*</span></Field.Label
        >
        <Input
          id="project-name"
          name="name"
          bind:value={name}
          placeholder="Project name"
          required
          maxlength={255}
        />
      </Field.Field>

      <Field.Field class="gap-1">
        <Field.Label for="project-manager"
          >Project Manager <span aria-hidden="true">*</span></Field.Label
        >
        <Select.Root
          type="single"
          value={managerId}
          onValueChange={(v) => {
            managerId = v;
            managerError = false;
          }}
        >
          <Select.Trigger
            id="project-manager"
            class="w-full"
            aria-required="true"
            aria-invalid={managerError}
            aria-describedby={managerError
              ? "project-manager-error"
              : undefined}
          >
            <span class="truncate"
              >{managerId ? userName(managerId) : "Select manager..."}</span
            >
          </Select.Trigger>
          <Select.Content>
            {#each users as user (user.id)}
              <Select.Item value={user.id} label={user.full_name}>
                {user.full_name}
              </Select.Item>
            {/each}
          </Select.Content>
        </Select.Root>
        {#if managerError}
          <p id="project-manager-error" class="text-sm text-error" role="alert">
            Select a project manager.
          </p>
        {/if}
      </Field.Field>

      <Field.Field class="gap-1.5">
        <Field.Label>Color</Field.Label>
        <div class="flex flex-wrap gap-2">
          {#each COLORS as c (c)}
            <button
              type="button"
              class="size-12 rounded-full border-2 transition"
              class:border-base-content={color === c}
              style:background-color={c}
              onclick={() => (color = c)}
              aria-label="Select Color {c}"
            ></button>
          {/each}
        </div>
      </Field.Field>

      <div class="grid grid-cols-2 gap-4">
        <Field.Field class="gap-1">
          <Field.Label for="project-start-date">Start Date</Field.Label>
          <DatePicker
            id="project-start-date"
            name="start_date"
            label="Start Date"
            value={startDate}
            onValueChange={(value) => (startDate = value)}
          />
        </Field.Field>
        {#if !isContinuous}
          <Field.Field class="gap-1">
            <Field.Label for="project-end-date">End Date</Field.Label>
            <DatePicker
              id="project-end-date"
              name="end_date"
              min={startDate || undefined}
              label="End Date"
              value={endDate}
              onValueChange={(value) => (endDate = value)}
            />
          </Field.Field>
        {:else}
          <p class="self-end pb-2 text-sm text-base-content/60">
            Ongoing Project
          </p>
        {/if}
      </div>

      <label class="flex min-h-12 items-center gap-3">
        <input
          type="checkbox"
          name="is_continuous"
          class="checkbox"
          bind:checked={isContinuous}
          onchange={updateContinuous}
        />
        <span>Continuous Project</span>
      </label>

      <Field.Field class="gap-1">
        <Field.Label for="project-description">Description</Field.Label>
        <Textarea
          id="project-description"
          name="description"
          bind:value={description}
          placeholder="Optional description"
          class="min-h-[80px]"
        />
      </Field.Field>
      <Dialog.Footer>
        <button
          type="button"
          class="btn btn-outline border-base-300 btn-sm"
          onclick={() => (open = false)}>Cancel</button
        >
        <button
          type="submit"
          class="btn btn-primary btn-sm"
          disabled={saving}
        >
          {saving ? "Saving..." : isEdit ? "Save Changes" : "Create Project"}
        </button>
      </Dialog.Footer>
    </form>
  </Dialog.Content>
</Dialog.Root>
