<script lang="ts">
  import { page } from "$app/state";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { roleLabel } from "$lib/auth";
  import AttendanceSection from "$lib/components/profile/attendance-section.svelte";
  import InvoicesSection from "$lib/components/profile/invoices-section.svelte";
  import UserRoundIcon from "@lucide/svelte/icons/user-round";

  const appState = useAppState();
  const user = $derived(appState.user);
  const selectedTab = $derived(
    ["attendance", "invoices"].includes(page.url.searchParams.get("tab") ?? "")
      ? page.url.searchParams.get("tab")
      : "profile",
  );
  const initials = $derived(
    (user?.full_name || user?.username || "U")
      .split(/\s+/)
      .map((part) => part[0])
      .filter(Boolean)
      .slice(0, 2)
      .join("")
      .toUpperCase(),
  );

  const tabs = [
    { id: "profile", label: "Account Details", href: "/profile" },
    { id: "attendance", label: "Attendance", href: "/profile?tab=attendance" },
    { id: "invoices", label: "My Payslips", href: "/profile?tab=invoices" },
  ] as const;
</script>

<svelte:head>
  <title>Profile · OCMC HQ</title>
  <meta
    name="description"
    content="Manage your account details and view your personal records."
  />
</svelte:head>

<div class="flex w-full min-w-0 flex-col gap-6">
  <header>
    <h1 class="text-3xl font-bold tracking-tight">Profile</h1>
    <p class="mt-2 text-base text-base-content/65">
      Account details, attendance, and payroll invoices.
    </p>
  </header>

  <nav
    class="flex flex-wrap gap-2 border-b border-base-300 pb-3"
    aria-label="Profile Sections"
  >
    {#each tabs as tab (tab.id)}
      <a
        href={tab.href}
        aria-current={selectedTab === tab.id ? "page" : undefined}
        class="rounded-lg px-4 py-2.5 text-sm font-medium text-base-content/70 transition-colors hover:bg-base-200 hover:text-base-content aria-[current=page]:bg-primary/10 aria-[current=page]:text-primary"
      >
        {tab.label}
      </a>
    {/each}
  </nav>

  {#if selectedTab === "attendance"}
    <AttendanceSection />
  {:else if selectedTab === "invoices"}
    <InvoicesSection />
  {:else}
    <section
      class="overflow-hidden rounded-2xl border border-base-300 bg-base-100"
      aria-labelledby="account-details-heading"
    >
      <div
        class="flex flex-col gap-5 border-b border-base-300 bg-base-200/50 p-6 sm:flex-row sm:items-center"
      >
        <div
          class="grid size-16 shrink-0 place-items-center rounded-2xl bg-primary/10 text-xl font-semibold text-primary"
          aria-hidden="true"
        >
          {initials}
        </div>
        <div class="min-w-0">
          <h2 id="account-details-heading" class="text-xl font-semibold">
            {user?.full_name || user?.username || "Your account"}
          </h2>
          <p class="mt-1 break-all text-base text-base-content/65">
            {user?.email || "Email not available"}
          </p>
        </div>
      </div>

      <dl class="grid gap-x-8 sm:grid-cols-2">
        <div class="border-b border-base-300 px-6 py-5 sm:border-r">
          <dt class="text-sm font-medium text-base-content/60">Full Name</dt>
          <dd class="mt-1 text-base">
            {user?.full_name || "Not provided"}
          </dd>
        </div>
        <div class="border-b border-base-300 px-6 py-5">
          <dt class="text-sm font-medium text-base-content/60">Username</dt>
          <dd class="mt-1 text-base">{user?.username || "Not available"}</dd>
        </div>
        <div class="px-6 py-5 sm:border-r">
          <dt class="text-sm font-medium text-base-content/60">Email</dt>
          <dd class="mt-1 break-all text-base">
            {user?.email || "Not available"}
          </dd>
        </div>
        <div class="px-6 py-5">
          <dt class="text-sm font-medium text-base-content/60">Access Roles</dt>
          <dd class="mt-1 text-base">
            {user?.roles?.length ? user.roles.map(roleLabel).join(", ") : "Standard account"}
          </dd>
        </div>
      </dl>

      <div
        class="flex items-start gap-3 border-t border-base-300 px-6 py-5 text-sm text-base-content/65"
      >
        <UserRoundIcon class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
        <p>
          Account details are managed by your workspace administrator. Use the
          sections above to view your attendance records and invoices.
        </p>
      </div>
    </section>
  {/if}
</div>
