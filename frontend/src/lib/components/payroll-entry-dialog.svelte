<script lang="ts">
  import { toast } from "$lib/notifications";
  import { payrollApi } from "$lib/payroll/api.js";
  import type {
    PayrollEntry,
    PayrollLineItem,
    PayrollPeriod,
  } from "$lib/payroll/types.js";
  import type { User } from "$lib/task-manager/types.js";
  import { OFFICIAL_CURRENCY } from "$lib/constants.js";
  import * as Dialog from "$lib/components/ui/dialog/index.js";

  import BanknoteIcon from "@lucide/svelte/icons/banknote";
  import CheckIcon from "@lucide/svelte/icons/check";
  import SaveIcon from "@lucide/svelte/icons/save";
  import InfoIcon from "@lucide/svelte/icons/info";
  import XIcon from "@lucide/svelte/icons/x";

  let {
    open = $bindable(false),
    periodId,
    entryId,
    period,
    users,
    onupdated,
    onclose,
  }: {
    open?: boolean;
    periodId: string;
    entryId: string;
    period: PayrollPeriod | null;
    users: User[];
    onupdated?: () => void | Promise<void>;
    onclose?: () => void;
  } = $props();

  const reviewPopoverUid = $props.id();
  const reviewPopoverId = `pay-review-info-${reviewPopoverUid}`;
  const reviewPopoverAnchor = `--${reviewPopoverId.replace(/[^a-zA-Z0-9_-]/g, "-")}`;
  let entry = $state<PayrollEntry | null>(null);
  let lineItems = $state<PayrollLineItem[]>([]);
  let lineItemsLoading = $state(false);
  let entryLoading = $state(true);
  let actionLoading = $state(false);
  let adjustmentLoading = $state(false);
  let rateDrafts = $state<Record<string, string>>({});
  let adjustmentReason = $state("");
  let error = $state("");
  let currentLoadKey = $state("");

  const ENTRY_STATUS_META: Record<
    string,
    { label: string; badgeClass: string }
  > = {
    draft: { label: "Draft", badgeClass: "badge-soft badge-secondary" },
    under_review: {
      label: "Under Review",
      badgeClass: "badge-soft badge-warning",
    },
    approved: { label: "Approved", badgeClass: "badge-soft badge-success" },
    paid: { label: "Paid", badgeClass: "badge-soft badge-success" },
  };
  const entryStatusMeta = $derived(
    entry ? (ENTRY_STATUS_META[entry.status] ?? ENTRY_STATUS_META.draft) : null,
  );
  const canEditRates = $derived(
    Boolean(
      entry &&
        (entry.status === "draft" || entry.status === "under_review") &&
        period?.status === "OPEN",
    ),
  );
  const editableLineItems = $derived(
    lineItems.map((item) => {
      const rate = Number(
        rateDrafts[item.id] ?? Number(item.rate ?? 0).toFixed(2),
      );
      const currentRate = Number(item.rate ?? 0);
      const valid = Number.isFinite(rate) && rate > 0;

      return {
        item,
        rate,
        valid,
        changed: !valid || rate.toFixed(2) !== currentRate.toFixed(2),
      };
    }),
  );
  const rateChanges = $derived(
    editableLineItems
      .filter((line) => line.valid && line.changed)
      .map((line) => ({
        line_item_id: line.item.id,
        rate: line.rate.toFixed(2),
      })),
  );
  const hasRateChanges = $derived(
    editableLineItems.some((line) => line.changed),
  );
  const proposedTotalCents = $derived(
    editableLineItems.some((line) => !line.valid)
      ? null
      : editableLineItems.reduce(
          (total, line) =>
            total +
            Math.round(line.rate * Number(line.item.quantity ?? 1) * 100),
          0,
        ),
  );

  $effect(() => {
    if (!hasRateChanges) adjustmentReason = "";
  });

  function formatCurrency(value: number | string | undefined): string {
    return new Intl.NumberFormat("en-PH", {
      style: "currency",
      currency: OFFICIAL_CURRENCY,
    }).format(Number(value ?? 0));
  }

  function userName(id: string): string {
    return users.find((user) => user.id === id)?.full_name ?? id;
  }

  function isCurrentLoad(loadKey: string): boolean {
    return open && currentLoadKey === loadKey;
  }

  $effect(() => {
    if (!open) {
      currentLoadKey = "";
      entryLoading = true;
      lineItemsLoading = false;
      entry = null;
      lineItems = [];
      return;
    }
    if (!periodId || !entryId) return;

    const loadKey = `${periodId}:${entryId}`;
    if (currentLoadKey === loadKey) return;

    currentLoadKey = loadKey;
    entry = null;
    lineItems = [];
    rateDrafts = {};
    adjustmentReason = "";
    error = "";
    void loadEntry(periodId, entryId, loadKey);
  });

  async function loadEntry(
    currentPeriodId: string,
    currentEntryId: string,
    loadKey: string,
  ) {
    entryLoading = true;
    error = "";
    try {
      const result = await payrollApi.getEntryForPeriod(
        currentPeriodId,
        currentEntryId,
      );
      if (!isCurrentLoad(loadKey)) return;
      entry = result;
      await loadLineItems(currentEntryId, loadKey);
    } catch (err) {
      if (isCurrentLoad(loadKey)) {
        error = err instanceof Error ? err.message : "Failed to load entry.";
      }
    } finally {
      if (isCurrentLoad(loadKey)) entryLoading = false;
    }
  }

  async function loadLineItems(
    currentEntryId = entryId,
    loadKey = `${periodId}:${entryId}`,
  ) {
    lineItemsLoading = true;
    error = "";
    try {
      const result = await payrollApi.getLineItemsForEntry(currentEntryId);
      if (!isCurrentLoad(loadKey)) return;
      lineItems = result;
    } catch (err) {
      if (isCurrentLoad(loadKey)) {
        error =
          err instanceof Error ? err.message : "Failed to load line items.";
      }
    } finally {
      if (isCurrentLoad(loadKey)) lineItemsLoading = false;
    }
  }

  function handleOpenChange(nextOpen: boolean) {
    if (!nextOpen) onclose?.();
  }

  async function handleSaveAdjustments(event: SubmitEvent) {
    event.preventDefault();
    if (!entry) return;
    if (!rateChanges.length) {
      toast.error("Enter a different rate before saving.");
      return;
    }
    if (!adjustmentReason.trim()) {
      toast.error("Enter a reason for the rate adjustments.");
      return;
    }

    adjustmentLoading = true;
    try {
      entry = await payrollApi.adjustEntryRates(
        entry.id,
        rateChanges,
        adjustmentReason.trim(),
      );
      await loadLineItems();
      rateDrafts = {};
      adjustmentReason = "";
      toast.success("Rate adjustments saved and recorded.");
      await onupdated?.();
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : "Could not save rate adjustments.",
      );
    } finally {
      adjustmentLoading = false;
    }
  }

  async function handleApprove() {
    if (!entry || hasRateChanges) return;
    actionLoading = true;
    try {
      entry = await payrollApi.approveEntry(entry.id);
      toast.success(`Employee pay approved for ${userName(entry.user_id)}.`);
      await onupdated?.();
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : "Failed to approve entry.",
      );
    } finally {
      actionLoading = false;
    }
  }

  async function handlePay() {
    if (!entry) return;
    if (
      !confirm(
        `Has ${formatCurrency(entry.total_amount)} already been paid to ${userName(entry.user_id)} outside OCMC HQ? Confirming records the payment and marks this entry as paid; it does not transfer money.`,
      )
    ) {
      return;
    }

    actionLoading = true;
    try {
      entry = await payrollApi.payEntry(entry.id);
      toast.success(`Payment recorded for ${userName(entry.user_id)}`);
      await onupdated?.();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to pay entry.");
    } finally {
      actionLoading = false;
    }
  }
