<script lang="ts">
  let {
    message = "Checking your access...",
    progress,
  }: { message?: string; progress?: number } = $props();
</script>

<div
  class="grid min-h-dvh place-items-center bg-muted px-5 text-foreground"
  role="status"
  aria-live="polite"
  aria-busy="true"
>
  <div class="w-full max-w-sm text-center">
    <div
      class="mx-auto mb-6 grid size-14 place-items-center rounded-2xl bg-primary text-xl font-black tracking-tight text-primary-foreground shadow-lg shadow-primary/20"
      aria-hidden="true"
    >
      OC
    </div>
    <h1 class="text-xl font-semibold tracking-tight">
      Preparing OC HQ
    </h1>
    <p class="mt-2 text-sm leading-6 text-foreground/60">{message}</p>
    <div class="mx-auto mt-7 h-1 w-40 overflow-hidden rounded-full bg-muted">
      {#if progress !== undefined}
        <div
          class="h-full rounded-full bg-primary transition-[width] duration-300 ease-out"
          style:width="{Math.min(100, Math.max(0, progress * 100))}%"
        ></div>
      {:else}
        <div class="h-full w-2/5 animate-pulse rounded-full bg-primary"></div>
      {/if}
    </div>
  </div>
</div>
