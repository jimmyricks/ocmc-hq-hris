<script lang="ts">
  import logo from "$lib/assets/OCMClogo.png";
  import { cn } from "$lib/utils.js";

  let {
    workspaceLabel = "Operations",
    class: className = "",
  }: {
    workspaceLabel?: string;
    class?: string;
  } = $props();
</script>

<a
  href="/dashboard"
  class={cn(
    "flex h-11 min-w-0 items-center gap-2 rounded-full px-1.5 py-1 text-left text-sm transition-colors hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring",
    className,
  )}
  aria-label={`OCMC HQ, ${workspaceLabel}`}
>
  <div class="flex aspect-square size-8 shrink-0 items-center justify-center">
    <img src={logo} alt="" class="max-h-full max-w-full object-contain" />
  </div>
  <div class="grid min-w-0 text-start text-sm leading-tight">
    <span class="truncate font-medium">OCMC HQ</span>
    <span class="truncate text-muted-foreground">{workspaceLabel}</span>
  </div>
</a>