</script>

<Dialog.Root bind:open onOpenChange={handleOpenChange}>
  <Dialog.Content
    class="max-h-[90dvh] w-[calc(100dvw-2rem)] max-w-168! overflow-y-auto"
  >
    <Dialog.Header class="flex! flex-row items-center justify-between ">
      <span class="flex min-w-0 flex-wrap items-center gap-2">
        <Dialog.Title>
          {entry ? userName(entry.user_id) : "Payroll Entry"}
        </Dialog.Title>
        {#if entry && entryStatusMeta}
          <span class={`badge badge-sm ${entryStatusMeta.badgeClass}`}>
            {entryStatusMeta.label}
          </span>
        {/if}
      </span>
      <Dialog.Close
        class="btn btn-ghost btn-sm btn-square"
        aria-label="Close payroll entry"
        autofocus
      >
        <XIcon class="size-4" aria-hidden="true" />
      </Dialog.Close>
    </Dialog.Header>

    {#if error}
      <div
        class="flex flex-wrap items-center justify-between gap-3 rounded-box border border-error/20 bg-error/5 px-4 py-3 text-error"
        role="alert"
      >
        <p>{error}</p>
        <button
          type="button"
          class="btn btn-ghost btn-sm"
          onclick={() =>
            void loadEntry(periodId, entryId, `${periodId}:${entryId}`)}
        >
          Try Again
        </button>
      </div>
    {/if}

    {#if entry && (entry.status === "approved" || entry.status === "paid")}
      <section
        class="flex flex-col gap-3 rounded-box border border-base-300 bg-base-100 p-4 sm:flex-row sm:items-center sm:justify-between"
        aria-labelledby="entry-next-step-heading"
      >
        <div class="space-y-1">
          <h2 id="entry-next-step-heading" class="font-semibold">Next Step</h2>
          {#if entry.status === "approved"}
            {#if period?.status === "APPROVED"}
              <p class="text-sm text-base-content/75">
                Record payment only after the employee has been paid outside
                OCMC HQ.
              </p>
            {:else}
              <p class="text-sm text-base-content/75">
                Waiting for the period-level Approve Pay action. The invoice is
                not issued yet.
              </p>
            {/if}
          {:else}
            <p class="text-sm text-base-content/75">
              Payment is recorded. OCMC HQ does not transfer funds.
            </p>
          {/if}
        </div>
      </section>
    {/if}

    {#if entry}
      <section class="space-y-3" aria-labelledby="included-work-heading">
        <div class="flex flex-row items-center gap-2">
          <h3 id="included-work-heading" class="text-md font-medium">
            Included Work
          </h3>
          {#if canEditRates}
            <div class="shrink-0">
              <button
                type="button"
                class="btn btn-square btn-ghost btn-xs text-info"
                aria-label="More information about employee pay review"
                popovertarget={reviewPopoverId}
                style={`anchor-name: ${reviewPopoverAnchor}`}
              >
                <InfoIcon class="size-4" aria-hidden="true" />
              </button>
              <div
                id={reviewPopoverId}
                popover="auto"
                class="dropdown dropdown-start w-72 payroll-review-popover"
                style={`position-anchor: ${reviewPopoverAnchor}`}
                role="note"
                aria-labelledby={`${reviewPopoverId}-title`}
              >
                <div
                  class="card card-sm rounded-box border border-base-300 bg-base-100 shadow-lg"
                >
                  <div class="card-body">
                    <h3 id={`${reviewPopoverId}-title`} class="card-title">
                      Employee Pay Review
                    </h3>
                    <p>
                      Review this employee's work, adjust rates with a reason if
                      needed, then approve their pay. The invoice is issued
                      after the whole period is approved.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          {/if}
        </div>
        {#if entryLoading || lineItemsLoading}
          <ul class="grid gap-2" aria-label="Loading payroll line items">
            {#each Array.from({ length: 3 }) as _, index (index)}
              <li><div class="skeleton h-12 w-full rounded-box" aria-hidden="true"></div></li>
            {/each}
          </ul>
        {:else if lineItems.length === 0}
          <div
            class="rounded-box border border-base-300 px-4 py-8 text-center"
            role="status"
          >
            <p class="font-medium">No Work Items</p>
            <p class="mt-1 text-sm text-base-content/70">
              This entry has no payroll line items to review.
            </p>
          </div>
        {:else}
          <form
            id="adjust-pay-form"
            aria-labelledby="adjust-pay-heading"
            onsubmit={handleSaveAdjustments}
            class="space-y-4"
          >
            <fieldset class="space-y-4">
              <legend id="adjust-pay-heading" class="sr-only">
                Payroll Work Items and Rates
              </legend>
              <table class="table table-fixed w-full text-sm border">
                <caption class="sr-only">
                  Payroll work items and rates for {userName(entry.user_id)}
                </caption>
                <colgroup>
                  <col class="w-3/5 md:w-3/4" />
                  <col class="w-2/5 md:w-1/4" />
                </colgroup>
                <thead>
                  <tr>
                    <th scope="col" class="text-sm font-semibold normal-case">
                      Work Item
                    </th>
                    <th
                      scope="col"
                      class="text-right text-sm font-semibold normal-case"
                    >
                      Rate
                    </th>
                  </tr>
                </thead>
                <tbody class="text-sm font-normal">
                  {#each editableLineItems as line (line.item.id)}
                    {@const item = line.item}
                    {@const taskTitle =
                      item.task_title || "Task details unavailable"}
                    {@const rateId = `payroll-rate-${entry.id}-${item.id}`}
                    <tr>
                      <td class="min-w-0 break-words">
                        <p class="font-medium break-words">{taskTitle}</p>
                        {#if item.task_type_name || item.submission_notes}
                          <p
                            class="mt-1 break-words text-sm text-base-content/70"
                          >
                            {[item.task_type_name, item.submission_notes]
                              .filter(Boolean)
                              .join(" · ")}
                          </p>
                        {/if}
                      </td>
                      <td class="text-right">
                        {#if canEditRates}
                          <label class="sr-only" for={rateId}>
                            Rate for {taskTitle}
                          </label>
                          <input
                            id={rateId}
                            name={`rate-${item.id}`}
                            class="input input-sm input-bordered ml-auto block w-full min-w-0 max-w-48 text-right tabular-nums"
                            type="number"
                            min="0.01"
                            step="0.01"
                            required
                            disabled={adjustmentLoading || lineItemsLoading}
                            value={rateDrafts[item.id] ??
                              Number(item.rate ?? 0).toFixed(2)}
                            oninput={(event) =>
                              (rateDrafts = {
                                ...rateDrafts,
                                [item.id]: event.currentTarget.value,
                              })}
                          />
                        {:else}
                          <span class="whitespace-nowrap tabular-nums">
                            {formatCurrency(item.rate)}
                          </span>
                        {/if}
                      </td>
                    </tr>
                  {/each}
                </tbody>
                <tfoot class="text-sm">
                  <tr>
                    <th scope="row" class="font-semibold">
                      {canEditRates ? "Subtotal" : "Total Pay"}
                    </th>
                    <td class="text-right font-semibold tabular-nums">
                      {proposedTotalCents === null
                        ? "—"
                        : formatCurrency(proposedTotalCents / 100)}
                    </td>
                  </tr>
                </tfoot>
              </table>
              {#if canEditRates && hasRateChanges}
                <div class="form-control">
                  <label class="label" for="payroll-adjustment-reason">
                    <span class="label-text">Reason for Rate Adjustments</span>
                  </label>
                  <p
                    id="payroll-adjustment-reason-help"
                    class="mb-2 text-sm text-base-content/70"
                  >
                    Required for the audit history and ledger adjustment.
                  </p>
                  <textarea
                    id="payroll-adjustment-reason"
                    name="adjustment_reason"
                    class="textarea textarea-bordered w-full"
                    rows="2"
                    minlength="3"
                    maxlength="500"
                    required
                    disabled={adjustmentLoading || lineItemsLoading}
                    aria-describedby="payroll-adjustment-reason-help"
                    bind:value={adjustmentReason}></textarea>
                </div>
              {/if}
            </fieldset>
          </form>
        {/if}
      </section>
      {#if canEditRates || (entry.status === "approved" && period?.status === "APPROVED")}
        <footer class="sticky bottom-0 z-10 mt-5 bg-base-100/95">
          <div class="flex flex-wrap items-center justify-between gap-3">
            {#if canEditRates && hasRateChanges}
              <p class="text-sm text-base-content/70" role="status">
                Save rate changes with a reason before approving.
              </p>
            {/if}
            <div class="ml-auto flex flex-wrap justify-end gap-2">
              {#if canEditRates && hasRateChanges}
                <button
                  type="submit"
                  form="adjust-pay-form"
                  class="btn btn-outline btn-sm gap-1.5"
                  disabled={adjustmentLoading || lineItemsLoading}
                >
                  <SaveIcon class="size-4" aria-hidden="true" />
                  {adjustmentLoading
                    ? "Saving Rates..."
                    : "Save Rate Adjustments"}
                </button>
              {/if}
              {#if canEditRates}
                <button
                  type="button"
                  onclick={handleApprove}
                  disabled={actionLoading ||
                    entryLoading ||
                    lineItemsLoading ||
                    adjustmentLoading ||
                    hasRateChanges ||
                    lineItems.length === 0}
                  class="btn btn-primary btn-sm gap-1.5"
                >
                  <CheckIcon class="size-4" aria-hidden="true" />
                  Approve Employee Pay
                </button>
              {:else if entry.status === "approved" && period?.status === "APPROVED"}
                <button
                  type="button"
                  onclick={handlePay}
                  disabled={actionLoading ||
                    entryLoading ||
                    lineItemsLoading ||
                    lineItems.length === 0}
                  class="btn btn-primary btn-sm gap-1.5"
                >
                  <BanknoteIcon class="size-4" aria-hidden="true" />
                  Record Payment
                </button>
              {/if}
            </div>
          </div>
        </footer>
      {/if}
    {:else if entryLoading}
      <div class="skeleton h-20 w-full" aria-hidden="true"></div>
      <div class="skeleton h-64 w-full" aria-hidden="true"></div>
    {:else if error}
      <p role="status" class="rounded-box border border-base-300 p-4">
        Payroll Entry Details Could Not Load.
      </p>
    {:else}
      <p role="status" class="rounded-box border border-base-300 p-4">
        No Payroll Entry Was Found for This Pay Period.
      </p>
    {/if}
  </Dialog.Content>
</Dialog.Root>

<style>
  @supports (position-area: block-end) {
    .payroll-review-popover {
      inset: auto;
      margin: 0;
      max-width: calc(100vw - 2rem);
      position-area: block-end span-inline-end;
      position-try-fallbacks:
        flip-block,
        flip-inline,
        flip-block flip-inline;
    }
  }

  @supports not (position-area: block-end) {
    .payroll-review-popover {
      position: fixed;
      inset: auto 1rem 1rem auto;
      margin: 0;
      width: min(16rem, calc(100vw - 2rem));
    }
  }

  :global(dialog.modal:modal) {
    overscroll-behavior: contain;
  }

  :global(dialog.modal::backdrop) {
    overflow: hidden;
    overscroll-behavior: contain;
  }
</style>
