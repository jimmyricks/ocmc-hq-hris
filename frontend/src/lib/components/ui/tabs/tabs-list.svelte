<script lang="ts">
  import { getContext, type Snippet } from "svelte";
  import type { HTMLAttributes } from "svelte/elements";
  import { cn } from "$lib/utils.js";
  import { TABS_CONTEXT, type TabsContext } from "./context.js";
  let {
    children,
    size = "sm",
    onkeydown,
    class: className,
    ...rest
  }: HTMLAttributes<HTMLElement> & {
    children?: Snippet;
    size?: "xs" | "sm" | "md" | "lg" | "xl";
    class?: string;
  } = $props();

  const sizeClasses: Record<string, string> = {
    xs: "tabs-xs",
    sm: "tabs-sm",
    md: "tabs-md",
    lg: "tabs-lg",
    xl: "tabs-xl",
  };

  const tabs = getContext<TabsContext>(TABS_CONTEXT);

  function handleKeydown(
    event: KeyboardEvent & { currentTarget: EventTarget & HTMLElement },
  ) {
    onkeydown?.(event);
    if (event.defaultPrevented) return;

    const tabList = event.currentTarget as HTMLElement;
    const triggers = Array.from(
      tabList.querySelectorAll<HTMLButtonElement>(
        'button[role="tab"]:not(:disabled)',
      ),
    );
    if (!triggers.length) return;

    const current = event.target instanceof Element
      ? event.target.closest<HTMLButtonElement>('button[role="tab"]')
      : null;
    const currentIndex = current ? triggers.indexOf(current) : -1;
    let nextIndex: number;

    if (event.key === "Home") {
      nextIndex = 0;
    } else if (event.key === "End") {
      nextIndex = triggers.length - 1;
    } else if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
      const direction = event.key === "ArrowRight" ? 1 : -1;
      nextIndex =
        (currentIndex + direction + triggers.length) % triggers.length;
    } else {
      return;
    }

    event.preventDefault();
    const next = triggers[nextIndex];
    next.focus();
    const value = next.dataset.value;
    if (value !== undefined) tabs.setValue(value);
  }
</script>

<div
  role="tablist"
  class={cn(
    "tabs tabs-box border border-base-300",
    sizeClasses[size],
    className,
  )}
  {...rest}
  onkeydown={handleKeydown}
>
  {@render children?.()}
</div>
