<script lang="ts">
  import { page } from "$app/state";
  import LayersIcon from "@lucide/svelte/icons/layers";
  import PlusIcon from "@lucide/svelte/icons/plus";
  import * as Sidebar from "$lib/components/ui/sidebar/index.js";
  import { useSidebar } from "$lib/components/ui/sidebar/index.js";
  import type { Project } from "$lib/task-manager/types.js";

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
</script>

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
    {:else}
      {#each projects as project (project.id)}
        <Sidebar.MenuItem>
          <Sidebar.MenuButton isActive={projectIsActive(project)}>
            {#snippet child({ props })}
              <a
                href="/project/{project.id}"
                aria-current={projectIsActive(project) ? "page" : undefined}
                onclick={closeMobileNavigation}
                {...props}
              >
                <span
                  class="size-2 shrink-0 rounded-sm"
                  style:background-color={project.color || "var(--muted-foreground)"}
                  aria-hidden="true"
                ></span>
                <span>{project.name}</span>
              </a>
            {/snippet}
          </Sidebar.MenuButton>
        </Sidebar.MenuItem>
      {/each}
    {/if}
  </Sidebar.Menu>
</Sidebar.Group>
