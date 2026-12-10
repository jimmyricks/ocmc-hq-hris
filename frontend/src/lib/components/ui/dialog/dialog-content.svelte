<script lang="ts">
  import { getContext, tick, type Snippet } from "svelte";
  import type { HTMLDialogAttributes } from "svelte/elements";
  import TriangleAlertIcon from "@lucide/svelte/icons/triangle-alert";
  import { cn } from "$lib/utils.js";
  import { clearDialogError, dialogError } from "$lib/notifications.js";
  import { DIALOG_CONTEXT, type DialogContext } from "./context.js";

  let {
    children,
    class: className,
    position = "middle",
    resetScrollOnOpen = false,
    ...rest
  }: Omit<HTMLDialogAttributes, "class" | "open"> & {
    children?: Snippet;
    class?: string;
    position?: "middle" | "top" | "bottom" | "start" | "end";
    resetScrollOnOpen?: boolean;
  } = $props();
  const dialogState = getContext<DialogContext>(DIALOG_CONTEXT);
  let element: HTMLDialogElement;
  let wasOpen = false;

  $effect(() => {
    if (!element) return;
    const open = dialogState.open;
    if (open && !element.open) element.showModal();
    if (!open && element.open) element.close();
    if (open && !wasOpen && resetScrollOnOpen) {
      element.scrollTop = 0;
      if (element.firstElementChild instanceof HTMLElement) {
        element.firstElementChild.scrollTop = 0;
      }
    }
    if (wasOpen && !open) clearDialogError();
    wasOpen = open;
  });

  let errorBanner = $state<HTMLDivElement>();
  const reduceMotion =
    typeof matchMedia !== "undefined" &&
    matchMedia("(prefers-reduced-motion: reduce)").matches;
  $effect(() => {
    if (!$dialogError) return;
    void tick().then(() =>
      errorBanner?.scrollIntoView({
        block: "nearest",
        behavior: reduceMotion ? "auto" : "smooth",
      }),
    );
  });
</script>

<dialog
  bind:this={element}
  class={cn("modal", `modal-${position}`)}
  {...{ closedby: "any" } as any}
  onclose={() => dialogState.setOpen(false)}
  onclick={(event) => {
    if (event.target === element) dialogState.setOpen(false);
  }}
  {...rest}
>
  <div
    class={cn(
      "modal-box relative max-w-lg border border-base-300 bg-base-100 p-5 text-base-content shadow-xl",
      className,
    )}
  >
    {@render children?.()}
    {#if $dialogError}
      <div
        bind:this={errorBanner}
        class="alert alert-soft mt-4 border border-error/30"
        role="alert"
      >
        <TriangleAlertIcon class="size-4 shrink-0 text-error" aria-hidden="true" />
        <span class="text-sm">{$dialogError}</span>
      </div>
    {/if}
  </div>
</dialog>

<style>
  :global(dialog:modal) {
    overscroll-behavior: contain;
  }

  :global(dialog::backdrop) {
    overflow: hidden;
    overscroll-behavior: contain;
  }
</style>
