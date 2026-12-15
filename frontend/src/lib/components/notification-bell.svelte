<script lang="ts">
  import { goto } from "$app/navigation";
  import { onMount } from "svelte";
  import {
    getNotificationTarget,
    listMyNotifications,
    markNotificationsRead,
    markNotificationsUnread,
    type NotificationInboxItem,
  } from "$lib/api/notifications";
  import { startNotificationRealtime } from "$lib/notifications-realtime";
  import { dispatchEntityInvalidation } from "$lib/entity-sync.js";
  import { timeAgo } from "$lib/task-manager/utils.js";
  import * as DropdownMenu from "$lib/components/ui/dropdown-menu/index.js";
  import * as Popover from "$lib/components/ui/popover/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import * as Item from "$lib/components/ui/item/index.js";
  import BellIcon from "$lib/components/icons/hero/bell.svelte";
  import XMarkIcon from "$lib/components/icons/hero/x-mark.svelte";
  import EllipsisIcon from "@lucide/svelte/icons/ellipsis";

  const PAGE_SIZE = 7;
  const FALLBACK_REFRESH_MS = 30_000;

  let items = $state<NotificationInboxItem[]>([]);
  let unreadCount = $state(0);
  let nextCursor = $state<string | null>(null);
  let loading = $state(true);
  let loadingMore = $state(false);
  let error = $state("");
  let open = $state(false);
  let announcement = $state("");
  let streamInterrupted = $state(false);
  let refreshPromise: Promise<void> | null = null;
  let refreshTimer: ReturnType<typeof setTimeout> | undefined;
  let hydrated = false;
  let manuallyUnread = new Set<string>();

  const unreadLabel = $derived(
    unreadCount > 99 ? "99+" : String(unreadCount),
  );

  function notificationIso(value: string): string {
    return /z|[+-]\d{2}:?\d{2}$/i.test(value) ? value : `${value}Z`;
  }

  function absoluteTime(value: string): string {
    return new Date(notificationIso(value)).toLocaleString([], {
      dateStyle: "medium",
      timeStyle: "short",
    });
  }

  function mergeItems(rows: NotificationInboxItem[], append: boolean) {
    if (!append) return rows;
    const seen = new Set(items.map((item) => item.id));
    return [...items, ...rows.filter((row) => !seen.has(row.id))];
  }

  async function markDisplayedRead() {
    if (!open) return;
    const ids = items
      .filter((item) => !item.is_read && !manuallyUnread.has(item.id))
      .map((item) => item.id)
      .slice(0, 100);
    if (!ids.length) return;
    const idSet = new Set(ids);
    items = items.map((item) =>
      idSet.has(item.id) ? { ...item, is_read: true } : item,
    );
    try {
      const result = await markNotificationsRead(ids);
      unreadCount = result.unread_count;
    } catch {
      await refreshInbox();
    }
  }

  async function refreshInbox() {
    if (refreshPromise) return refreshPromise;
    refreshPromise = (async () => {
      try {
        const previousIds = new Set(items.map((item) => item.id));
        const result = await listMyNotifications({ limit: PAGE_SIZE });
        items = result.items;
        nextCursor = result.next_cursor ?? null;
        unreadCount = result.unread_count;
        error = "";
        if (hydrated) {
          const incoming = result.items.filter(
            (item) => !previousIds.has(item.id) && !item.is_read,
          );
          if (incoming.length) announcement = incoming[0].message || "New notification";
        }
        hydrated = true;
        await markDisplayedRead();
      } catch (err: any) {
        error = err?.message || "Notifications could not be loaded.";
      } finally {
        loading = false;
        loadingMore = false;
      }
    })().finally(() => {
      refreshPromise = null;
    });
    return refreshPromise;
  }

  function scheduleRefresh() {
    streamInterrupted = false;
    clearTimeout(refreshTimer);
    refreshTimer = setTimeout(() => void refreshInbox(), 150);
  }

  async function loadMore() {
    if (!nextCursor || loadingMore) return;
    loadingMore = true;
    try {
      const result = await listMyNotifications({
        cursor: nextCursor,
        limit: PAGE_SIZE,
      });
      items = mergeItems(result.items, true);
      nextCursor = result.next_cursor ?? null;
      unreadCount = result.unread_count;
      await markDisplayedRead();
    } catch (err: any) {
      error = err?.message || "More notifications could not be loaded.";
    } finally {
      loadingMore = false;
    }
  }

  async function toggleUnread(item: NotificationInboxItem) {
    const makeUnread = item.is_read;
    if (makeUnread) manuallyUnread.add(item.id);
    else manuallyUnread.delete(item.id);
    items = items.map((row) =>
      row.id === item.id ? { ...row, is_read: !makeUnread } : row,
    );
    unreadCount = Math.max(0, unreadCount + (makeUnread ? 1 : -1));
    try {
      const result = makeUnread
        ? await markNotificationsUnread([item.id])
        : await markNotificationsRead([item.id]);
      unreadCount = result.unread_count;
    } catch (err: any) {
      error = err?.message || "The notification status could not be changed.";
      await refreshInbox();
    }
  }

  async function openTarget(item: NotificationInboxItem) {
    error = "";
    try {
      const target = await getNotificationTarget(item.id);
      closeNotifications();
      await goto(target.path);
    } catch {
      error = "The linked record is unavailable.";
    }
  }

  function closeNotifications() {
    open = false;
  }

  function handleOpenChange(nextOpen: boolean) {
    manuallyUnread = new Set();
    if (!nextOpen) return;
    void refreshInbox().then(() => markDisplayedRead());
    requestAnimationFrame(() =>
      document
        .querySelector<HTMLElement>("[data-notification-panel] [data-notification-item]")
        ?.focus(),
    );
  }

  onMount(() => {
    const stopRealtime = startNotificationRealtime({
      onInvalidate: (entity) => {
        scheduleRefresh();
        dispatchEntityInvalidation(entity);
      },
      onInterrupted: () => {
        streamInterrupted = true;
      },
    });
    const fallbackTimer = setInterval(() => {
      if (streamInterrupted) void refreshInbox();
    }, FALLBACK_REFRESH_MS);
    void refreshInbox();
    return () => {
      stopRealtime();
      clearInterval(fallbackTimer);
      clearTimeout(refreshTimer);
    };
  });
