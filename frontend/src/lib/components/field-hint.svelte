<script lang="ts">
  import type { Snippet } from "svelte";
  import InfoIcon from "@lucide/svelte/icons/info";
  import * as Popover from "$lib/components/ui/popover/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { cn } from "$lib/utils.js";

  let { label, class: className, children }: { label: string; class?: string; children: Snippet } = $props();
</script>

<Popover.Root>
  <Popover.Trigger>
    {#snippet child({ props })}
      <Button
        {...props}
        type="button"
        variant="ghost"
        size="icon-xs"
        class={cn("rounded-full text-muted-foreground", className)}
        aria-label={`About ${label}`}
      >
        <InfoIcon />
      </Button>
    {/snippet}
  </Popover.Trigger>
  <Popover.Content align="start" class="w-72 text-sm leading-normal text-muted-foreground">
    {@render children()}
  </Popover.Content>
</Popover.Root>
