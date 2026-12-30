<script lang="ts">
  import * as Table from "$lib/components/ui/table/index.js";
  import * as Avatar from "$lib/components/ui/avatar/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import type { BadgeVariant } from "$lib/components/ui/badge/badge.svelte";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";
  import DataTableFrame from "$lib/components/data-table-frame.svelte";
  import Pagination from "$lib/components/pagination.svelte";
  import TaskSelectCheckbox from "$lib/components/task-manager/project-task-table/task-select-checkbox.svelte";
  import { initials } from "$lib/task-manager/utils.js";
  import { OFFICIAL_CURRENCY } from "$lib/constants.js";
  import { payTypeLabel } from "$lib/payroll/pay-type.js";
  import type { PayrollRunSummary } from "$lib/payroll/types.js";

  let {
    runs,
    onOpen,
  }: {
    runs: PayrollRunSummary[];
    onOpen: (run: PayrollRunSummary) => void;
  } = $props();

  let page = $state(1);
  let pageSize = $state(25);
  let selected = $state<Record<string, boolean>>({});

  const total = $derived(runs.length);
  const pageCount = $derived(Math.max(1, Math.ceil(total / pageSize)));
  const pagedRuns = $derived(
    runs.slice((page - 1) * pageSize, page * pageSize),
  );
  const selectedOnPage = $derived(
    pagedRuns.filter((run) => selected[run.id]).length,
  );
  const allPageSelected = $derived(
    pagedRuns.length > 0 && selectedOnPage === pagedRuns.length,
  );
  const somePageSelected = $derived(
    selectedOnPage > 0 && !allPageSelected,
  );

  $effect(() => {
    if (page > pageCount) page = pageCount;
  });

  function toggleAllOnPage(checked: boolean) {
    const next = { ...selected };
    for (const run of pagedRuns) {
      if (checked) next[run.id] = true;
      else delete next[run.id];
    }
    selected = next;
  }

  function toggleRun(run: PayrollRunSummary, checked: boolean) {
    const next = { ...selected };
    if (checked) next[run.id] = true;
    else delete next[run.id];
    selected = next;
  }

  function titleCase(value: string): string {
    return value
      .replaceAll("_", " ")
      .toLowerCase()
      .replace(/\b[a-z]/g, (letter) => letter.toUpperCase());
  }

  function formatCurrency(value: number | string | undefined): string {
    return new Intl.NumberFormat("en-PH", {
      style: "currency",
      currency: OFFICIAL_CURRENCY,
    }).format(Number(value ?? 0));
  }

  function badgeVariant(status: string): BadgeVariant {
    if (["APPROVED", "PAID"].includes(status)) return "success";
    if (["IN_REVIEW", "PENDING"].includes(status)) return "warning";
    return "secondary";
  }
</script>

