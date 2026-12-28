<script lang="ts">
  import { page } from "$app/state";
  import LayersIcon from "@lucide/svelte/icons/layers";
  import PlusIcon from "@lucide/svelte/icons/plus";
  import * as Sidebar from "$lib/components/ui/sidebar/index.js";
  import { useSidebar } from "$lib/components/ui/sidebar/index.js";
  import type { Project } from "$lib/task-manager/types.js";
  import {
    projectIcon,
    PROJECT_TYPE_DEFAULT_ICONS,
  } from "$lib/task-manager/project-icons.js";
  import {
    PROJECT_TYPE_OPTIONS,
    PROJECT_TYPE_LABELS,
    projectTypeOf,
  } from "$lib/task-manager/project-types.js";

  let {
    projects,
    loading = false,
    canManage = false,
    onCreateProject,
  }: {
    projects: Project[];
    loading?: boolean;
    canManage?: boolean;
    onCreateProject?: () => void;
  } = $props();

  const sidebar = useSidebar();

  function closeMobileNavigation() {
    if (sidebar.isMobile) sidebar.setOpenMobile(false);
  }

  function projectIsActive(project: Project) {
    return page.url.pathname === `/project/${project.id}`;
  }

  const groupedProjects = $derived.by(() => {
    const groups = new Map<string, Project[]>();
    for (const project of projects) {
      const type = projectTypeOf(project.project_type);
      const list = groups.get(type) ?? [];
      list.push(project);
      groups.set(type, list);
    }
    for (const list of groups.values()) {
      list.sort((a, b) => (a.name ?? "").localeCompare(b.name ?? ""));
    }
    return PROJECT_TYPE_OPTIONS.map((option) => ({
      type: option.value,
      label: PROJECT_TYPE_LABELS[option.value],
      projects: groups.get(option.value) ?? [],
    })).filter((group) => group.projects.length > 0);
  });
</script>

{#snippet projectLink(project: Project)}
  {@const IconComponent = projectIcon(
      project.icon ??
        PROJECT_TYPE_DEFAULT_ICONS[projectTypeOf(project.project_type)],
    )}
  <Sidebar.MenuItem>
    <Sidebar.MenuButton isActive={projectIsActive(project)}>
      {#snippet child({ props })}
        <a
          href="/project/{project.id}"
          aria-current={projectIsActive(project) ? "page" : undefined}
          onclick={closeMobileNavigation}
          {...props}
        >
          <IconComponent
            weight="fill"
            style={`color:${project.color || "var(--muted-foreground)"}`}
            aria-hidden="true"
          />
          <span>{project.name}</span>
        </a>
      {/snippet}
    </Sidebar.MenuButton>
  </Sidebar.MenuItem>
{/snippet}

<Sidebar.Group class="group-data-[collapsible=icon]:hidden">
  <Sidebar.GroupLabel>Projects</Sidebar.GroupLabel>
  {#if canManage}
    <Sidebar.GroupAction aria-label="Add project" onclick={onCreateProject}>
      <PlusIcon />
      <span class="sr-only">Add project</span>
    </Sidebar.GroupAction>
  {/if}
  <Sidebar.Menu>
    <Sidebar.MenuItem>
      <Sidebar.MenuButton isActive={page.url.pathname === "/project/all"}>
        {#snippet child({ props })}
          <a
            href="/project/all"
            aria-current={page.url.pathname === "/project/all" ? "page" : undefined}
            onclick={closeMobileNavigation}
            {...props}
          >
            <LayersIcon />
            <span>All Tasks</span>
          </a>
        {/snippet}
      </Sidebar.MenuButton>
    </Sidebar.MenuItem>

    {#if loading}
      <Sidebar.MenuItem>
        <Sidebar.MenuSkeleton showIcon />
        <Sidebar.MenuSkeleton showIcon />
      </Sidebar.MenuItem>
    {:else if projects.length === 0}
      <Sidebar.MenuItem>
        <div class="px-2 py-1.5 text-sm text-sidebar-foreground/70">
          No projects yet
        </div>
      </Sidebar.MenuItem>
    {/if}
  </Sidebar.Menu>
</Sidebar.Group>

{#if !loading && projects.length > 0}
  {#each groupedProjects as group (group.type)}
    <Sidebar.Group class="group-data-[collapsible=icon]:hidden py-1">
      <Sidebar.GroupLabel>{group.label}</Sidebar.GroupLabel>
      <Sidebar.Menu>
        {#each group.projects as project (project.id)}
          {@render projectLink(project)}
        {/each}
      </Sidebar.Menu>
    </Sidebar.Group>
  {/each}
{/if}
