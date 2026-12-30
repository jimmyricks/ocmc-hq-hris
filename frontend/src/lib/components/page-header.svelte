<script lang="ts">
  import type { Snippet } from "svelte";

  let {
    title,
    subtitle,
    above,
    icon,
    titleExtras,
    children,
  }: {
    title: string | Snippet;
    subtitle?: string;
    above?: Snippet;
    icon?: Snippet;
    titleExtras?: Snippet;
    children?: Snippet;
  } = $props();
</script>

<header class="flex items-start justify-between gap-3">
  <div class="min-w-0 flex-1">
    {#if above}
      <div class="mb-1">{@render above()}</div>
    {/if}
    <div class="flex min-w-0 items-start gap-2.5">
      {#if icon}
        {@render icon()}
      {/if}
      <h1 class="line-clamp-2 min-w-0 flex-1 break-words text-2xl font-bold tracking-tight">
        {#if typeof title === "string"}
          {title}
        {:else}
          {@render title()}
        {/if}
      </h1>
      {#if titleExtras}
        {@render titleExtras()}
      {/if}
    </div>
    {#if subtitle}
      <p class="mt-1 max-w-2xl text-sm text-foreground/60">{subtitle}</p>
    {/if}
  </div>
  {#if children}
    <div class="flex shrink-0 flex-wrap items-center justify-end gap-2">{@render children()}</div>
  {/if}
</header>
