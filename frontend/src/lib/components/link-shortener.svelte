<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import * as Field from "$lib/components/ui/field/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import * as Table from "$lib/components/ui/table/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { Input } from "$lib/components/ui/input/index.js";
  import { createFormErrors } from "$lib/forms/validation.svelte.js";
  import FormError from "$lib/components/form-error.svelte";
  import { onMount } from "svelte";
  import { toast } from "svelte-sonner";
    import ResponsiveDialog from "$lib/components/responsive-dialog.svelte";
  import { dialogParts, isMobileDialog } from "$lib/components/responsive-dialog-parts.svelte.js";
  import * as Select from "$lib/components/ui/select/index.js";
  import DateTimePicker from "$lib/components/ui/date-time-picker.svelte";
  import { apiJSON, toPaginatedResult } from "$lib/api/index.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";
  import PlusIcon from "@lucide/svelte/icons/plus";
  import CopyIcon from "@lucide/svelte/icons/copy";
  import ExternalLinkIcon from "@lucide/svelte/icons/external-link";
  import ChartColumnIcon from "@lucide/svelte/icons/chart-column";
  import { Checkbox } from "$lib/components/ui/checkbox/index.js";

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

  const createErrors = createFormErrors();

  async function createLink() {
    createErrors.clearAll();
    if (!createErrors.requireUrl("destination", destination, "Destination URL")) {
      return;
    }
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

  const statusItems = [
    { value: "all", label: "All" },
    { value: "active", label: "Active" },
    { value: "inactive", label: "Inactive" },
    { value: "expired", label: "Expired" },
  ];

  function handleStatusChange(value: string) {
    status = value;
    setLinksPage(1);
  }

  function dayPercentage(count: number) {
    const days = selected?.analytics?.clicks_by_day ?? [];
    const maximum = Math.max(...days.map((day: any) => day.count), 1);
    return Math.max(4, Math.round((count / maximum) * 100));
  }

  onMount(() => void load());
  const Ui = $derived(dialogParts());
</script>

<Card.Root role="region" class="py-0">
  <Card.Header class="flex flex-col gap-4 p-5 pb-4 sm:flex-row sm:items-center sm:justify-between">
    <div>
      <Card.Title>Short links</Card.Title>
      <Card.Description>
        Every redirect is counted with privacy-conscious click telemetry.
      </Card.Description>
    </div>
    <Button type="button" onclick={openCreate}>
      <PlusIcon class="size-4" aria-hidden="true" />
      Create Short Link
    </Button>
  </Card.Header>

  <Card.Content class="flex flex-col gap-3 px-5 pb-4 md:flex-row md:items-end">
    <search class="w-full md:max-w-md">
      <form class="flex gap-2" aria-label="Search short links" onsubmit={handleSearch} novalidate>
        <Field.Field class="flex-1">
          <Field.Label for="short-link-search">Search</Field.Label>
          <Input
            id="short-link-search"
            name="search"
            type="search"
            bind:value={search}
            placeholder="Slug or title"
            autocorrect="off"
            autocapitalize="none"
            spellcheck="false"
          />
        </Field.Field>
        <Button variant="outline" type="submit" class="self-end">
          Search
        </Button>
      </form>
    </search>

    <Field.Field class="w-full md:w-48">
      <Field.Label for="short-link-status">Status</Field.Label>
      <Select.Root
        type="single"
        value={status}
        onValueChange={handleStatusChange}
        items={statusItems}
      >
        <Select.Trigger id="short-link-status" class="w-full">
          <Select.Value />
        </Select.Trigger>
        <Select.Content>
          {#each statusItems as item (item.value)}
            <Select.Item value={item.value} label={item.label}>{item.label}</Select.Item>
          {/each}
        </Select.Content>
      </Select.Root>
    </Field.Field>
  </Card.Content>

  <div class="px-5 pb-5">
    {#if loading}
      <div class="grid gap-3 py-4" aria-label="Loading short links">
        <Skeleton class="h-10 w-full"></Skeleton>
        <Skeleton class="h-10 w-full"></Skeleton>
        <Skeleton class="h-10 w-full"></Skeleton>
      </div>
    {:else}
      <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
      <div
        class="overflow-x-auto rounded-xl border border-border"
        role="region"
        aria-labelledby="short-links-table-caption"
        tabindex="0"
      >
        <Table.Root>
          <Table.Caption id="short-links-table-caption" class="sr-only">
            Generated short links
          </Table.Caption>
          <Table.Header>
            <Table.Row>
              <Table.Head scope="col">Short link</Table.Head>
              <Table.Head scope="col">Destination</Table.Head>
              <Table.Head scope="col">Clicks</Table.Head>
              <Table.Head scope="col">Status</Table.Head>
              <Table.Head scope="col">Created</Table.Head>
              <Table.Head scope="col" class="w-64">Actions</Table.Head>
            </Table.Row>
          </Table.Header>
          <Table.Body>
            {#each links as link (link.id)}
              <Table.Row>
                <Table.Head scope="row" class="max-w-64">
                  <div class="grid gap-1">
                    <span class="font-semibold">{link.title || link.slug}</span>
                    <span class="truncate font-mono text-sm font-normal text-primary">
                      {link.short_url}
                    </span>
                  </div>
                </Table.Head>
                <Table.Cell class="max-w-72 truncate" title={link.destination_url}>
                  {link.destination_url}
                </Table.Cell>
                <Table.Cell>
                  <div class="grid gap-0.5">
                    <span class="font-semibold">{link.click_count ?? 0}</span>
                    <span class="text-sm text-foreground/60">
                      {link.unique_visitors ?? 0} unique
                    </span>
                  </div>
                </Table.Cell>
                <Table.Cell>
                  <Badge variant={link.status === "active"
                      ? "success"
                      : link.status === "inactive"
                        ? "warning"
                        : link.status === "expired"
                          ? "destructive"
                          : "muted"}
                  >
                    {link.status}
                  </Badge>
                </Table.Cell>
                <Table.Cell>{formatDate(link.created_at)}</Table.Cell>
                <Table.Cell>
                  <div class="flex flex-wrap gap-1.5">
                    <Button variant="outline" size="sm"
                      type="button"
                      onclick={() => viewAnalytics(link)}
                      aria-label={`View analytics for ${link.slug}`}
                    >
                      <ChartColumnIcon class="size-4" aria-hidden="true" />
                      Analytics
                    </Button>
                    <Button variant="outline" size="icon-sm"
                      type="button"
                      onclick={() => copyText(link.short_url)}
                      aria-label={`Copy short link ${link.slug}`}
                    >
                      <CopyIcon class="size-4" aria-hidden="true" />
                    </Button>
                    <Button variant="outline" size="icon-sm"
                      href={link.short_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      aria-label={`Open short link ${link.slug}`}
                    >
                      <ExternalLinkIcon class="size-4" aria-hidden="true" />
                    </Button>
                    <Button variant="outline" size="sm"
                      type="button"
                      onclick={() => toggle(link)}
                      disabled={link.status === "expired"}
                    >
                      {link.is_active ? "Deactivate" : "Activate"}
                    </Button>
                  </div>
                </Table.Cell>
              </Table.Row>
            {:else}
              <Table.Row>
                <Table.Cell colspan={6} class="text-center">
                  <DataTableEmptyState
                    title={search ? "No matching short links" : "No short links yet"}
                    description="Create a short link to start tracking clicks, referrers, devices, and browsers."
                    ctaLabel={search ? undefined : "Shorten a Link"}
                    onCta={() => document.getElementById("short-link-destination")?.focus()}
                  />
                </Table.Cell>
              </Table.Row>
            {/each}
          </Table.Body>
        </Table.Root>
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
</Card.Root>

<ResponsiveDialog bind:open={createOpen} class="max-h-[95dvh] max-w-xl! overflow-y-auto" labelledBy="create-short-link-title">
  {#snippet body()}
    <Ui.Header>
      <Ui.Title id="create-short-link-title">Create Short Link</Ui.Title>
      <Ui.Description class="max-[49.999rem]:hidden">
        Create a compact link and collect click telemetry when people use it.
      </Ui.Description>
    </Ui.Header>

    <form id="create-short-link-form" class="grid gap-4" aria-labelledby="create-short-link-title" onsubmit={handleCreateSubmit} novalidate>
      <Field.Field data-invalid={!!createErrors.errors.destination || undefined}>
        <Field.Label for="short-link-destination">Destination URL</Field.Label>
        <Input
          id="short-link-destination"
          name="destination_url"
          type="url"
          bind:value={destination}
          placeholder="https://example.com/campaign"
          required
          autocorrect="off"
          autocapitalize="none"
          spellcheck="false"
          aria-invalid={!!createErrors.errors.destination || undefined}
          oninput={() => createErrors.clearError("destination")}
        />
        <FormError errors={createErrors.errors} field="destination" />
      </Field.Field>

      <div class="grid gap-4 sm:grid-cols-2">
        <Field.Field>
          <Field.Label for="short-link-slug">Custom slug</Field.Label>
          <Input
            id="short-link-slug"
            name="custom_slug"
            bind:value={customSlug}
            placeholder="campaign"
            minlength={3}
            maxlength={32}
            pattern="[A-Za-z0-9_\-]+"
            autocorrect="off"
            autocapitalize="none"
            spellcheck="false"
          />
        </Field.Field>

        <Field.Field>
          <Field.Label for="short-link-title">Title</Field.Label>
          <Input
            id="short-link-title"
            name="title"
            bind:value={title}
            placeholder="Campaign landing"
            maxlength={255}
          />
        </Field.Field>
      </div>

      <div class="grid gap-4 sm:grid-cols-2">
        <Field.Field>
          <Field.Label for="short-link-expiry">Expires at</Field.Label>
          <DateTimePicker
            id="short-link-expiry"
            label="Expires at"
            bind:value={expiresAt}
          />
        </Field.Field>

        <Field.Field>
          <Field.Label for="short-link-password">Password</Field.Label>
          <Input
            id="short-link-password"
            name="password"
            type="password"
            bind:value={password}
            autocomplete="new-password"
            maxlength={128}
          />
        </Field.Field>
      </div>

      <div class="flex items-center gap-3">
        <Checkbox
          id="short-link-preview"
          name="show_preview"
          bind:checked={showPreview}
        />
        <Field.Label for="short-link-preview" class="text-base">
          Show a safety preview before redirecting
        </Field.Label>
      </div>

    </form>
  {/snippet}

  {#snippet footer()}
    <Ui.Footer class="mt-2">
      <Button variant={isMobileDialog() ? "outline" : "ghost"}
        type="button"
        class="max-[49.999rem]:w-full"
        onclick={() => (createOpen = false)}
      >
        Cancel
      </Button>
      <Button type="submit" form="create-short-link-form" disabled={saving} class="max-[49.999rem]:order-first max-[49.999rem]:w-full">
        {saving ? "Creating..." : "Create Short Link"}
      </Button>
    </Ui.Footer>
  {/snippet}
</ResponsiveDialog>

<ResponsiveDialog bind:open={detailsOpen} class="max-h-[95dvh] max-w-4xl! overflow-y-auto" labelledBy="short-link-analytics-title">
  {#snippet body()}
    {#if detailsLoading}
      <Ui.Header>
        <Ui.Title id="short-link-analytics-title">Loading analytics...</Ui.Title>
      </Ui.Header>
      <div class="grid gap-3 py-4">
        <Skeleton class="h-24 w-full"></Skeleton>
        <Skeleton class="h-48 w-full"></Skeleton>
      </div>
    {:else if selected}
      {@const record = selected.record}
      {@const analytics = selected.analytics}
      <Ui.Header>
        <Ui.Title id="short-link-analytics-title">{record.title || record.slug}</Ui.Title>
        <Ui.Description class="break-all">
          {record.short_url} → {record.destination_url}
        </Ui.Description>
      </Ui.Header>

      <div class="grid gap-3 sm:grid-cols-3">
        <div class="rounded-xl border border-border p-4">
          <div class="text-sm text-foreground/60">Total clicks</div>
          <div class="mt-1 text-2xl font-semibold">{analytics.total_clicks}</div>
        </div>
        <div class="rounded-xl border border-border p-4">
          <div class="text-sm text-foreground/60">Unique visitors</div>
          <div class="mt-1 text-2xl font-semibold">{analytics.unique_visitors}</div>
        </div>
        <div class="rounded-xl border border-border p-4">
          <div class="text-sm text-foreground/60">Last click</div>
          <div class="mt-1 text-base font-semibold">{formatDate(analytics.last_clicked_at)}</div>
        </div>
      </div>

      <div class="mt-5 grid gap-5 lg:grid-cols-2">
        <section>
          <h3 class="text-base font-semibold">Clicks by day</h3>
          {#if analytics.clicks_by_day?.length}
            <div class="mt-3 flex h-36 items-end gap-1 rounded-xl border border-border p-3">
              {#each analytics.clicks_by_day as day (day.date)}
                <div class="flex min-w-0 flex-1 flex-col items-center justify-end gap-1" title={`${day.date}: ${day.count} clicks`}>
                  <div
                    class="w-full rounded-t bg-primary"
                    style:height={`${dayPercentage(day.count)}%`}
                  ></div>
                  <span class="text-xs text-foreground/60">{new Date(day.date).getDate()}</span>
                </div>
              {/each}
            </div>
          {:else}
            <p class="mt-2 text-sm text-foreground/60">No clicks recorded yet.</p>
          {/if}
        </section>

        <section>
          <h3 class="text-base font-semibold">Top referrers</h3>
          <ul class="mt-2 grid gap-2">
            {#each analytics.referrers ?? [] as item (item.name)}
              <li class="flex items-center justify-between gap-3 rounded-xl border border-border px-3 py-2">
                <span class="truncate">{item.name}</span>
                <span class="font-semibold">{item.count}</span>
              </li>
            {:else}
              <li class="text-sm text-foreground/60">No referrer data yet.</li>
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
              <li class="text-sm text-foreground/60">No country data yet.</li>
            {/each}
          </ul>
        </section>
      </div>

      <section class="mt-6">
        <h3 class="text-base font-semibold">Recent clicks</h3>
        <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
        <div class="mt-3 overflow-x-auto rounded-xl border border-border" role="region" aria-label="Recent clicks" tabindex="0">
          <Table.Root class="[&_th]:px-2 [&_th]:py-1.5 [&_td]:px-2 [&_td]:py-1.5">
            <Table.Header>
              <Table.Row>
                <Table.Head scope="col">Time</Table.Head>
                <Table.Head scope="col">Referrer</Table.Head>
                <Table.Head scope="col">Browser</Table.Head>
                <Table.Head scope="col">Device</Table.Head>
              </Table.Row>
            </Table.Header>
            <Table.Body>
              {#each analytics.recent_clicks ?? [] as click (click.id)}
                <Table.Row>
                  <Table.Cell>{formatDate(click.clicked_at)}</Table.Cell>
                  <Table.Cell class="max-w-56 truncate">{click.referrer_domain || "direct"}</Table.Cell>
                  <Table.Cell>{click.browser || "unknown"}</Table.Cell>
                  <Table.Cell>{click.device_type || "unknown"}</Table.Cell>
                </Table.Row>
              {:else}
                <Table.Row><Table.Cell colspan={4} class="text-center"><DataTableEmptyState title="No clicks yet" /></Table.Cell></Table.Row>
              {/each}
            </Table.Body>
          </Table.Root>
        </div>
      </section>
    {/if}

    {/snippet}


    {#snippet footer()}

    <Ui.Footer class="mt-6">
      <Button variant="ghost"
        type="button"
        onclick={() => (detailsOpen = false)}
      >
        Close
      </Button>
    </Ui.Footer>
    {/snippet}
</ResponsiveDialog>
