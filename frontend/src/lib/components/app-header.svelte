<script lang="ts">
  import { blur } from "svelte/transition";
  import { MediaQuery } from "svelte/reactivity";
  import { page } from "$app/state";
  import CalendarDaysIcon from "@lucide/svelte/icons/calendar-days";
  import LayersIcon from "@lucide/svelte/icons/layers";
  import LayoutDashboardIcon from "@lucide/svelte/icons/layout-dashboard";
  import MoonIcon from "@lucide/svelte/icons/moon";
  import SunIcon from "@lucide/svelte/icons/sun";
  import WrenchIcon from "@lucide/svelte/icons/wrench";
  import BoxesIcon from "@lucide/svelte/icons/boxes";
  import ClipboardListIcon from "@lucide/svelte/icons/clipboard-list";
  import Settings2Icon from "@lucide/svelte/icons/settings-2";
  import BanknoteIcon from "@lucide/svelte/icons/banknote";
  import BuildingIcon from "@lucide/svelte/icons/building";
  import KeyRoundIcon from "@lucide/svelte/icons/key-round";
  import ListChecksIcon from "@lucide/svelte/icons/list-checks";
  import NetworkIcon from "@lucide/svelte/icons/network";
  import PackageIcon from "@lucide/svelte/icons/package";
  import ScrollTextIcon from "@lucide/svelte/icons/scroll-text";
  import ShieldCheckIcon from "@lucide/svelte/icons/shield-check";
  import ShoppingCartIcon from "@lucide/svelte/icons/shopping-cart";
  import UsersIcon from "@lucide/svelte/icons/users";
  import NavUser from "$lib/components/nav-user.svelte";
  import * as NavigationMenu from "$lib/components/ui/navigation-menu/index.js";
  import NotificationBell from "$lib/components/notification-bell.svelte";
  import TeamSwitcher from "$lib/components/team-switcher.svelte";
  import { Button } from "$lib/components/ui/button";
  import { theme, toggleTheme } from "$lib/theme";
  import { cn } from "$lib/utils.js";

  let {
    user,
    workspaceLabel,
    roles = [],
    isSuperuser = false,
    isSystemAdmin = false,
  }: {
    user: {
      name: string;
      email: string;
      avatar?: string | null;
    };
    workspaceLabel: string;
    roles?: string[];
    isSuperuser?: boolean;
    isSystemAdmin?: boolean;
  } = $props();

  const isAdmin = $derived(
    isSystemAdmin || isSuperuser || roles.includes("administrator"),
  );
  const isHRAdmin = $derived(roles.includes("hr"));
  const isSupervisor = $derived(roles.includes("project_manager"));
  const showHRIS = $derived(isAdmin || isHRAdmin || isSupervisor);
  const isDesktopNav = new MediaQuery("min-width: 40rem");
  let openNavItem = $state("");

  $effect(() => {
    page.url.href;
    openNavItem = "";
  });

  const navItems = $derived.by(() => {
    const items: Array<{
      title: string;
      href?: string;
      icon: typeof LayoutDashboardIcon;
      matches: string[];
      children?: Array<{
        title: string;
        href: string;
        icon: typeof LayoutDashboardIcon;
      }>;
    }> = [
      {
        title: "Overview",
        href: "/dashboard",
        icon: LayoutDashboardIcon,
        matches: ["/dashboard"],
      },
      {
        title: "Planner",
        href: "/planner",
        icon: CalendarDaysIcon,
        matches: ["/planner"],
      },
      {
        title: "Projects",
        href: "/project/all",
        icon: LayersIcon,
        matches: ["/project"],
      },
      {
        title: "Inventory",
        href: "/inventory?view=items",
        icon: BoxesIcon,
        matches: ["/inventory"],
        children: [
          { title: "Items", href: "/inventory?view=items", icon: PackageIcon },
          {
            title: "Inventory",
            href: "/inventory?view=inventory",
            icon: BoxesIcon,
          },
          {
            title: "Purchase Request",
            href: "/inventory?view=requests",
            icon: ShoppingCartIcon,
          },
        ],
      },
    ];

    if (showHRIS) {
      items.push({
        title: "HRIS",
        href: "/employees",
        icon: ClipboardListIcon,
        matches: ["/hr", "/employees", "/payroll", "/task-types"],
        children: [
          { title: "Payroll", href: "/payroll", icon: BanknoteIcon },
          { title: "Task Types", href: "/task-types", icon: ListChecksIcon },
          { title: "Employees", href: "/employees", icon: UsersIcon },
        ],
      });
    }

    if (isAdmin) {
      items.push({
        title: "Config",
        href: "/admin",
        icon: Settings2Icon,
        matches: ["/admin"],
        children: [
          {
            title: "Departments",
            href: "/admin/workspaces",
            icon: BuildingIcon,
          },
          { title: "Audit & Ledger", href: "/admin/audit", icon: ScrollTextIcon },
          { title: "Admin", href: "/admin", icon: ShieldCheckIcon },
          {
            title: "Permissions",
            href: "/admin/permissions",
            icon: KeyRoundIcon,
          },
          { title: "Workflows", href: "/admin/workflow", icon: NetworkIcon },
        ],
      });
    }

    items.push({
      title: "Tools",
      href: "/utils",
      icon: WrenchIcon,
      matches: ["/utils"],
    });

    return items;
  });

  function isActive(item: (typeof navItems)[number]) {
    return item.matches.some(
      (path) =>
        page.url.pathname === path || page.url.pathname.startsWith(`${path}/`),
    );
  }
