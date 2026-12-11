<script lang="ts">
  import { onMount } from "svelte";
  import { toast } from "$lib/notifications";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import NativeSelect from "$lib/components/ui/select/native-select.svelte";
  import { apiJSON, toPaginatedResult } from "$lib/api/index.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";
  import PlusIcon from "@lucide/svelte/icons/plus";
  import CopyIcon from "@lucide/svelte/icons/copy";
  import ExternalLinkIcon from "@lucide/svelte/icons/external-link";
  import ChartColumnIcon from "@lucide/svelte/icons/chart-column";

  const appState = useAppState();

  let links = $state<any[]>([]);
  let linksPage = $state(appState.tablePage("short-links"));
  let linksPageSize = $state(20);
  let linksTotal = $state(0);
  let status = $state("all");
  let search = $state("");
  let loading = $state(true);

  let createOpen = $state(false);
  let saving = $state(false);
  let destination = $state("");
  let customSlug = $state("");
  let title = $state("");
  let expiresAt = $state("");
  let password = $state("");
  let showPreview = $state(false);

  let detailsOpen = $state(false);
  let detailsLoading = $state(false);
  let selected = $state<any | null>(null);

  async function load(targetPage = linksPage) {
    loading = true;
    try {
      const params = new URLSearchParams({
        status,
        page: String(targetPage),
        page_size: String(linksPageSize),
      });
      if (search.trim()) params.set("search", search.trim());
      const res = await apiJSON(`/api/utils/links?${params}`);
      const result = toPaginatedResult<any>(res, targetPage, linksPageSize, [
        "data",
        "items",
      ]);
      if (!result.items.length && result.total > 0 && targetPage > 1) {
        return load(Math.ceil(result.total / linksPageSize));
      }
      links = result.items;
      linksTotal = result.total;
      linksPage = result.page;
      appState.rememberTablePage("short-links", linksPage);
    } catch (e: any) {
      toast.error(e.message || "Failed to load links");
    } finally {
      loading = false;
    }
  }

  function setLinksPage(targetPage: number) {
    linksPage = targetPage;
    appState.rememberTablePage("short-links", targetPage);
    void load(targetPage);
  }

  function resetCreateForm() {
    destination = "";
    customSlug = "";
    title = "";
    expiresAt = "";
    password = "";
    showPreview = false;
  }

  function openCreate() {
    resetCreateForm();
    createOpen = true;
  }

  function handleCreateSubmit(event: SubmitEvent) {
    event.preventDefault();
    void createLink();
  }

  async function createLink() {
    saving = true;
    try {
      const body: any = {
        destination_url: destination.trim(),
        show_preview: showPreview,
      };
      if (customSlug.trim()) body.custom_slug = customSlug.trim();
      if (title.trim()) body.title = title.trim();
      if (expiresAt) body.expires_at = new Date(expiresAt).toISOString();
      if (password) body.password = password;

      await apiJSON("/api/utils/links", {
        method: "POST",
        body: JSON.stringify(body),
      });
      toast.success("Short link created");
      createOpen = false;
      resetCreateForm();
      setLinksPage(1);
    } catch (e: any) {
      toast.error(e.message || "Failed to create link");
    } finally {
      saving = false;
    }
  }

  async function toggle(link: any) {
    try {
      await apiJSON(`/api/utils/links/${link.id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_active: !link.is_active }),
      });
      toast.success(link.is_active ? "Link deactivated" : "Link activated");
      await load(linksPage);
    } catch (e: any) {
      toast.error(e.message || "Failed to update link");
    }
  }

  async function viewAnalytics(link: any) {
    detailsOpen = true;
    detailsLoading = true;
    selected = null;
    try {
      const res = await apiJSON(`/api/utils/links/${link.id}`);
      selected = res.data;
    } catch (e: any) {
      toast.error(e.message || "Failed to load analytics");
      detailsOpen = false;
    } finally {
      detailsLoading = false;
    }
  }

  function copyText(text: string) {
    if (!navigator.clipboard?.writeText) {
      toast.error("Clipboard access is unavailable");
      return;
    }
    navigator.clipboard.writeText(text).then(() => {
      toast.success("Copied to clipboard");
    }).catch(() => {
      toast.error("Unable to copy to clipboard");
    });
  }

  function formatDate(value: string | null | undefined) {
    if (!value) return "—";
    return new Date(value).toLocaleString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "numeric",
      minute: "2-digit",
    });
  }

  function handleSearch(event: SubmitEvent) {
    event.preventDefault();
    setLinksPage(1);
  }

  function handleStatusChange(event: Event) {
    status = (event.currentTarget as HTMLSelectElement).value;
    setLinksPage(1);
  }

  function dayPercentage(count: number) {
    const days = selected?.analytics?.clicks_by_day ?? [];
    const maximum = Math.max(...days.map((day: any) => day.count), 1);
    return Math.max(4, Math.round((count / maximum) * 100));
  }

  onMount(() => void load());
</script>

<section class="card bg-base-100 shadow-sm">
  <header class="flex flex-col gap-4 p-5 pb-4 sm:flex-row sm:items-center sm:justify-between">
    <div>
      <h2 class="card-title text-lg font-semibold">Short links</h2>
      <p class="mt-1 text-sm text-base-content/65">
        Every redirect is counted with privacy-conscious click telemetry.
      </p>
    </div>
    <button type="button" class="btn btn-primary btn-md gap-2" onclick={openCreate}>
      <PlusIcon class="size-4" aria-hidden="true" />
      Create Short Link
    </button>
  </header>

  <div class="flex flex-col gap-3 px-5 pb-4 md:flex-row md:items-end">
    <search class="w-full md:max-w-md">
      <form class="flex gap-2" aria-label="Search short links" onsubmit={handleSearch}>
        <fieldset class="fieldset min-w-0 flex-1">
          <label class="label" for="short-link-search">Search</label>
          <input
            id="short-link-search"
            name="search"
            type="search"
            class="input input-md border-base-300 w-full"
            bind:value={search}
            placeholder="Slug or title"
            autocorrect="off"
            autocapitalize="none"
            spellcheck="false"
          />
        </fieldset>
        <button type="submit" class="btn btn-outline border-base-300 btn-md self-end">
          Search
        </button>
      </form>
    </search>

    <fieldset class="fieldset w-full md:w-48">
      <label class="label" for="short-link-status">Status</label>
      <NativeSelect
        id="short-link-status"
        size="md"
        value={status}
        onchange={handleStatusChange}
      >
        <option value="all">All</option>
        <option value="active">Active</option>
        <option value="inactive">Inactive</option>
        <option value="expired">Expired</option>
      </NativeSelect>
    </fieldset>
  </div>

  <div class="px-5 pb-5">
    {#if loading}
      <div class="grid gap-3 py-4" aria-label="Loading short links">
        <div class="skeleton h-10 w-full"></div>
        <div class="skeleton h-10 w-full"></div>
        <div class="skeleton h-10 w-full"></div>
      </div>
    {:else}
      <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
      <div
        class="overflow-x-auto rounded-box border border-base-300"
        role="region"
        aria-labelledby="short-links-table-caption"
        tabindex="0"
      >
        <table class="table">
          <caption id="short-links-table-caption" class="sr-only">
            Generated short links
          </caption>
          <thead>
            <tr>
              <th scope="col">Short link</th>
              <th scope="col">Destination</th>
              <th scope="col">Clicks</th>
              <th scope="col">Status</th>
              <th scope="col">Created</th>
              <th scope="col" class="w-64">Actions</th>
            </tr>
          </thead>
          <tbody>
            {#each links as link (link.id)}
              <tr>
                <th scope="row" class="max-w-64">
                  <div class="grid gap-1">
                    <span class="font-semibold">{link.title || link.slug}</span>
                    <span class="truncate font-mono text-sm font-normal text-primary">
                      {link.short_url}
                    </span>
                  </div>
                </th>
                <td class="max-w-72 truncate" title={link.destination_url}>
                  {link.destination_url}
                </td>
                <td>
                  <div class="grid gap-0.5">
                    <span class="font-semibold">{link.click_count ?? 0}</span>
                    <span class="text-sm text-base-content/60">
                      {link.unique_visitors ?? 0} unique
                    </span>
                  </div>
                </td>
                <td>
                  <span
                    class="badge badge-soft"
                    class:badge-success={link.status === "active"}
                    class:badge-warning={link.status === "inactive"}
                    class:badge-error={link.status === "expired"}
                  >
                    {link.status}
                  </span>
                </td>
                <td>{formatDate(link.created_at)}</td>
                <td>
                  <div class="flex flex-wrap gap-1.5">
                    <button
                      type="button"
                      class="btn btn-outline border-base-300 btn-sm gap-1.5"
                      onclick={() => viewAnalytics(link)}
                      aria-label={`View analytics for ${link.slug}`}
                    >
                      <ChartColumnIcon class="size-4" aria-hidden="true" />
                      Analytics
                    </button>
                    <button
                      type="button"
                      class="btn btn-outline border-base-300 btn-sm btn-square"
                      onclick={() => copyText(link.short_url)}
                      aria-label={`Copy short link ${link.slug}`}
                    >
                      <CopyIcon class="size-4" aria-hidden="true" />
                    </button>
                    <a
                      class="btn btn-outline border-base-300 btn-sm btn-square"
                      href={link.short_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      aria-label={`Open short link ${link.slug}`}
                    >
                      <ExternalLinkIcon class="size-4" aria-hidden="true" />
                    </a>
                    <button
                      type="button"
                      class="btn btn-outline border-base-300 btn-sm"
                      onclick={() => toggle(link)}
                      disabled={link.status === "expired"}
                    >
                      {link.is_active ? "Deactivate" : "Activate"}
                    </button>
                  </div>
                </td>
              </tr>
            {:else}
              <tr>
                <td colspan={6} class="text-center">
                  <DataTableEmptyState
                    title={search ? "No matching short links" : "No short links yet"}
                    description="Create a short link to start tracking clicks, referrers, devices, and browsers."
                  />
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
      {#if linksTotal > 0}
        <div class="mt-4">
          <Pagination
            page={linksPage}
            pageSize={linksPageSize}
            total={linksTotal}
            {loading}
            pageSizeOptions={[10, 20, 50, 100]}
            onchange={setLinksPage}
            onpagesizechange={(size) => {
              linksPageSize = size;
              setLinksPage(1);
            }}
          />
        </div>
      {/if}
    {/if}
  </div>
</section>

<Dialog.Root bind:open={createOpen}>
  <Dialog.Content class="max-h-[95vh] max-w-xl! overflow-y-auto" aria-labelledby="create-short-link-title">
    <Dialog.Header>
      <Dialog.Title id="create-short-link-title">Create Short Link</Dialog.Title>
      <Dialog.Description>
        Create a compact link and collect click telemetry when people use it.
      </Dialog.Description>
    </Dialog.Header>

    <form class="grid gap-4" aria-labelledby="create-short-link-title" onsubmit={handleCreateSubmit}>
      <fieldset class="fieldset">
        <label class="label" for="short-link-destination">Destination URL</label>
        <input
          id="short-link-destination"
          name="destination_url"
          type="url"
          class="input input-md border-base-300 w-full"
          bind:value={destination}
          placeholder="https://example.com/campaign"
          required
          autocorrect="off"
          autocapitalize="none"
          spellcheck="false"
        />
      </fieldset>

      <div class="grid gap-4 sm:grid-cols-2">
        <fieldset class="fieldset">
          <label class="label" for="short-link-slug">Custom slug</label>
          <input
            id="short-link-slug"
            name="custom_slug"
            class="input input-md border-base-300 w-full"
            bind:value={customSlug}
            placeholder="campaign"
            minlength="3"
            maxlength="32"
            pattern="[A-Za-z0-9_\-]+"
            autocorrect="off"
            autocapitalize="none"
            spellcheck="false"
          />
        </fieldset>

        <fieldset class="fieldset">
          <label class="label" for="short-link-title">Title</label>
          <input
            id="short-link-title"
            name="title"
            class="input input-md border-base-300 w-full"
            bind:value={title}
            placeholder="Campaign landing"
            maxlength="255"
          />
        </fieldset>
      </div>

      <div class="grid gap-4 sm:grid-cols-2">
        <fieldset class="fieldset">
          <label class="label" for="short-link-expiry">Expires at</label>
          <input
            id="short-link-expiry"
            name="expires_at"
            type="datetime-local"
            class="input input-md border-base-300 w-full"
            bind:value={expiresAt}
          />
        </fieldset>

        <fieldset class="fieldset">
          <label class="label" for="short-link-password">Password</label>
          <input
            id="short-link-password"
            name="password"
            type="password"
            class="input input-md border-base-300 w-full"
            bind:value={password}
            autocomplete="new-password"
            maxlength="128"
          />
        </fieldset>
      </div>

      <div class="flex items-center gap-3">
        <input
          id="short-link-preview"
          name="show_preview"
          type="checkbox"
          class="checkbox"
          bind:checked={showPreview}
        />
        <label for="short-link-preview" class="text-base">
          Show a safety preview before redirecting
        </label>
      </div>

      <Dialog.Footer class="mt-2">
        <button
          type="button"
          class="btn btn-outline border-base-300 btn-md"
          onclick={() => (createOpen = false)}
        >
          Cancel
        </button>
        <button type="submit" class="btn btn-primary btn-md" disabled={saving}>
          {saving ? "Creating..." : "Create Short Link"}
        </button>
      </Dialog.Footer>
    </form>
  </Dialog.Content>
</Dialog.Root>

<Dialog.Root bind:open={detailsOpen}>
  <Dialog.Content class="max-h-[95vh] max-w-4xl! overflow-y-auto" aria-labelledby="short-link-analytics-title">
    {#if detailsLoading}
      <Dialog.Header>
        <Dialog.Title id="short-link-analytics-title">Loading analytics...</Dialog.Title>
      </Dialog.Header>
      <div class="grid gap-3 py-4">
        <div class="skeleton h-24 w-full"></div>
        <div class="skeleton h-48 w-full"></div>
      </div>
    {:else if selected}
      {@const record = selected.record}
      {@const analytics = selected.analytics}
      <Dialog.Header>
        <Dialog.Title id="short-link-analytics-title">{record.title || record.slug}</Dialog.Title>
        <Dialog.Description class="break-all">
          {record.short_url} → {record.destination_url}
        </Dialog.Description>
      </Dialog.Header>

      <div class="grid gap-3 sm:grid-cols-3">
        <div class="rounded-box border border-base-300 p-4">
          <div class="text-sm text-base-content/60">Total clicks</div>
          <div class="mt-1 text-2xl font-semibold">{analytics.total_clicks}</div>
        </div>
        <div class="rounded-box border border-base-300 p-4">
          <div class="text-sm text-base-content/60">Unique visitors</div>
          <div class="mt-1 text-2xl font-semibold">{analytics.unique_visitors}</div>
        </div>
        <div class="rounded-box border border-base-300 p-4">
          <div class="text-sm text-base-content/60">Last click</div>
          <div class="mt-1 text-base font-semibold">{formatDate(analytics.last_clicked_at)}</div>
        </div>
      </div>

      <div class="mt-5 grid gap-5 lg:grid-cols-2">
        <section>
          <h3 class="text-base font-semibold">Clicks by day</h3>
          {#if analytics.clicks_by_day?.length}
            <div class="mt-3 flex h-36 items-end gap-1 rounded-box border border-base-300 p-3">
              {#each analytics.clicks_by_day as day (day.date)}
                <div class="flex min-w-0 flex-1 flex-col items-center justify-end gap-1" title={`${day.date}: ${day.count} clicks`}>
                  <div
                    class="w-full rounded-t bg-primary"
                    style:height={`${dayPercentage(day.count)}%`}
                  ></div>
                  <span class="text-xs text-base-content/60">{new Date(day.date).getDate()}</span>
                </div>
              {/each}
            </div>
          {:else}
            <p class="mt-2 text-sm text-base-content/60">No clicks recorded yet.</p>
          {/if}
        </section>

        <section>
          <h3 class="text-base font-semibold">Top referrers</h3>
          <ul class="mt-2 grid gap-2">
            {#each analytics.referrers ?? [] as item (item.name)}
              <li class="flex items-center justify-between gap-3 rounded-box border border-base-300 px-3 py-2">
                <span class="truncate">{item.name}</span>
                <span class="font-semibold">{item.count}</span>
              </li>
            {:else}
              <li class="text-sm text-base-content/60">No referrer data yet.</li>
            {/each}
          </ul>
        </section>
      </div>

      <div class="mt-5 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <section>
          <h3 class="text-base font-semibold">Devices</h3>
          <ul class="mt-2 grid gap-1.5">
            {#each analytics.devices ?? [] as item (item.name)}
              <li class="flex justify-between gap-2 text-sm"><span>{item.name}</span><strong>{item.count}</strong></li>
            {/each}
          </ul>
        </section>
        <section>
          <h3 class="text-base font-semibold">Browsers</h3>
          <ul class="mt-2 grid gap-1.5">
            {#each analytics.browsers ?? [] as item (item.name)}
              <li class="flex justify-between gap-2 text-sm"><span>{item.name}</span><strong>{item.count}</strong></li>
            {/each}
          </ul>
        </section>
        <section>
          <h3 class="text-base font-semibold">Systems</h3>
          <ul class="mt-2 grid gap-1.5">
            {#each analytics.operating_systems ?? [] as item (item.name)}
              <li class="flex justify-between gap-2 text-sm"><span>{item.name}</span><strong>{item.count}</strong></li>
            {/each}
          </ul>
        </section>
        <section>
          <h3 class="text-base font-semibold">Countries</h3>
          <ul class="mt-2 grid gap-1.5">
            {#each analytics.countries ?? [] as item (item.name)}
              <li class="flex justify-between gap-2 text-sm"><span>{item.name}</span><strong>{item.count}</strong></li>
            {:else}
              <li class="text-sm text-base-content/60">No country data yet.</li>
            {/each}
          </ul>
        </section>
      </div>

      <section class="mt-6">
        <h3 class="text-base font-semibold">Recent clicks</h3>
        <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
        <div class="mt-3 overflow-x-auto rounded-box border border-base-300" role="region" aria-label="Recent clicks" tabindex="0">
          <table class="table table-sm">
            <thead>
              <tr>
                <th scope="col">Time</th>
                <th scope="col">Referrer</th>
                <th scope="col">Browser</th>
                <th scope="col">Device</th>
              </tr>
            </thead>
            <tbody>
              {#each analytics.recent_clicks ?? [] as click (click.id)}
                <tr>
                  <td>{formatDate(click.clicked_at)}</td>
                  <td class="max-w-56 truncate">{click.referrer_domain || "direct"}</td>
                  <td>{click.browser || "unknown"}</td>
                  <td>{click.device_type || "unknown"}</td>
                </tr>
              {:else}
                <tr><td colspan={4} class="text-center text-base-content/60">No clicks yet.</td></tr>
              {/each}
            </tbody>
          </table>
        </div>
      </section>
    {/if}

    <Dialog.Footer class="mt-6">
      <button
        type="button"
        class="btn btn-outline border-base-300 btn-md"
        onclick={() => (detailsOpen = false)}
      >
        Close
      </button>
    </Dialog.Footer>
  </Dialog.Content>
</Dialog.Root>
