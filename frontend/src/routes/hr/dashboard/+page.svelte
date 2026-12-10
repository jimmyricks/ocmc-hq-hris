<script lang="ts">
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

  const periodStatusTones: Record<PayrollPeriod["status"], string> = {
    OPEN: "badge-warning",
    LOCKED: "badge-warning",
    IN_REVIEW: "badge-warning",
    APPROVED: "badge-secondary",
    PAID: "badge-success",
  };

  const stats = $derived([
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
    <span class="loading loading-spinner loading-sm text-primary size-7" role="status" aria-label="Loading"></span>
  </div>
{:else}
  <div class="flex flex-col gap-6">
    <header class="flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold tracking-tight">HRIS Dashboard</h1>
        <p class="mt-1 max-w-2xl text-sm text-base-content/60">
          Payroll, attendance, and workforce activity in one place.
        </p>
      </div>
      <a href="/payroll" class="btn btn-primary btn-sm gap-1.5">
        Open Payroll
        <ArrowUpRightIcon class="size-4" aria-hidden="true" />
      </a>
    </header>

    {#if loadError}
      <div
        class="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-error/20 bg-error/5 px-4 py-3 text-sm text-error"
        role="alert"
      >
        <p>{loadError}</p>
        <button
          type="button"
          class="btn btn-ghost btn-sm"
          onclick={() => void loadDashboard()}
        >
          Try again
        </button>
      </div>
    {/if}

    <div
      class="stats w-full stats-vertical border border-base-300 bg-base-100 lg:stats-horizontal"
      aria-busy={loading}
    >
      {#each stats as stat (stat.label)}
        <div class="stat">
          <div
            class="stat-figure flex size-10 items-center justify-center {stat.tone}"
          >
            <stat.icon class="size-[18px]" aria-hidden="true" />
          </div>
          <div class="stat-title">{stat.label}</div>
          <div class="stat-value tabular-nums">
            {loading ? "—" : (stat.value ?? "—")}
          </div>
          <div class="stat-desc">{stat.note}</div>
        </div>
      {/each}
    </div>

    <div
      class="grid items-start gap-5 lg:grid-cols-[minmax(0,3fr)_minmax(0,1fr)]"
    >
      <section class="card bg-base-100 shadow-sm overflow-hidden">
        <header class="flex flex-col gap-2 p-5 pb-4 flex-row items-center justify-between gap-3">
          <h3 class="card-title text-base font-semibold">Payroll overview</h3>
          <a href="/payroll" class="btn btn-soft btn-sm gap-1">
            Manage payroll
            <ArrowUpRightIcon class="size-4" aria-hidden="true" />
          </a>
        </header>
        <div class="px-5 pb-5 space-y-5">
          <dl class="grid gap-3 rounded-box bg-base-200/50 p-4 sm:grid-cols-2">
            <div>
              <dt class="text-sm text-base-content/60">Payroll runs to review</dt>
              <dd class="mt-1 text-xl font-semibold tabular-nums">
                {loading ? "—" : (payrollOverview?.review_run_count ?? 0)}
              </dd>
            </div>
            <div>
              <dt class="text-sm text-base-content/60">Approved runs to pay</dt>
              <dd class="mt-1 text-xl font-semibold tabular-nums">
                {loading ? "—" : (payrollOverview?.awaiting_payment_run_count ?? 0)}
              </dd>
            </div>
            <div>
              <dt class="text-sm text-base-content/60">Approved submissions</dt>
              <dd class="mt-1 text-xl font-semibold tabular-nums">
                {loading
                  ? "—"
                  : (payrollSummary?.approved_submission_count ?? 0)}
              </dd>
            </div>
            <div>
              <dt class="text-sm text-base-content/60">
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
              <span class="text-sm text-base-content/60">Latest 5</span>
            </div>
            {#if loading}
              <div class="space-y-3">
                {#each Array.from({ length: 3 }) as _, index (index)}
                  <div class="skeleton h-14 w-full" aria-hidden="true"></div>
                {/each}
              </div>
            {:else if recentPeriods.length === 0}
              <p
                class="rounded-lg border border-base-300 bg-base-100 px-4 py-8 text-center text-sm text-base-content/60"
              >
                No payroll periods have been created yet.
              </p>
            {:else}
              <div class="divide-y divide-base-300/70">
                {#each recentPeriods as period (period.id)}
                  <a
                    href="/payroll/{period.id}"
                    class="flex items-center justify-between gap-3 py-3 transition hover:bg-base-200/50"
                  >
                    <span class="min-w-0">
                      <span class="block truncate font-medium">
                        {period.label}
                      </span>
                      <span class="mt-0.5 block text-sm text-base-content/60">
                        {formatDate(period.start_date)} - {formatDate(
                          period.end_date,
                        )}
                      </span>
                    </span>
                    <span
                      class={`badge badge-soft ${periodStatusTones[period.status]}`}
                    >
                      {periodStatusLabel(period.status)}
                    </span>
                    <ChevronRightIcon
                      class="size-4 shrink-0 text-base-content/40"
                      aria-hidden="true"
                    />
                  </a>
                {/each}
              </div>
            {/if}
          </section>
        </div>
      </section>

      <aside class="flex min-w-0 flex-col gap-5" aria-label="HR operations">
        <section class="card bg-base-100 shadow-sm overflow-hidden">
          <header class="flex flex-col gap-2 p-5 pb-4 flex-row items-center justify-between">
            <h3 class="card-title text-base font-semibold">Attendance review</h3>
            <ClipboardCheckIcon
              class="size-4 text-primary"
              aria-hidden="true"
            />
          </header>
          <div class="px-5 pb-5 space-y-4">
            <div class="space-y-3">
              <div class="flex items-center justify-between gap-3">
                <span class="text-sm text-base-content/70">
                  DTR records awaiting review
                </span>
                <strong class="tabular-nums">
                  {loading ? "—" : (pendingAttendanceCount ?? 0)}
                </strong>
              </div>
              <div class="flex items-center justify-between gap-3">
                <span class="text-sm text-base-content/70">
                  Corrections awaiting review
                </span>
                <strong class="tabular-nums">
                  {loading ? "—" : (pendingCorrectionCount ?? 0)}
                </strong>
              </div>
            </div>
            <a
              href="/hr/attendance"
              class="btn btn-soft btn-sm w-full justify-between"
            >
              Review attendance
              <ArrowUpRightIcon class="size-4" aria-hidden="true" />
            </a>
          </div>
        </section>

        <section class="card bg-base-100 shadow-sm overflow-hidden">
          <header class="flex flex-col gap-2 p-5 pb-4 flex-row items-center justify-between">
            <h3 class="card-title text-base font-semibold">Employee directory</h3>
            <UsersIcon class="size-4 text-primary" aria-hidden="true" />
          </header>
          <div class="px-5 pb-5 space-y-4">
            <div>
              <p class="text-3xl font-semibold tabular-nums">
                {loading ? "—" : (peopleCount ?? 0)}
              </p>
              <p class="mt-1 text-sm text-base-content/60">
                People and their pay settings
              </p>
            </div>
            <a
              href="/employees"
              class="btn btn-soft btn-sm w-full justify-between"
            >
              Open employees
              <ArrowUpRightIcon class="size-4" aria-hidden="true" />
            </a>
          </div>
        </section>
      </aside>
    </div>
  </div>
{/if}
