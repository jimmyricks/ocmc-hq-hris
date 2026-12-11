<script lang="ts">
  let {
    label,
    options,
    selected,
    onchange,
    onclear,
    maxInlineSize = "20rem",
  }: {
    label: string;
    options: { value: string; label: string }[];
    selected: string[];
    onchange: (value: string, checked: boolean) => void;
    onclear?: () => void;
    maxInlineSize?: string;
  } = $props();

  const instanceId = $props.id();
  const id = `data-table-filter-${instanceId}`;
  let open = $state(false);
</script>

<button
  type="button"
  class="btn btn-sm btn-soft"
  {...{ popovertarget: id } as any}
  aria-haspopup="dialog"
  aria-controls={id}
  aria-expanded={open}
>
  {label}
  {#if selected.length}
    <div class="badge badge-sm badge-error rounded-full text-white">
      {selected.length}
    </div>
  {/if}
</button>

<div
  {id}
  class="data-table-filter-popover rounded-box border border-base-200 bg-base-100 p-3 shadow-xl"
  style={`--data-table-filter-max-inline-size: ${maxInlineSize}`}
  {...{ popover: "auto" } as any}
  role="dialog"
  aria-label={`Filter by ${label.toLowerCase()}`}
  ontoggle={(event) => {
    open = (event as ToggleEvent).newState === "open";
  }}
>
  <form
    class="filter flex max-w-full flex-wrap content-start gap-1"
    aria-label={`Filter by ${label.toLowerCase()}`}
    onsubmit={(event) => event.preventDefault()}
    onreset={(event) => {
      event.preventDefault();
      if (onclear) {
        onclear();
      } else {
        for (const value of selected) onchange(value, false);
      }
    }}
  >
    {#each options as option (option.value)}
      <input
        class="btn btn-sm btn-soft"
        type="checkbox"
        name={id}
        value={option.value}
        aria-label={option.label}
        checked={selected.includes(option.value)}
        onchange={(event) =>
          onchange(option.value, event.currentTarget.checked)}
      />
    {/each}
    <input
      class="btn btn-square btn-sm btn-soft"
      type="reset"
      value="×"
      aria-label={`Clear ${label.toLowerCase()} filters`}
      disabled={selected.length === 0}
    />
  </form>
</div>

<style>
  .data-table-filter-popover {
    inline-size: fit-content;
    min-inline-size: min(12rem, calc(100vw - 2rem));
    max-inline-size: min(
      var(--data-table-filter-max-inline-size, 20rem),
      calc(100vw - 2rem)
    );
    max-block-size: min(70dvh, 30rem);
    overflow: auto;
  }

  @supports (position-area: block-end) {
    .data-table-filter-popover {
      inset: auto;
      margin: 0;
      position-area: block-end span-inline-end;
      position-try-fallbacks:
        flip-block,
        flip-inline,
        flip-block flip-inline;
    }
  }

  @supports not (position-area: block-end) {
    .data-table-filter-popover {
      position: fixed;
      inset: auto 1rem 1rem;
      margin: 0 auto;
    }
  }
</style>
