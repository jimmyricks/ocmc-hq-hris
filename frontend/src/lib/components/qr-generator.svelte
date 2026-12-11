<script lang="ts">
  import { onDestroy, onMount } from "svelte";
  import { toast } from "$lib/notifications";
  import DOMPurify from "dompurify";
  import { apiFetch, apiJSON, toPaginatedResult } from "$lib/api/index.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";
  import DownloadIcon from "@lucide/svelte/icons/download";

  const DEFAULT_URL = "https://www.oneearthfestival.org.uk/";
  const appState = useAppState();

  let sourceType = $state("url");
  let sourceValue = $state(DEFAULT_URL);
  let shortLinkId = $state("");
  let ecLevel = $state("M");
  let size = $state(1080);
  let previewFormat = $state("svg");
  let fgColor = $state("#000000");
  let bgColor = $state("#ffffff");

  let previewDataUrl = $state<string | null>(null);
  let previewLoading = $state(false);
  let previewError = $state("");
  let previewTimer: ReturnType<typeof setTimeout> | undefined;
  let previewRequestId = 0;
  let savedRecordId = $state<string | null>(null);

  let history = $state<any[]>([]);
  let historyPage = $state(appState.tablePage("qr-history"));
  let historyPageSize = $state(20);
  let historyTotal = $state(0);
  let shortLinks = $state<any[]>([]);
  let loading = $state(true);
  let saving = $state(false);
  let downloading = $state("");

  function sanitizeSvg(svg: string) {
    return DOMPurify.sanitize(svg, { USE_PROFILES: { svg: true } });
  }

  function toDataUrl(contentType: string, body: string) {
    const bytes = new TextEncoder().encode(body);
    let binary = "";
    for (let index = 0; index < bytes.length; index += 0x8000) {
      binary += String.fromCharCode(...bytes.subarray(index, index + 0x8000));
    }
    return `data:${contentType};base64,${btoa(binary)}`;
  }

  function buildPayload(format = previewFormat) {
    const payload: any = {
      source_type: sourceType,
      error_correction_level: ecLevel,
      size: Number(size) || 1080,
      format,
      fg_color: fgColor,
      bg_color: bgColor,
    };
    if (sourceType === "short_link") {
      if (!shortLinkId) return null;
      payload.short_link_id = shortLinkId;
    } else {
      if (!sourceValue.trim()) return null;
      payload.source_value = sourceValue.trim();
    }
    return payload;
  }

  async function updatePreview() {
    const requestId = ++previewRequestId;
    const payload = buildPayload();
    if (!payload) {
      previewDataUrl = null;
      previewError = sourceType === "short_link" ? "Select a short link to preview." : "Enter content to preview.";
      previewLoading = false;
      return;
    }

    previewLoading = true;
    previewError = "";
    try {
      const res = await apiJSON("/api/utils/qr/preview", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      if (requestId !== previewRequestId) return;
      const raw = res.data.data_url as string;
      if (payload.format === "svg") {
        const svg = atob(raw.split(",")[1]);
        previewDataUrl = toDataUrl("image/svg+xml", sanitizeSvg(svg));
      } else {
        previewDataUrl = raw;
      }
    } catch (e: any) {
      if (requestId === previewRequestId) {
        previewDataUrl = null;
        previewError = e.message || "Unable to render this QR code.";
      }
    } finally {
      if (requestId === previewRequestId) previewLoading = false;
    }
  }

  $effect(() => {
    sourceType;
    sourceValue;
    shortLinkId;
    ecLevel;
    size;
    previewFormat;
    fgColor;
    bgColor;
    clearTimeout(previewTimer);
    previewTimer = setTimeout(() => void updatePreview(), 300);
    return () => clearTimeout(previewTimer);
  });

  async function loadHistory(targetPage = historyPage) {
    loading = true;
    try {
      const qrRes = await apiJSON(
        `/api/utils/qr?page=${targetPage}&page_size=${historyPageSize}`,
      );
      const result = toPaginatedResult<any>(qrRes, targetPage, historyPageSize, [
        "data",
        "items",
      ]);
      if (!result.items.length && result.total > 0 && targetPage > 1) {
        return loadHistory(Math.ceil(result.total / historyPageSize));
      }
      history = result.items;
      historyTotal = result.total;
      historyPage = result.page;
      appState.rememberTablePage("qr-history", historyPage);
    } catch (e: any) {
      toast.error(e.message || "Failed to load QR codes");
    } finally {
      loading = false;
    }
  }

  async function loadShortLinks() {
    try {
      const res = await apiJSON("/api/utils/links?status=active&page=1&page_size=100");
      shortLinks = res.data?.data ?? [];
      if (!shortLinkId && shortLinks.length) shortLinkId = shortLinks[0].id;
    } catch {
      shortLinks = [];
    }
  }

  function setHistoryPage(targetPage: number) {
    historyPage = targetPage;
    appState.rememberTablePage("qr-history", targetPage);
    void loadHistory(targetPage);
  }

  function handleSave(event: SubmitEvent) {
    event.preventDefault();
    void saveQr();
  }

  async function saveQr() {
    const payload = buildPayload();
    if (!payload) {
      toast.error(sourceType === "short_link" ? "Select a short link first" : "Enter QR content first");
      return;
    }
    saving = true;
    try {
      const res = await apiJSON("/api/utils/qr/generate", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      savedRecordId = res.data.record.id;
      toast.success("QR code saved");
      await loadHistory(1);
    } catch (e: any) {
      toast.error(e.message || "Failed to save QR code");
    } finally {
      saving = false;
    }
  }

  function dataUrlToBlob(dataUrl: string) {
    const [header, body] = dataUrl.split(",");
    const mime = header.match(/data:([^;]+)/)?.[1] ?? "application/octet-stream";
    const binary = atob(body);
    const bytes = new Uint8Array(binary.length);
    for (let index = 0; index < binary.length; index += 1) {
      bytes[index] = binary.charCodeAt(index);
    }
    return new Blob([bytes], { type: mime });
  }

  function saveBlob(blob: Blob, filename: string) {
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = filename;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  async function downloadCurrent(format: "jpg" | "png" | "svg") {
    const payload = buildPayload(format);
    if (!payload) {
      toast.error("Enter valid QR content first");
      return;
    }
    downloading = format;
    try {
      const res = await apiJSON("/api/utils/qr/preview", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      saveBlob(dataUrlToBlob(res.data.data_url), `qr-code-${size}px.${format}`);
    } catch (e: any) {
      toast.error(e.message || "Download failed");
    } finally {
      downloading = "";
    }
  }

  async function downloadRecord(item: any, format: string) {
    try {
      const res = await apiFetch(`/api/utils/qr/${item.id}/download?format=${format}`);
      if (!res.ok) throw new Error(res.status === 410 ? "This QR code has expired" : "Download failed");
      saveBlob(await res.blob(), `qr-${item.id}.${format}`);
    } catch (e: any) {
      toast.error(e.message || "Download failed");
    }
  }

  function loadIntoForm(item: any) {
    savedRecordId = item.id;
    sourceType = item.source_type;
    sourceValue = item.source_value;
    shortLinkId = item.short_link_id || shortLinkId;
    ecLevel = item.error_correction_level;
    size = item.size;
    previewFormat = item.format === "png" ? "png" : "svg";
    fgColor = item.fg_color;
    bgColor = item.bg_color;
  }

  function formatDate(value: string | null | undefined) {
    if (!value) return "—";
    return new Date(value).toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  }

  onMount(() => {
    void loadHistory();
    void loadShortLinks();
  });

  onDestroy(() => clearTimeout(previewTimer));
</script>

<section class="card bg-base-100 shadow-sm">
  <div class="grid lg:grid-cols-2 lg:divide-x lg:divide-base-300">
    <div class="p-5">
      <header>
        <h2 class="text-lg font-semibold">QR details</h2>
        <p class="mt-1 text-sm text-base-content/65">
          The preview updates as you edit. Saving keeps a record for seven days.
        </p>
      </header>

      <form class="mt-5 grid gap-4" onsubmit={handleSave}>
        <fieldset class="fieldset">
          <label class="label" for="qr-source-type">Source type</label>
          <select
            id="qr-source-type"
            name="source_type"
            class="select select-md border-base-300 w-full"
            bind:value={sourceType}
          >
            <option value="url">URL</option>
            <option value="text">Text</option>
            <option value="short_link">Short link</option>
          </select>
        </fieldset>

        {#if sourceType === "short_link"}
          <fieldset class="fieldset">
            <label class="label" for="qr-short-link">Short link</label>
            <select
              id="qr-short-link"
              name="short_link_id"
              class="select select-md border-base-300 w-full"
              bind:value={shortLinkId}
              required
            >
              {#each shortLinks as link (link.id)}
                <option value={link.id}>{link.slug} — {link.title || link.destination_url}</option>
              {/each}
            </select>
          </fieldset>
        {:else if sourceType === "text"}
          <fieldset class="fieldset">
            <label class="label" for="qr-text">Text</label>
            <textarea
              id="qr-text"
              name="source_value"
              class="textarea textarea-md border-base-300 min-h-28 w-full"
              bind:value={sourceValue}
              maxlength="4096"
              required
            ></textarea>
          </fieldset>
        {:else}
          <fieldset class="fieldset">
            <label class="label" for="qr-url">URL</label>
            <input
              id="qr-url"
              name="source_value"
              type="url"
              class="input input-md border-base-300 w-full"
              bind:value={sourceValue}
              placeholder="https://example.com"
              required
              autocorrect="off"
              autocapitalize="none"
              spellcheck="false"
            />
          </fieldset>
        {/if}

        <div class="grid gap-4 sm:grid-cols-2">
          <fieldset class="fieldset">
            <label class="label" for="qr-size">Size in pixels</label>
            <input
              id="qr-size"
              name="size"
              type="number"
              class="input input-md border-base-300 w-full"
              bind:value={size}
              min="50"
              max="4096"
              step="1"
              required
            />
          </fieldset>

          <fieldset class="fieldset">
            <label class="label" for="qr-error-correction">Error correction</label>
            <select
              id="qr-error-correction"
              name="error_correction_level"
              class="select select-md border-base-300 w-full"
              bind:value={ecLevel}
              aria-label="Error correction"
            >
              <option value="L">L — Low</option>
              <option value="M">M — Medium</option>
              <option value="Q">Q — Quartile</option>
              <option value="H">H — High</option>
            </select>
          </fieldset>
        </div>

        <div class="grid gap-4 sm:grid-cols-2">
          <fieldset class="fieldset">
            <label class="label" for="qr-foreground">Foreground</label>
            <input
              id="qr-foreground"
              name="fg_color"
              type="color"
              class="h-12 w-full rounded-lg border border-base-300 bg-base-100 p-1"
              bind:value={fgColor}
            />
          </fieldset>

          <fieldset class="fieldset">
            <label class="label" for="qr-background">Background</label>
            <input
              id="qr-background"
              name="bg_color"
              type="color"
              class="h-12 w-full rounded-lg border border-base-300 bg-base-100 p-1"
              bind:value={bgColor}
            />
          </fieldset>
        </div>

        <button type="submit" class="btn btn-primary btn-md w-full" disabled={saving}>
          {saving ? "Saving..." : "Save QR Code"}
        </button>
      </form>
    </div>

    <div class="border-t border-base-300 p-5 lg:border-t-0">
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 class="text-lg font-semibold">Preview</h2>
          <p class="mt-1 text-sm text-base-content/65">
            {size} × {size}px
          </p>
        </div>
        <div class="flex items-center gap-4" role="radiogroup" aria-label="Preview format">
          <label class="flex items-center gap-2 text-base" for="preview-svg">
            <input
              id="preview-svg"
              type="radio"
              name="preview_format"
              class="radio radio-sm"
              value="svg"
              bind:group={previewFormat}
            />
            SVG
          </label>
          <label class="flex items-center gap-2 text-base" for="preview-png">
            <input
              id="preview-png"
              type="radio"
              name="preview_format"
              class="radio radio-sm"
              value="png"
              bind:group={previewFormat}
            />
            PNG
          </label>
        </div>
      </div>

      <div class="mt-5 grid justify-items-center gap-5">
        <div class="grid aspect-square w-full max-w-96 place-items-center rounded-box border border-base-300 bg-base-200/40 p-4">
          {#if previewDataUrl}
            <img
              src={previewDataUrl}
              alt="QR code preview"
              class="h-full w-full rounded-md object-contain shadow-sm"
              class:opacity-50={previewLoading}
            />
          {:else if previewLoading}
            <div class="skeleton size-full"></div>
          {:else}
            <p class="max-w-64 text-center text-sm text-base-content/60">
              {previewError || "QR preview will appear here"}
            </p>
          {/if}
        </div>

        {#if previewError && previewDataUrl}
          <p class="text-sm text-error">{previewError}</p>
        {/if}

        <div class="grid w-full max-w-96 grid-cols-3 gap-2">
          <button
            type="button"
            class="btn btn-outline border-base-300 btn-md gap-1.5"
            onclick={() => downloadCurrent("jpg")}
            disabled={!previewDataUrl || Boolean(downloading)}
          >
            <DownloadIcon class="size-4" aria-hidden="true" />
            {downloading === "jpg" ? "..." : "JPG"}
          </button>
          <button
            type="button"
            class="btn btn-outline border-base-300 btn-md gap-1.5"
            onclick={() => downloadCurrent("png")}
            disabled={!previewDataUrl || Boolean(downloading)}
          >
            <DownloadIcon class="size-4" aria-hidden="true" />
            {downloading === "png" ? "..." : "PNG"}
          </button>
          <button
            type="button"
            class="btn btn-outline border-base-300 btn-md gap-1.5"
            onclick={() => downloadCurrent("svg")}
            disabled={!previewDataUrl || Boolean(downloading)}
          >
            <DownloadIcon class="size-4" aria-hidden="true" />
            {downloading === "svg" ? "..." : "SVG"}
          </button>
        </div>
      </div>
    </div>
  </div>
</section>

<section class="card bg-base-100 shadow-sm">
  <header class="p-5 pb-4">
    <h2 class="text-lg font-semibold">Generated QR codes</h2>
    <p class="mt-1 text-sm text-base-content/65">
      Records expire seven days after they are generated.
    </p>
  </header>

  <div class="px-5 pb-5">
    {#if loading}
      <div class="grid gap-3 py-4" aria-label="Loading QR codes">
        <div class="skeleton h-10 w-full"></div>
        <div class="skeleton h-10 w-full"></div>
        <div class="skeleton h-10 w-full"></div>
      </div>
    {:else}
      <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
      <div
        class="overflow-x-auto rounded-box border border-base-300"
        role="region"
        aria-labelledby="qr-history-table-caption"
        tabindex="0"
      >
        <table class="table">
          <caption id="qr-history-table-caption" class="sr-only">
            Generated QR codes
          </caption>
          <thead>
            <tr>
              <th scope="col">Source</th>
              <th scope="col">Type</th>
              <th scope="col">Size</th>
              <th scope="col">Created</th>
              <th scope="col">Expires</th>
              <th scope="col">Status</th>
              <th scope="col" class="w-52">Actions</th>
            </tr>
          </thead>
          <tbody>
            {#each history as item (item.id)}
              <tr>
                <th scope="row" class="max-w-80 truncate font-medium" title={item.source_value}>
                  {item.source_value}
                </th>
                <td>{item.source_type.replace("_", " ")}</td>
                <td>{item.size}px</td>
                <td>{formatDate(item.created_at)}</td>
                <td>{formatDate(item.expires_at)}</td>
                <td>
                  <span class="badge badge-soft" class:badge-success={!item.is_expired} class:badge-error={item.is_expired}>
                    {item.is_expired ? "expired" : "active"}
                  </span>
                </td>
                <td>
                  <div class="flex flex-wrap gap-1.5">
                    <button
                      type="button"
                      class="btn btn-outline border-base-300 btn-sm"
                      onclick={() => loadIntoForm(item)}
                    >
                      View
                    </button>
                    <button
                      type="button"
                      class="btn btn-outline border-base-300 btn-sm"
                      onclick={() => downloadRecord(item, item.format)}
                      disabled={item.is_expired}
                    >
                      Download
                    </button>
                  </div>
                </td>
              </tr>
            {:else}
              <tr>
                <td colspan={7} class="text-center">
                  <DataTableEmptyState
                    title="No QR codes yet"
                    description="Saved QR codes will appear here with their seven-day expiry."
                  />
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
      {#if historyTotal > 0}
        <div class="mt-4">
          <Pagination
            page={historyPage}
            pageSize={historyPageSize}
            total={historyTotal}
            {loading}
            pageSizeOptions={[10, 20, 50, 100]}
            onchange={setHistoryPage}
            onpagesizechange={(size) => {
              historyPageSize = size;
              setHistoryPage(1);
            }}
          />
        </div>
      {/if}
    {/if}
  </div>
</section>
