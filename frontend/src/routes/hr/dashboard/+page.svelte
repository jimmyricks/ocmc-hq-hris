<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import * as Empty from "$lib/components/ui/empty/index.js";
  import * as Item from "$lib/components/ui/item/index.js";
  import * as Alert from "$lib/components/ui/alert/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import type { BadgeVariant } from "$lib/components/ui/badge/badge.svelte";
  import { Button } from "$lib/components/ui/button/index.js";
  import PageHeader from "$lib/components/page-header.svelte";
  import { onMount } from "svelte";
  import { goto } from "$app/navigation";
  import { getToken } from "$lib/auth";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { attendanceApi } from "$lib/attendance/api";
  import { OFFICIAL_CURRENCY } from "$lib/constants.js";
  import { payrollApi } from "$lib/payroll/api.js";
  import type {
    PayrollOverviewSummary,
    PayrollPeriod,
  } from "$lib/payroll/types.js";
  import { getHRDirectory } from "$lib/api/workspaces";

  import ArrowUpRightIcon from "@lucide/svelte/icons/arrow-up-right";
  import BanknoteIcon from "@lucide/svelte/icons/banknote";
  import CalendarDaysIcon from "@lucide/svelte/icons/calendar-days";
  import CheckSquare2Icon from "@lucide/svelte/icons/check-square-2";
  import ChevronRightIcon from "@lucide/svelte/icons/chevron-right";
  import ClockIcon from "@lucide/svelte/icons/clock";
  import ClipboardCheckIcon from "@lucide/svelte/icons/clipboard-check";
  import UsersIcon from "@lucide/svelte/icons/users";

  const appState = useAppState();
  let allowed = $state(false);
  let loading = $state(true);
  let loadError = $state("");
  let payrollSummary = $state<
    Awaited<ReturnType<typeof payrollApi.getHrSummary>> | null
  >(null);
  let payrollOverview = $state<PayrollOverviewSummary | null>(null);
  let recentPeriods = $state<PayrollPeriod[]>([]);
  let pendingAttendanceCount = $state<number | null>(null);
  let pendingCorrectionCount = $state<number | null>(null);
  let peopleCount = $state<number | null>(null);

  const periodStatusVariants: Record<PayrollPeriod["status"], BadgeVariant> = {
    OPEN: "warning",
    LOCKED: "warning",
    IN_REVIEW: "warning",
    APPROVED: "secondary",
    PAID: "success",
  };

  const statCards = $derived([
    {
      label: "Payroll periods",
      value: payrollSummary?.period_count ?? null,
      note: "Across all periods",
      icon: CalendarDaysIcon,
      tone: "text-primary",
    },
    {
      label: "Payroll runs to review",
      value: payrollOverview?.review_run_count ?? null,
      note: "Draft or under review",
      icon: CheckSquare2Icon,
      tone: "text-secondary",
    },
    {
      label: "Attendance to review",
      value: pendingAttendanceCount,
      note: "Completed records awaiting review",
      icon: ClockIcon,
      tone: "text-warning",
    },
    {
      label: "Payroll value",
      value: payrollSummary
        ? formatCurrency(payrollSummary.payroll_total)
        : null,
      note: "All periods and entry statuses",
      icon: BanknoteIcon,
      tone: "text-success",
    },
  ]);

  function formatCurrency(value: number | string) {
    return new Intl.NumberFormat("en-PH", {
      style: "currency",
      currency: OFFICIAL_CURRENCY,
      maximumFractionDigits: 0,
    }).format(Number(value) || 0);
  }

  function formatDate(value: string | null | undefined) {
    if (!value) return "—";
    const [year, month, day] = value.slice(0, 10).split("-").map(Number);
    if (!year || !month || !day) return value.slice(0, 10);

    return new Intl.DateTimeFormat("en-PH", {
      month: "short",
      day: "numeric",
      year: "numeric",
    }).format(new Date(year, month - 1, day));
  }

  function periodStatusLabel(status: PayrollPeriod["status"]) {
    return status.charAt(0).toUpperCase() + status.slice(1);
  }

  async function loadDashboard() {
    loading = true;
    loadError = "";
    try {
      const [
        summary,
        overview,
        periods,
        attendance,
        corrections,
        people,
      ] = await Promise.all([
        payrollApi.getHrSummary(),
        payrollApi.getPeriodsOverviewPage(1, 1),
        payrollApi.getPeriodsPage(1, 5),
        attendanceApi.getPending(1, 1),
        attendanceApi.getPendingCorrections(),
        getHRDirectory(1, 1),
      ]);

      payrollSummary = summary;
      payrollOverview = overview.summary;
      recentPeriods = periods.items;
      pendingAttendanceCount = attendance.total;
      pendingCorrectionCount = corrections.length;
      peopleCount = people.total;
    } catch (error) {
      loadError =
        error instanceof Error
          ? error.message
          : "The HR dashboard could not load.";
    } finally {
      loading = false;
    }
  }

  async function authorizeAndLoad() {
    if (!getToken()) {
      await goto("/login");
      return;
    }

    const boot = await appState.ensureBoot();
    if (!boot) {
      await goto("/login");
      return;
    }
    if (!boot.user.roles.includes("hr")) {
      await goto("/dashboard");
      return;
    }

    allowed = true;
    await loadDashboard();
  }

  onMount(() => {
    void authorizeAndLoad();
  });
