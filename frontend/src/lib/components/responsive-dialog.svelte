<script lang="ts">
  import type { Snippet } from "svelte";
  import * as AlertDialog from "$lib/components/ui/alert-dialog/index.js";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import * as Drawer from "$lib/components/ui/drawer/index.js";
  import { isMobileDialog } from "$lib/components/responsive-dialog-parts.svelte.js";

  let {
    open = $bindable(false),
    class: className,
    labelledBy,
    alert = false,
    body,
    footer,
  }: {
    open?: boolean;
    class?: string;
    labelledBy?: string;
    alert?: boolean;
    body: Snippet;
    footer?: Snippet;
  } = $props();
</script>

{#if isMobileDialog()}
  <Drawer.Root bind:open direction="bottom">
    <Drawer.Content class="max-h-[90dvh] gap-0 p-0 [&>div:first-child]:!hidden">
      <div class="flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto p-4 pb-10 [mask-image:linear-gradient(to_bottom,black_calc(100%_-_2rem),transparent)]">
        {@render body()}
      </div>
      {@render footer?.()}
    </Drawer.Content>
  </Drawer.Root>
{:else if alert}
  <AlertDialog.Root bind:open>
    <AlertDialog.Content size="sm" class={className} aria-labelledby={labelledBy}>
      {@render body()}
      {@render footer?.()}
    </AlertDialog.Content>
  </AlertDialog.Root>
{:else}
  <Dialog.Root bind:open>
    <Dialog.Content class={className} aria-labelledby={labelledBy}>
      {@render body()}
      {@render footer?.()}
    </Dialog.Content>
  </Dialog.Root>
{/if}