</script>

<div class="notification-bell">
  <Popover.Root bind:open onOpenChange={handleOpenChange}>
    <Popover.Trigger>
      {#snippet child({ props })}
        <Button
          {...props}
          type="button"
          variant="ghost"
          size="icon-sm"
          class="relative"
          aria-label={unreadCount
            ? `Notifications, ${unreadCount} unread`
            : "Notifications"}
        >
          <BellIcon aria-hidden="true" />
          {#if unreadCount}
            <span
              class="absolute -top-1.5 -right-1.5 grid min-h-5 min-w-5 place-items-center rounded-full bg-destructive px-1 text-xs font-semibold leading-none text-destructive-foreground"
              aria-hidden="true"
            >
              {unreadLabel}
            </span>
          {/if}
        </Button>
      {/snippet}
    </Popover.Trigger>

    <Popover.Content
      align="end"
      sideOffset={8}
      class="w-[min(24rem,calc(100vw-1rem))] max-w-[calc(100vw-1rem)] p-0"
      aria-label="Notifications"
      data-notification-panel
    >


    <div class="flex items-center justify-between gap-3 border-b border-border px-4 py-3">
      <div>
        <h2 class="text-base font-semibold">Notifications</h2>
        {#if streamInterrupted}
          <p class="text-sm text-warning">Reconnecting for live updates</p>
        {/if}
      </div>
      <Button variant="ghost" size="icon-sm"
        type="button"
        aria-label="Close notifications"
        onclick={closeNotifications}
      >
        <XMarkIcon class="size-4" aria-hidden="true" />
      </Button>
    </div>

    {#if error}
      <p class="px-4 py-3 text-sm text-destructive" role="alert">{error}</p>
    {/if}

    <div class="max-h-[min(62dvh,30rem)] overflow-y-auto">
      {#if loading}
        <p class="px-4 py-8 text-center text-sm text-foreground/70">Loading notifications…</p>
      {:else if !items.length}
        <p class="px-4 py-8 text-center text-sm text-foreground/70">You have no notifications.</p>
      {:else}
        <ul class="divide-y divide-border">
          {#each items as item (item.id)}
            <li class={["flex gap-2", !item.is_read && "bg-primary/5"]}>
              <Item.Root size="sm" class="min-w-0 flex-1 rounded-none px-2 py-2 text-left hover:bg-foreground/5">
                {#snippet child({ props })}
                  <button
                    type="button"
                    data-notification-item
                    {...props}
                    onclick={() => openTarget(item)}
                  >
                    <Item.Media class="self-start pt-1">
                      <span
                        class={[
                          "size-2.5 shrink-0 rounded-full",
                          item.is_read ? "bg-transparent" : "bg-primary ring-2 ring-primary/25",
                        ]}
                        aria-hidden="true"
                      ></span>
                    </Item.Media>
                    <Item.Content class="min-w-0">
                      {#if !item.is_read}<span class="sr-only">Unread notification: </span>{/if}
                      <span class="line-clamp-3 break-words text-sm leading-5">{item.message || "Notification"}</span>
                      <Item.Description>
                        <time
                          datetime={notificationIso(item.created_at)}
                          title={absoluteTime(item.created_at)}
                        >
                          {timeAgo(notificationIso(item.created_at))}
                        </time>
                      </Item.Description>
                    </Item.Content>
                  </button>
                {/snippet}
              </Item.Root>
              <DropdownMenu.Root>
                <DropdownMenu.Trigger>
                  {#snippet child({ props })}
                    <Button
                      {...props}
                      variant="ghost"
                      size="icon-sm"
                      class="self-center"
                      aria-label="Notification actions"
                    >
                      <EllipsisIcon aria-hidden="true" />
                    </Button>
                  {/snippet}
                </DropdownMenu.Trigger>
                <DropdownMenu.Content align="end" class="w-36">
                  <DropdownMenu.Item onclick={() => toggleUnread(item)}>
                    {item.is_read ? "Mark unread" : "Mark read"}
                  </DropdownMenu.Item>
                </DropdownMenu.Content>
              </DropdownMenu.Root>
            </li>
          {/each}
        </ul>
      {/if}
    </div>

    {#if items.length}
      <div class="border-t border-border p-2">
        <Button variant="ghost" size="sm"
          type="button"
          class="w-full"
          disabled
          title="Pagination is not enabled yet"
        >
          Read more
        </Button>
      </div>
    {/if}
    </Popover.Content>
  </Popover.Root>
  <div class="sr-only" aria-live="polite" aria-atomic="true">{announcement}</div>
</div>