<div class="flex flex-col gap-3">
  <DataTableFrame caption="Employee payroll runs" class="run-table-scroll">
    <Table.Root class="min-w-max run-table">
      <Table.Caption class="sr-only">Employee payroll runs for this period</Table.Caption>
      <Table.Header>
        <Table.Row>
          <Table.Head scope="col" data-column-id="select">
            <div class="flex items-center">
              <TaskSelectCheckbox
                checked={allPageSelected}
                indeterminate={somePageSelected}
                onCheckedChange={(value: boolean) => toggleAllOnPage(value)}
                aria-label="Select all employees on this page"
              />
            </div>
          </Table.Head>
          <Table.Head scope="col" data-column-id="employee">
            <div class="flex items-center">Employee</div>
          </Table.Head>
          <Table.Head scope="col" data-column-id="type">
            <div class="flex items-center">Type</div>
          </Table.Head>
          <Table.Head scope="col" data-column-id="dtr">
            <div class="flex items-center">DTR</div>
          </Table.Head>
          <Table.Head scope="col" data-column-id="tasks">
            <div class="flex items-center">Tasks</div>
          </Table.Head>
          <Table.Head scope="col" data-column-id="status">
            <div class="flex items-center">Run status</div>
          </Table.Head>
          <Table.Head scope="col" data-column-id="net" class="text-right">
            <div class="flex items-center justify-end">Draft net</div>
          </Table.Head>
        </Table.Row>
      </Table.Header>
      <Table.Body>
        {#each pagedRuns as run (run.id)}
          <Table.Row
            class="cursor-pointer hover:bg-muted/55"
            data-state={selected[run.id] ? "selected" : undefined}
            onclick={() => onOpen(run)}
          >
            <Table.Cell data-column-id="select">
              <TaskSelectCheckbox
                checked={Boolean(selected[run.id])}
                onCheckedChange={(value: boolean) => toggleRun(run, value)}
                aria-label={`Select employee: ${run.employee_name}`}
              />
            </Table.Cell>
            <Table.Cell data-column-id="employee" class="run-employee-cell max-w-72">
              <div class="flex min-w-0 items-center gap-2">
                <Avatar.Root class="size-7" aria-hidden="true">
                  {#if run.avatar_url}
                    <Avatar.Image src={run.avatar_url} alt={run.employee_name} />
                  {/if}
                  <Avatar.Fallback seed={run.employee_id} class="text-xs">
                    {initials(run.employee_name)}
                  </Avatar.Fallback>
                </Avatar.Root>
                <span class="min-w-0 truncate">{run.employee_name}</span>
              </div>
            </Table.Cell>
            <Table.Cell data-column-id="type" class="max-w-40">
              {payTypeLabel(run)}
            </Table.Cell>
            <Table.Cell data-column-id="dtr">{titleCase(run.dtr_status)}</Table.Cell>
            <Table.Cell data-column-id="tasks">
              {run.tasks_pending_count} pending
            </Table.Cell>
            <Table.Cell data-column-id="status">
              <Badge variant={badgeVariant(run.status)}>
                {titleCase(run.status)}
              </Badge>
            </Table.Cell>
            <Table.Cell data-column-id="net" class="whitespace-nowrap text-right">
              {formatCurrency(run.draft_net)}
            </Table.Cell>
          </Table.Row>
        {:else}
          <Table.Row>
            <Table.Cell colspan={7} class="p-8" data-column-id="employee">
              <DataTableEmptyState
                title="No employee runs yet"
                description="Lock this period to prepare eligible payroll."
              />
            </Table.Cell>
          </Table.Row>
        {/each}
      </Table.Body>
    </Table.Root>
  </DataTableFrame>
  {#if total > 0}
    <Pagination
      size="sm"
      hideSummaryOnMobile
      {page}
      {pageSize}
      {total}
      loading={false}
      pageSizeOptions={[10, 25, 50, 100]}
      onchange={(next) => (page = next)}
      onpagesizechange={(next) => {
        pageSize = next;
        page = 1;
      }}
    />
  {/if}
</div>

<style>
  @container data-table (inline-size < 40rem) {
    :global(.run-table) {
      inline-size: 100%;
      min-inline-size: 100%;
      table-layout: fixed;
    }

    :global(.run-table th[data-column-id="select"]),
    :global(.run-table td[data-column-id="select"]) {
      inline-size: 1.625rem;
      padding-inline: 0.5rem 0;
    }

    :global(.run-table th[data-column-id="type"]),
    :global(.run-table td[data-column-id="type"]),
    :global(.run-table th[data-column-id="dtr"]),
    :global(.run-table td[data-column-id="dtr"]),
    :global(.run-table th[data-column-id="tasks"]),
    :global(.run-table td[data-column-id="tasks"]),
    :global(.run-table th[data-column-id="net"]),
    :global(.run-table td[data-column-id="net"]) {
      display: none;
    }

    :global(.run-table td[data-column-id="select"] + td.run-employee-cell) {
      padding-inline-start: 0.5rem;
    }

    :global(.run-table td.run-employee-cell) {
      white-space: normal;
    }
  }
</style>
