<script lang="ts">
  import { page } from "$app/state";
  import { goto } from "$app/navigation";
  import AccountSection from "$lib/components/profile/account-section.svelte";
  import AttendanceSection from "$lib/components/profile/attendance-section.svelte";
  import InvoicesSection from "$lib/components/profile/invoices-section.svelte";
  import SecuritySection from "$lib/components/profile/security-section.svelte";
  import PageHeader from "$lib/components/page-header.svelte";
  import * as Tabs from "$lib/components/ui/tabs/index.js";
  import ClockIcon from "@lucide/svelte/icons/clock";
  import KeyRoundIcon from "@lucide/svelte/icons/key-round";
  import ReceiptTextIcon from "@lucide/svelte/icons/receipt-text";
  import UserRoundIcon from "@lucide/svelte/icons/user-round";

  const TAB_ALIASES: Record<string, string> = {
    profile: "account",
    invoices: "payslips",
  };
  const VALID_TABS = ["account", "security", "attendance", "payslips"] as const;
  type TabId = (typeof VALID_TABS)[number];

  const selectedTab = $derived.by((): TabId => {
    const raw = page.url.searchParams.get("tab") ?? "";
    const id = TAB_ALIASES[raw] ?? raw;
    return (VALID_TABS as readonly string[]).includes(id)
      ? (id as TabId)
      : "account";
  });

  function selectTab(value: string) {
    const href = value === "account" ? "/profile" : `/profile?tab=${value}`;
    if (href === `${page.url.pathname}${page.url.search}`) return;
    void goto(href, { replaceState: true, keepFocus: true, noScroll: true });
  }
</script>

<svelte:head>
  <title>Profile · OCMC HQ</title>
  <meta
    name="description"
    content="Manage your account details and view your personal records."
  />
</svelte:head>

<div class="mx-auto flex w-full max-w-3xl flex-col gap-5">
  <PageHeader
    title="Profile"
    subtitle="Your account details, security, attendance, and payslips."
  />

  <Tabs.Root value={selectedTab} onValueChange={selectTab} class="gap-4">
    <Tabs.List>
      <Tabs.Trigger value="account">
        <UserRoundIcon />
        Account
      </Tabs.Trigger>
      <Tabs.Trigger value="security">
        <KeyRoundIcon />
        Security
      </Tabs.Trigger>
      <Tabs.Trigger value="attendance">
        <ClockIcon />
        Attendance
      </Tabs.Trigger>
      <Tabs.Trigger value="payslips">
        <ReceiptTextIcon />
        Payslips
      </Tabs.Trigger>
    </Tabs.List>

    <Tabs.Content value="account">
      {#if selectedTab === "account"}
        <AccountSection />
      {/if}
    </Tabs.Content>
    <Tabs.Content value="security">
      {#if selectedTab === "security"}
        <SecuritySection />
      {/if}
    </Tabs.Content>
    <Tabs.Content value="attendance">
      {#if selectedTab === "attendance"}
        <AttendanceSection />
      {/if}
    </Tabs.Content>
    <Tabs.Content value="payslips">
      {#if selectedTab === "payslips"}
        <InvoicesSection />
      {/if}
    </Tabs.Content>
  </Tabs.Root>
</div>
