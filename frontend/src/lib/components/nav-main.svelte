<script lang="ts">
  import { page } from "$app/state";
  import ChevronRightIcon from "@lucide/svelte/icons/chevron-right";
  import * as Collapsible from "$lib/components/ui/collapsible/index.js";
  import * as Sidebar from "$lib/components/ui/sidebar/index.js";
  import { useSidebar } from "$lib/components/ui/sidebar/index.js";
  import type { Component } from "svelte";

  type NavSubItem = {
    title: string;
    url: string;
  };

  type NavMainItem = {
    title: string;
    url?: string;
    icon?: Component;
    disabled?: boolean;
    disabledReason?: string;
    items?: NavSubItem[];
  };

  let {
    items,
  }: {
    items: NavMainItem[];
  } = $props();

  const sidebar = useSidebar();

  function closeMobileNavigation() {
    if (sidebar.isMobile) sidebar.setOpenMobile(false);
  }

  function isActive(url: string) {
    if (url.startsWith("/inventory?")) {
      const view = new URLSearchParams(url.split("?")[1] ?? "").get("view");
      return (
        page.url.pathname === "/inventory" &&
        (page.url.searchParams.get("view") ?? "items") === view
      );
    }
    if (url === "/inventory") return page.url.pathname === url;
    if (url === "/attendance" || url === "/hr/attendance")
      return page.url.pathname === url;
    if (url === "/payroll/invoices")
      return page.url.pathname === "/payroll/invoices";
    if (url === "/task-types") return page.url.pathname === url;
    if (url === "/payroll")
      return (
        page.url.pathname === "/payroll" ||
        (page.url.pathname.startsWith("/payroll/") &&
          !page.url.pathname.startsWith("/payroll/invoices"))
      );
    if (url === "/workflow") {
      return (
        page.url.pathname === url || page.url.pathname.startsWith("/workflow/")
      );
    }
    if (url === "/utils") {
      return (
        page.url.pathname === url || page.url.pathname.startsWith("/utils/")
      );
    }
    return page.url.pathname === url;
  }

  function itemIsActive(item: NavMainItem) {
    if (item.url && isActive(item.url)) return true;
    return item.items?.some((subItem) => isActive(subItem.url)) ?? false;
  }
</script>

<Sidebar.Group>
  <Sidebar.GroupLabel>Operations</Sidebar.GroupLabel>
  <Sidebar.Menu>
    {#each items as item (item.title)}
      {#if item.items?.length}
        <Collapsible.Root open={itemIsActive(item)} class="group/collapsible">
          {#snippet child({ props })}
            <Sidebar.MenuItem {...props}>
              <Collapsible.Trigger>
                {#snippet child({ props })}
                  <Sidebar.MenuButton
                    {...props}
                    isActive={itemIsActive(item)}
                    tooltipContent={item.title}
                  >
                    {#if item.icon}
                      <item.icon />
                    {/if}
                    <span>{item.title}</span>
                    <ChevronRightIcon
                      class="ms-auto transition-transform duration-200 group-data-[state=open]/collapsible:rotate-90"
                    />
                  </Sidebar.MenuButton>
                {/snippet}
              </Collapsible.Trigger>
              <Collapsible.Content>
                <Sidebar.MenuSub>
                  {#each item.items ?? [] as subItem (subItem.title)}
                    <Sidebar.MenuSubItem>
                      <Sidebar.MenuSubButton isActive={isActive(subItem.url)}>
                        {#snippet child({ props })}
                          <a
                            href={subItem.url}
                            aria-current={isActive(subItem.url) ? "page" : undefined}
                            onclick={closeMobileNavigation}
                            {...props}
                          >
                            <span>{subItem.title}</span>
                          </a>
                        {/snippet}
                      </Sidebar.MenuSubButton>
                    </Sidebar.MenuSubItem>
                  {/each}
                </Sidebar.MenuSub>
              </Collapsible.Content>
            </Sidebar.MenuItem>
          {/snippet}
        </Collapsible.Root>
      {:else}
        <Sidebar.MenuItem>
          <Sidebar.MenuButton
            isActive={item.url ? isActive(item.url) : false}
            tooltipContent={item.title}
            aria-disabled={item.disabled ? "true" : undefined}
          >
            {#snippet child({ props })}
              {#if item.disabled || !item.url}
                <span
                  {...props}
                  aria-disabled="true"
                  title={item.disabledReason}
                >
                  {#if item.icon}
                    <item.icon />
                  {/if}
                  <span>{item.title}</span>
                  <span class="ms-auto text-sidebar-foreground/60">Soon</span>
                </span>
              {:else}
                <a
                  href={item.url}
                  aria-current={isActive(item.url) ? "page" : undefined}
                  onclick={closeMobileNavigation}
                  {...props}
                >
                  {#if item.icon}
                    <item.icon />
                  {/if}
                  <span>{item.title}</span>
                </a>
              {/if}
            {/snippet}
          </Sidebar.MenuButton>
        </Sidebar.MenuItem>
      {/if}
    {/each}
  </Sidebar.Menu>
</Sidebar.Group>
