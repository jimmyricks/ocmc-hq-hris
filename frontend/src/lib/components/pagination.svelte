<script lang="ts">
  import * as PaginationUI from "$lib/components/ui/pagination/index.js";
  import * as Select from "$lib/components/ui/select/index.js";
  import { Label } from "$lib/components/ui/label/index.js";

  let {
    page = 1,
    pageSize = 25,
    total = 0,
    loading = false,
    onchange,
    onpagesizechange,
    pageSizeOptions = [],
    showSummary = true,
    hideSummaryOnMobile = false,
    size = "sm",
  }: {
    page?: number;
    pageSize?: number;
    total?: number;
    loading?: boolean;
    onchange?: (page: number) => void;
    onpagesizechange?: (pageSize: number) => void;
    pageSizeOptions?: number[];
    showSummary?: boolean;
    hideSummaryOnMobile?: boolean;
    size?: "sm" | "md";
  } = $props();

  const instanceId = $props.id();
  const pageCount = $derived(Math.max(1, Math.ceil(total / pageSize)));
  const currentPage = $derived(Math.min(Math.max(1, page), pageCount));
  const startItem = $derived(
    total === 0 ? 0 : (currentPage - 1) * pageSize + 1,
  );
  const endItem = $derived(Math.min(total, currentPage * pageSize));
  let selectedPage = $state(1);

  $effect(() => {
    selectedPage = currentPage;
  });

  function handlePageChange(nextPage: number) {
    if (loading || nextPage === currentPage) return;
    onchange?.(Math.min(Math.max(1, nextPage), pageCount));
  }
</script>

<div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
  {#if showSummary}
    <p
      class={`text-sm text-muted-foreground ${hideSummaryOnMobile ? "hidden sm:block" : ""}`}
      aria-live="polite"
    >
      {#if total === 0}
        No records
      {:else}
        Showing {startItem}-{endItem} of {total}
      {/if}
    </p>
  {/if}

  <div class="flex flex-wrap items-center gap-3">
    {#if onpagesizechange && pageSizeOptions.length}
      <div class="flex items-center gap-2">
        <Label for="rows-per-page-{instanceId}" class="text-muted-foreground">
          Rows
        </Label>
        <Select.Root
          type="single"
          value={String(pageSize)}
          disabled={loading}
          onValueChange={(v) => onpagesizechange?.(Number(v))}
          items={pageSizeOptions.map((o) => ({ value: String(o), label: String(o) }))}
        >
          <Select.Trigger id="rows-per-page-{instanceId}" class="w-20" size={size === "md" ? "default" : "sm"}>
            <Select.Value />
          </Select.Trigger>
          <Select.Content>
            {#each pageSizeOptions as option (option)}
              <Select.Item value={String(option)} label={String(option)}>{option}</Select.Item>
            {/each}
          </Select.Content>
        </Select.Root>
      </div>
    {/if}

    <div
      class={loading ? "pointer-events-none opacity-60" : ""}
      aria-disabled={loading}
    >
      <PaginationUI.Root
        count={total}
        perPage={pageSize}
        bind:page={selectedPage}
        onPageChange={handlePageChange}
        siblingCount={1}
        class="mx-0 w-auto"
      >
        {#snippet children({ pages, currentPage: activePage })}
          <PaginationUI.Content>
            <PaginationUI.Item>
              <PaginationUI.Previous />
            </PaginationUI.Item>
            {#each pages as item (item.key)}
              <PaginationUI.Item>
                {#if item.type === "ellipsis"}
                  <PaginationUI.Ellipsis />
                {:else}
                  <PaginationUI.Link
                    page={item}
                    isActive={item.value === activePage}
                    size={size === "md" ? "icon" : "icon-sm"}
                  />
                {/if}
              </PaginationUI.Item>
            {/each}
            <PaginationUI.Item>
              <PaginationUI.Next />
            </PaginationUI.Item>
          </PaginationUI.Content>
        {/snippet}
      </PaginationUI.Root>
    </div>
  </div>
</div>
