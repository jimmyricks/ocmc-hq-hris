<script lang="ts">
  import { getContext, type Snippet } from "svelte";
  import type { HTMLAttributes } from "svelte/elements";
  import { cn } from "$lib/utils.js";
  import { TABS_CONTEXT, type TabsContext } from "./context.js";
  let {
    value,
    children,
    class: className,
    keepMounted = false,
    ...rest
  }: HTMLAttributes<HTMLElement> & {
    value: string;
    children?: Snippet;
    class?: string;
    keepMounted?: boolean;
  } = $props();
  const tabs = getContext<TabsContext>(TABS_CONTEXT);
</script>

{#if keepMounted || tabs.value === value}
  <div
    role="tabpanel"
    hidden={keepMounted && tabs.value !== value}
    class={cn("mt-4 outline-none", className)}
    {...rest}
  >
    {@render children?.()}
  </div>
{/if}
