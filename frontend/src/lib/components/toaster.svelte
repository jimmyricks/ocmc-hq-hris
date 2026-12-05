<script lang="ts">
  import { tick } from "svelte";
  import { fly } from "svelte/transition";
  import { dismiss, notices } from "$lib/notifications";
  import CheckIcon from "@lucide/svelte/icons/check";
  import TriangleAlertIcon from "@lucide/svelte/icons/triangle-alert";
  import XIcon from "@lucide/svelte/icons/x";

  const TOAST_MS = 4200;
  const reduceMotion =
    typeof matchMedia !== "undefined" &&
    matchMedia("(prefers-reduced-motion: reduce)").matches;
  const supportsAriaNotify =
    typeof Element !== "undefined" && "ariaNotify" in Element.prototype;

  let region: HTMLDivElement;
  let modalOpen = $state(false);
  let returnFocus: HTMLElement | null = null;
  const shown = new Set<number>();

  $effect(() => {
    const sync = () =>
      (modalOpen = document.querySelector("dialog:modal") !== null);
    sync();
    const observer = new MutationObserver(sync);
    observer.observe(document.body, {
      subtree: true,
      attributes: true,
      attributeFilter: ["open"],
    });
    const remember = (event: FocusEvent) => {
      if (event.target instanceof HTMLElement && !region.contains(event.target))
        returnFocus = event.target;
    };
    document.addEventListener("focusin", remember);
    return () => {
      observer.disconnect();
      document.removeEventListener("focusin", remember);
    };
  });

  $effect(() => {
    void $notices;
    if (!region) return;
    if (region.matches(":popover-open")) region.hidePopover();
    if (modalOpen) return;
    region.showPopover();
    for (const notice of $notices) {
      if (shown.has(notice.id)) continue;
      shown.add(notice.id);
      if (supportsAriaNotify)
        (
          region as HTMLDivElement & { ariaNotify(message: string): void }
        ).ariaNotify(notice.message);
      scheduleDismiss(notice.id);
    }
  });

  function scheduleDismiss(id: number) {
    const expire = () =>
      region.contains(document.activeElement)
        ? setTimeout(expire, TOAST_MS)
        : dismiss(id);
    setTimeout(expire, TOAST_MS);
  }

  async function dismissNotice(id: number) {
    const buttons = [...region.querySelectorAll("button")];
    const index = buttons.indexOf(document.activeElement as HTMLButtonElement);
    dismiss(id);
    if (index === -1) return;
    await tick();
    const remaining = region.querySelectorAll("button");
    if (remaining.length)
      remaining[Math.min(index, remaining.length - 1)].focus();
    else returnFocus?.focus();
  }
</script>

<div
  bind:this={region}
  popover="manual"
  class="fixed top-auto bottom-5 left-auto right-5 m-0 flex w-[min(390px,calc(100vw-2rem))] flex-col gap-2 overflow-visible border-0 bg-transparent p-0"
  role="region"
  aria-label="Notifications"
  aria-live={supportsAriaNotify ? "off" : "polite"}
  aria-relevant="additions"
>
  {#each $notices as notice (notice.id)}
    <div
      class="alert alert-soft flex items-center gap-3 border border-base-300 bg-base-100 text-base-content shadow-xl {notice.kind === 'success' ? 'border-success/30' : 'border-error/30'}"
      role={notice.kind === "error" ? "alert" : "status"}
      in:fly={{ y: reduceMotion ? 0 : 8, duration: reduceMotion ? 0 : 150 }}
    >
      <span
        class="grid size-6 shrink-0 place-items-center rounded-full bg-base-content/5 {notice.kind === 'success' ? 'text-success' : 'text-error'}"
        aria-hidden="true"
      >
        {#if notice.kind === "success"}
          <CheckIcon size={16} />
        {:else}
          <TriangleAlertIcon size={16} />
        {/if}
      </span>
      <span class="min-w-0 flex-1 text-sm">{notice.message}</span>
      <button
        type="button"
        aria-label="Dismiss Notification"
        onclick={() => dismissNotice(notice.id)}
        class="btn btn-ghost btn-sm btn-square"
      >
        <XIcon size={16} aria-hidden="true" />
      </button>
    </div>
  {/each}
</div>
