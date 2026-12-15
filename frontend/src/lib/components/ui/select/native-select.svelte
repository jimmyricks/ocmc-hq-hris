<script lang="ts">
  import type { Snippet } from "svelte";
  import type { HTMLSelectAttributes } from "svelte/elements";
  import { cn } from "$lib/utils.js";

  let {
    children,
    value = $bindable(""),
    size = "sm",
    class: className,
    ...rest
  }: Omit<HTMLSelectAttributes, "class" | "value" | "size"> & {
    children?: Snippet;
    value?: string | null;
    size?: "xs" | "sm" | "md" | "lg" | "xl";
    class?: string;
  } = $props();

  const sizeClasses: Record<string, string> = {
    xs: "h-6 rounded-md px-1.5 text-xs",
    sm: "h-7 rounded-md px-2 text-sm",
    md: "h-8 px-2.5",
    lg: "h-9 px-3",
    xl: "h-10 px-3 text-base",
  };
</script>

<select
  bind:value
  class={cn("w-full min-w-0 rounded-lg border border-input bg-transparent py-1 text-sm transition-colors outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 disabled:cursor-not-allowed disabled:opacity-50 dark:bg-input/30", sizeClasses[size], className)}
  {...rest}
>
  {@render children?.()}
</select>
