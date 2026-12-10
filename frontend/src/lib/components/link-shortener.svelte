<script lang="ts">
  import { onMount } from "svelte";
  import { toast } from "$lib/notifications";
  import * as Tabs from "$lib/components/ui/tabs/index.js";
  import DateTimePicker from "$lib/components/ui/date-time-picker.svelte";
  import * as Select from "$lib/components/ui/select/index.js";
  import { apiJSON, toPaginatedResult } from "$lib/api/index.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";

  let destination = $state("");
  let customSlug = $state("");
  let title = $state("");
  let expiresAt = $state("");
  let password = $state("");
  let showPreview = $state(false);
  const appState = useAppState();
  let links = $state<any[]>([]);
  let linksPage = $state(appState.tablePage("short-links"));
  let linksPageSize = $state(20);
  let linksTotal = $state(0);
  let status = $state("all");
  let search = $state("");
  let loading = $state(true);
  let saving = $state(false);
  let selected = $state<any | null>(null);

  const publicBase =
    typeof window !== "undefined" ? window.location.origin : "";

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

  async function createLink() {
    saving = true;
    try {
      const body: any = { destination_url: destination };
      if (customSlug.trim()) body.custom_slug = customSlug.trim();
      if (title.trim()) body.title = title.trim();
      if (expiresAt) body.expires_at = new Date(expiresAt).toISOString();
      if (password) body.password = password;
      body.show_preview = showPreview;

      await apiJSON("/api/utils/links", {
        method: "POST",
        body: JSON.stringify(body),
      });
      toast.success("Short link created");
      destination = "";
      customSlug = "";
      title = "";
      expiresAt = "";
      password = "";
      showPreview = false;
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

  async function view(id: string) {
    try {
      selected = await apiJSON(`/api/utils/links/${id}`);
    } catch (e: any) {
      toast.error(e.message || "Failed to load details");
    }
  }

  function copy(slug: string) {
    const url = `${publicBase}/${slug}`;
    navigator.clipboard
      .writeText(url)
      .then(() => toast.success("Copied to clipboard"));
  }

  onMount(load);
</script>

<Tabs.Content value="links">
  <div class="grid gap-6 lg:grid-cols-2">
    <section class="card bg-base-100 shadow-sm">
      <header class="flex flex-col gap-2 p-5 pb-4">
        <h3 class="card-title text-base font-semibold">Create Short Link</h3>
      </header>
      <div class="px-5 pb-5">
        <div class="flex min-w-0 flex-col gap-4">
          <div class="fieldset min-w-0">
            <label class="label font-semibold text-base-content" for="dest"
              >Destination URL</label
            >
            <input
              id="dest"
              type="url"
              class="input border-base-300 w-full input-sm"
              bind:value={destination}
              placeholder="https://example.com"
            />
          </div>
          <div class="fieldset min-w-0">
            <label class="label font-semibold text-base-content" for="slug"
              >Custom Slug (Optional)</label
            >
            <input
              id="slug"
              class="input border-base-300 w-full input-sm"
              bind:value={customSlug}
              placeholder="my-link"
            />
          </div>
          <div class="fieldset min-w-0">
            <label class="label font-semibold text-base-content" for="title"
              >Title (optional)</label
            >
            <input
              id="title"
              class="input border-base-300 w-full input-sm"
              bind:value={title}
              placeholder="My link"
            />
          </div>
          <div class="fieldset min-w-0">
            <label
              class="label font-semibold text-base-content"
              for="expires-date">Expires At (Optional)</label
            >
            <DateTimePicker
              id="expires"
              label="Expires At"
              defaultTime="23:59"
              value={expiresAt}
              onValueChange={(value) => (expiresAt = value)}
            />
          </div>
          <div class="fieldset min-w-0">
            <label
              class="label font-semibold text-base-content"
              for="password">Password (optional)</label
            >
            <input
              id="password"
              type="password"
              class="input border-base-300 w-full input-sm"
              bind:value={password}
            />
          </div>
          <div class="fieldset min-w-0 flex items-center gap-2">
            <input
              type="checkbox"
              class="checkbox checkbox-primary"
              id="preview"
              bind:checked={showPreview}
            />
            <label class="label font-semibold text-base-content mb-0" for="preview"
              >Show Preview Interstitial</label
            >
          </div>
        </div>
        <button
          type="button"
          class="btn btn-primary btn-sm mt-4"
          onclick={createLink}
          disabled={saving || !destination}
        >
          {saving ? "Creating..." : "Create"}
        </button>
      </div>
    </section>

    <section class="card bg-base-100 shadow-sm">
      <header class="flex flex-col gap-2 p-5 pb-4">
        <h3 class="card-title text-base font-semibold">Your Short Links</h3>
      </header>
      <div class="px-5 pb-5">
        <div class="flex gap-2 mb-4">
          <Select.Root
            type="single"
            bind:value={status}
            onValueChange={() => setLinksPage(1)}
          >
            <Select.Trigger size="sm" class="w-auto">
              {status === "all"
                ? "All"
                : status === "active"
                  ? "Active"
                  : status === "inactive"
                    ? "Inactive"
                    : "Expired"}
            </Select.Trigger>
            <Select.Content>
              <Select.Item value="all" label="All">All</Select.Item>
              <Select.Item value="active" label="Active">Active</Select.Item>
              <Select.Item value="inactive" label="Inactive">
                Inactive
              </Select.Item>
              <Select.Item value="expired" label="Expired">Expired</Select.Item>
            </Select.Content>
          </Select.Root>
          <input
            placeholder="Search slug or title"
            class="input border-base-300 w-full input-sm"
            bind:value={search}
            onchange={() => setLinksPage(1)}
          />
        </div>

        {#if loading}
          <p class="text-base-content/60">Loading...</p>
        {:else}
          <table class="table table-zebra">
            <thead>
              <tr>
                <th>Slug</th>
                <th>Title</th>
                <th>Clicks</th>
                <th>Status</th>
                <th class="w-[160px]">Actions</th>
              </tr>
            </thead>
            <tbody>
              {#each links as link (link.id)}
                <tr>
                  <td>{link.slug}</td>
                  <td>{link.title || "—"}</td>
                  <td>{link.click_count}</td>
                  <td>
                    {#if link.is_active}
                      <div class="badge badge-soft badge-success">Active</div>
                    {:else}
                      <div class="badge badge-soft badge-secondary">
                        Inactive
                      </div>
                    {/if}
                  </td>
                  <td>
                    <div class="flex gap-1">
                      <button
                        type="button"
                        onclick={() => copy(link.slug)}
                        class="btn btn-outline border-base-300 btn-sm"
                        >Copy</button
                      >
                      <button
                        type="button"
                        onclick={() => toggle(link)}
                        class="btn btn-outline border-base-300 btn-sm"
                      >
                        {link.is_active ? "Disable" : "Enable"}
                      </button>
                      <button
                        type="button"
                        onclick={() => view(link.id)}
                        class="btn btn-outline border-base-300 btn-sm"
                        >Details</button
                      >
                    </div>
                  </td>
                </tr>
              {:else}
                <tr>
                  <td colspan={5} class="text-center">
                    <DataTableEmptyState
                      title={search || status !== "all"
                        ? "No matching short links"
                        : "No short links yet"}
                      description={search || status !== "all"
                        ? "Try changing your search or status filter."
                        : "Short links you create will appear here."}
                    />
                  </td>
                </tr>
              {/each}
            </tbody>
          </table>
          {#if linksTotal > 0}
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
          {/if}
        {/if}
      </div>
    </section>
  </div>

  {#if selected}
    <section class="card bg-base-100 shadow-sm mt-6">
      <header class="flex flex-col gap-2 p-5 pb-4">
        <h3 class="card-title text-base font-semibold">Link Analytics</h3>
      </header>
      <div class="px-5 pb-5">
        <p>Total clicks: {selected.data.analytics.total_clicks}</p>
        <p class="text-base-content/60 text-sm mt-1">
          {selected.data.record.destination_url}
        </p>
      </div>
    </section>
  {/if}
</Tabs.Content>