</script>

<svelte:head>
  <title>HRIS Dashboard · OCMC HQ</title>
  <meta
    name="description"
    content="Review payroll, attendance, and employee status across OCMC HQ."
  />
</svelte:head>

{#if !allowed}
  <div
    class="flex min-h-48 items-center justify-center"
    role="status"
    aria-label="Loading HR dashboard"
  >
    <span class="inline-block animate-spin rounded-full border-2 border-current border-t-transparent text-primary size-7" role="status" aria-label="Loading"></span>
  </div>
{:else}
  <div class="flex flex-col gap-6">
    <PageHeader
      title="HRIS Dashboard"
      subtitle="Payroll, attendance, and workforce activity in one place."
    >
      <Button variant="default" size="sm" href="/payroll">
        Open Payroll
        <ArrowUpRightIcon class="size-4" aria-hidden="true" />
      </Button>
    </PageHeader>

    {#if loadError}
      <Alert.Root variant="destructive" class="flex flex-wrap items-center justify-between gap-3">
        <p>{loadError}</p>
        <Button variant="ghost" size="sm"
          type="button"
          onclick={() => void loadDashboard()}
        >
          Try again
        </Button>
      </Alert.Root>
    {/if}

    <div
      class="grid gap-3 w-full grid-flow-row border border-border bg-card lg:grid-flow-col lg:auto-cols-fr"
      aria-busy={loading}
    >
      {#each statCards as item (item.label)}
        <Card.Root class="grid gap-1 p-4">
          <div
            class="shrink-0 text-muted-foreground flex size-10 items-center justify-center {item.tone}"
          >
            <item.icon class="size-[18px]" aria-hidden="true" />
          </div>
          <div class="text-sm text-muted-foreground">{item.label}</div>
          <div class="text-2xl font-semibold tabular-nums">
            {loading ? "—" : (item.value ?? "—")}
          </div>
          <div class="text-sm text-muted-foreground">{item.note}</div>
        </Card.Root>
      {/each}
    </div>

    <div
      class="grid items-start gap-5 lg:grid-cols-[minmax(0,3fr)_minmax(0,1fr)]"
    >
      <Card.Root role="region" class="py-0">
        <Card.Header class="flex p-5 pb-4 flex-row items-center justify-between gap-3">
          <Card.Title>Payroll overview</Card.Title>
          <Button variant="secondary" size="sm" href="/payroll">
            Manage payroll
            <ArrowUpRightIcon class="size-4" aria-hidden="true" />
          </Button>
        </Card.Header>
        <Card.Content class="px-5 pb-5 space-y-5">
          <dl class="grid gap-3 rounded-xl bg-muted/50 p-4 sm:grid-cols-2">
            <div>
              <dt class="text-sm text-foreground/60">Payroll runs to review</dt>
              <dd class="mt-1 text-xl font-semibold tabular-nums">
                {loading ? "—" : (payrollOverview?.review_run_count ?? 0)}
              </dd>
            </div>
            <div>
              <dt class="text-sm text-foreground/60">Approved runs to pay</dt>
              <dd class="mt-1 text-xl font-semibold tabular-nums">
                {loading ? "—" : (payrollOverview?.awaiting_payment_run_count ?? 0)}
              </dd>
            </div>
            <div>
              <dt class="text-sm text-foreground/60">Approved submissions</dt>
              <dd class="mt-1 text-xl font-semibold tabular-nums">
                {loading
                  ? "—"
                  : (payrollSummary?.approved_submission_count ?? 0)}
              </dd>
            </div>
            <div>
              <dt class="text-sm text-foreground/60">
                Payslip value (all statuses)
              </dt>
              <dd class="mt-1 text-xl font-semibold tabular-nums">
                {loading || !payrollSummary
                  ? "—"
                  : formatCurrency(payrollSummary.payslip_total)}
              </dd>
            </div>
          </dl>

          <section aria-busy={loading}>
            <div class="mb-2 flex items-center justify-between gap-3">
              <h2 class="font-semibold">Recent pay periods</h2>
              <span class="text-sm text-foreground/60">Latest 5</span>
            </div>
            {#if loading}
              <div class="space-y-3">
                {#each Array.from({ length: 3 }) as _, index (index)}
                  <Skeleton class="h-14 w-full" aria-hidden="true"></Skeleton>
                {/each}
              </div>
            {:else if recentPeriods.length === 0}
              <Empty.Root class="p-8">
                <Empty.Header>
                  <Empty.Title>No payroll periods</Empty.Title>
                  <Empty.Description>No payroll periods have been created yet.</Empty.Description>
                </Empty.Header>
              </Empty.Root>
            {:else}
              <Item.Group class="gap-0 divide-y divide-border/70">
                {#each recentPeriods as period (period.id)}
                  <Item.Root class="w-full rounded-none text-left hover:bg-muted/50">
                    {#snippet child({ props })}
                      <a href="/payroll/{period.id}" {...props}>
                        <Item.Content class="min-w-0">
                          <Item.Title class="w-full truncate">
                            {period.label}
                          </Item.Title>
                          <Item.Description class="truncate">
                            {formatDate(period.start_date)} - {formatDate(
                              period.end_date,
                            )}
                          </Item.Description>
                        </Item.Content>
                        <Item.Actions class="ml-auto shrink-0 gap-2">
                          <Badge variant={periodStatusVariants[period.status]}>
                            {periodStatusLabel(period.status)}
                          </Badge>
                          <ChevronRightIcon
                            class="size-4 text-foreground/40"
                            aria-hidden="true"
                          />
                        </Item.Actions>
                      </a>
                    {/snippet}
                  </Item.Root>
                {/each}
              </Item.Group>
            {/if}
          </section>
        </Card.Content>
      </Card.Root>

      <aside class="flex min-w-0 flex-col gap-5" aria-label="HR operations">
        <Card.Root role="region" class="py-0">
          <Card.Header class="flex gap-2 p-5 pb-4 flex-row items-center justify-between">
            <Card.Title>Attendance review</Card.Title>
            <ClipboardCheckIcon
              class="size-4 text-primary"
              aria-hidden="true"
            />
          </Card.Header>
          <Card.Content class="px-5 pb-5 space-y-4">
            <div class="space-y-3">
              <div class="flex items-center justify-between gap-3">
                <span class="text-sm text-foreground/70">
                  DTR records awaiting review
                </span>
                <strong class="tabular-nums">
                  {loading ? "—" : (pendingAttendanceCount ?? 0)}
                </strong>
              </div>
              <div class="flex items-center justify-between gap-3">
                <span class="text-sm text-foreground/70">
                  Corrections awaiting review
                </span>
                <strong class="tabular-nums">
                  {loading ? "—" : (pendingCorrectionCount ?? 0)}
                </strong>
              </div>
            </div>
            <Button variant="secondary" size="sm"
              href="/hr/attendance"
              class="w-full justify-between"
            >
              Review attendance
              <ArrowUpRightIcon class="size-4" aria-hidden="true" />
            </Button>
          </Card.Content>
        </Card.Root>

        <Card.Root role="region" class="py-0">
          <Card.Header class="flex gap-2 p-5 pb-4 flex-row items-center justify-between">
            <Card.Title>Employee directory</Card.Title>
            <UsersIcon class="size-4 text-primary" aria-hidden="true" />
          </Card.Header>
          <Card.Content class="px-5 pb-5 space-y-4">
            <div>
              <p class="text-3xl font-semibold tabular-nums">
                {loading ? "—" : (peopleCount ?? 0)}
              </p>
              <p class="mt-1 text-sm text-foreground/60">
                People and their pay settings
              </p>
            </div>
            <Button variant="secondary" size="sm"
              href="/employees"
              class="w-full justify-between"
            >
              Open employees
              <ArrowUpRightIcon class="size-4" aria-hidden="true" />
            </Button>
          </Card.Content>
        </Card.Root>
      </aside>
    </div>
  </div>
{/if}