</script>

<header
  class="sticky top-3 z-30 mx-3 mt-3 rounded-2xl border bg-background/95 shadow-sm backdrop-blur supports-[backdrop-filter]:bg-background/80 sm:mx-5 sm:rounded-full"
>
  <div
    class="flex min-h-16 flex-wrap items-center gap-x-2 gap-y-1 px-3 py-2 sm:h-16 sm:flex-nowrap sm:px-5 sm:py-0"
  >
    <div class="flex min-w-0 flex-1 justify-start">
      <TeamSwitcher {workspaceLabel} />
    </div>

    <nav
      aria-label="Primary"
      class="order-3 flex w-full justify-center sm:order-none sm:w-auto"
    >
      <NavigationMenu.Root
        viewport={false}
        bind:value={openNavItem}
        class="max-w-none flex-1 justify-center [&>div]:w-full sm:[&>div]:w-auto"
      >
        <NavigationMenu.List class="w-full justify-between gap-1 sm:w-auto sm:justify-center">
          {#each navItems as item (item.title)}
            {@const active = isActive(item)}
            <NavigationMenu.Item
              openOnHover={isDesktopNav.current}
              class="static sm:relative"
            >
              {#if item.children}
                <NavigationMenu.Trigger
                  aria-label={item.title}
                  class={cn(
                    "flex h-10 min-w-10 items-center justify-center gap-2 rounded-full px-2 text-sm font-medium text-muted-foreground transition-colors hover:bg-muted hover:text-foreground focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring data-open:bg-primary/10! data-open:text-foreground",
                    active &&
                      "bg-primary px-3 text-primary-foreground hover:bg-primary hover:text-primary-foreground focus:bg-primary focus:text-primary-foreground data-open:bg-primary data-open:hover:bg-primary data-open:hover:text-primary-foreground data-open:focus:bg-primary data-popup-open:bg-primary data-popup-open:hover:bg-primary",
                  )}
                >
                  <item.icon class="size-5" strokeWidth={1.75} aria-hidden="true" />
                  <span
                    class={cn(
                      "whitespace-nowrap",
                      active ? "hidden sm:inline" : "hidden sm:data-open:inline",
                    )}
                  >
                    {item.title}
                  </span>
                </NavigationMenu.Trigger>
                <NavigationMenu.Content
                  class="absolute inset-x-0 top-full z-50 mt-1.5 w-auto rounded-xl sm:right-auto sm:w-48"
                >
                  <ul class="grid gap-1 sm:w-48">
                    {#each item.children as child (child.href)}
                      <li>
                        <NavigationMenu.Link
                          href={child.href}
                          class="rounded-lg px-3 py-3 text-sm font-medium sm:px-2.5 sm:py-2"
                        >
                          <child.icon
                            class="size-4 shrink-0"
                            strokeWidth={1.75}
                            aria-hidden="true"
                          />
                          {child.title}
                        </NavigationMenu.Link>
                      </li>
                    {/each}
                  </ul>
                </NavigationMenu.Content>
              {:else}
                <NavigationMenu.Link
                  href={item.href}
                  aria-label={item.title}
                  aria-current={active ? "page" : undefined}
                  class={cn(
                    "flex h-10 min-w-10 items-center justify-center gap-2 rounded-full px-2 text-sm font-medium text-muted-foreground transition-colors hover:bg-muted hover:text-foreground focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring",
                    active &&
                      "bg-primary px-3 text-primary-foreground hover:bg-primary hover:text-primary-foreground focus:bg-primary focus:text-primary-foreground data-active:bg-primary data-active:hover:bg-primary data-active:hover:text-primary-foreground data-active:focus:bg-primary data-active:focus:text-primary-foreground",
                  )}
                >
                  <item.icon class="size-5" strokeWidth={1.75} aria-hidden="true" />
                  {#if active}
                    <span class="hidden whitespace-nowrap sm:inline">{item.title}</span>
                  {:else}
                    <span class="sr-only">{item.title}</span>
                  {/if}
                </NavigationMenu.Link>
              {/if}
            </NavigationMenu.Item>
          {/each}
        </NavigationMenu.List>
      </NavigationMenu.Root>
    </nav>

    <div class="flex min-w-0 flex-1 items-center justify-end gap-1">
      <Button
        variant="ghost"
        size="icon"
        aria-label={$theme === "dark"
          ? "Switch to light theme"
          : "Switch to dark theme"}
        aria-pressed={$theme === "dark"}
        title={$theme === "dark"
          ? "Switch to light theme"
          : "Switch to dark theme"}
        onclick={toggleTheme}
      >
        {#if $theme === "dark"}
          <span in:blur={{ duration: 220, delay: 120 }} out:blur={{ duration: 120 }}>
            <SunIcon strokeWidth={1.75} aria-hidden="true" />
          </span>
        {:else}
          <span in:blur={{ duration: 220, delay: 120 }} out:blur={{ duration: 120 }}>
            <MoonIcon strokeWidth={1.75} aria-hidden="true" />
          </span>
        {/if}
      </Button>
      <NotificationBell />
      <NavUser {user} />
    </div>
  </div>
</header>
