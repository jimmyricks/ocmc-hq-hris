<script lang="ts">
  import { onMount } from "svelte";
  import { toast } from "$lib/notifications";
  import DOMPurify from "dompurify";
  import * as Tabs from "$lib/components/ui/tabs/index.js";
  import * as Select from "$lib/components/ui/select/index.js";
  import { apiFetch, apiJSON, toPaginatedResult } from "$lib/api/index.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";

  let sourceType = $state("url");
  let sourceValue = $state("");
  let shortLinkId = $state("");
  let ecLevel = $state("M");
  let size = $state(256);
  let format = $state("svg");
  let fgColor = $state("#000000");
  let bgColor = $state("#ffffff");

  let dataUrl = $state<string | null>(null);
  let recordId = $state<string | null>(null);
  const appState = useAppState();
  let history = $state<any[]>([]);
  let historyPage = $state(appState.tablePage("qr-history"));
  let historyPageSize = $state(20);
  let historyTotal = $state(0);
  let shortLinks = $state<any[]>([]);
  let loading = $state(true);
  let generating = $state(false);

  function toDataUrl(contentType: string, body: string | Uint8Array) {
    if (typeof body === "string") {
      const b64 = btoa(unescape(encodeURIComponent(body)));
      return `data:${contentType};base64,${b64}`;
    }
    let binary = "";
    const bytes = new Uint8Array(body);
    for (let i = 0; i < bytes.byteLength; i++) {
      binary += String.fromCharCode(bytes[i]);
    }
    return `data:${contentType};base64,${btoa(binary)}`;
  }

  async function loadHistory(targetPage = historyPage) {
    loading = true;
    try {
      const [qrRes, linksRes] = await Promise.all([
        apiJSON(
          `/api/utils/qr?page=${targetPage}&page_size=${historyPageSize}`,
        ),
        apiJSON("/api/utils/links?status=active&page=1&page_size=100"),
      ]);
      const result = toPaginatedResult<any>(
        qrRes,
        targetPage,
        historyPageSize,
        ["data", "items"],
      );
      if (!result.items.length && result.total > 0 && targetPage > 1) {
        return loadHistory(Math.ceil(result.total / historyPageSize));
      }
      history = result.items;
      historyTotal = result.total;
      historyPage = result.page;
      appState.rememberTablePage("qr-history", historyPage);
      shortLinks = linksRes.data?.data ?? [];
    } catch (e: any) {
      toast.error(e.message || "Failed to load history");
    } finally {
      loading = false;
    }
  }

  function setHistoryPage(targetPage: number) {
    historyPage = targetPage;
    appState.rememberTablePage("qr-history", targetPage);
    void loadHistory(targetPage);
  }

  function sanitizeSvg(svg: string) {
    return DOMPurify.sanitize(svg, { USE_PROFILES: { svg: true } });
  }

  async function generate() {
    generating = true;
    try {
      const payload: any = {
        source_type: sourceType,
        error_correction_level: ecLevel,
        size,
        format,
        fg_color: fgColor,
        bg_color: bgColor,
      };

      if (sourceType === "short_link") {
        payload.short_link_id = shortLinkId;
      } else {
        payload.source_value = sourceValue;
      }

      const res = await apiJSON("/api/utils/qr/generate", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      const result = res.data;
      recordId = result.record.id;
      const raw = result.data_url;
      if (format === "svg") {
        const svg = atob(raw.split(",")[1]);
        const clean = sanitizeSvg(svg);
        dataUrl = toDataUrl("image/svg+xml", clean);
      } else {
        dataUrl = raw;
      }
      toast.success("QR code generated");
      setHistoryPage(1);
    } catch (e: any) {
      toast.error(e.message || "Failed to generate QR");
    } finally {
      generating = false;
    }
  }

  async function download(id: string, fmt: string) {
    try {
      const res = await apiFetch(`/api/utils/qr/${id}/download?format=${fmt}`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `qr-${id}.${fmt}`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e: any) {
      toast.error(e.message || "Download failed");
    }
  }

  async function reRender(item: any) {
    try {
      const res = await apiJSON(`/api/utils/qr/${item.id}`);
      const raw = res.data.data_url;
      const isSvg = item.format === "svg";
      const url = isSvg
        ? toDataUrl("image/svg+xml", sanitizeSvg(atob(raw.split(",")[1])))
        : raw;
      dataUrl = url;
      recordId = item.id;
      sourceType = item.source_type;
      sourceValue = item.source_value;
      ecLevel = item.error_correction_level;
      size = item.size;
      format = item.format;
      fgColor = item.fg_color;
      bgColor = item.bg_color;
    } catch (e: any) {
      toast.error(e.message || "Failed to re-render");
    }
  }

  onMount(loadHistory);
</script>

<Tabs.Content value="qr">
  <div class="grid gap-6 lg:grid-cols-2">
    <section class="card bg-base-100 shadow-sm">
      <header class="flex flex-col gap-2 p-5 pb-4">
        <h3 class="card-title text-base font-semibold">Generate QR Code</h3>
      </header>
      <div class="px-5 pb-5">
        <div class="flex min-w-0 flex-col gap-4">
          <div class="fieldset min-w-0">
            <label class="label font-semibold text-base-content" for="qr-source-type"
              >Source Type</label
            >
            <Select.Root type="single" bind:value={sourceType}>
              <Select.Trigger id="qr-source-type">{sourceType}</Select.Trigger>
              <Select.Content>
                <Select.Item value="url">URL</Select.Item>
                <Select.Item value="text">Text</Select.Item>
                <Select.Item value="short_link">Short Link</Select.Item>
              </Select.Content>
            </Select.Root>
          </div>

          {#if sourceType === "short_link"}
            <div class="fieldset min-w-0">
              <label class="label font-semibold text-base-content" for="qr-short-link"
                >Short Link</label
              >
              <Select.Root type="single" bind:value={shortLinkId}>
                <Select.Trigger
                  id="qr-short-link"
                  >{shortLinks.find((l) => l.id === shortLinkId)?.slug ||
                    "Select link"}</Select.Trigger
                >
                <Select.Content>
                  {#each shortLinks as link (link.id)}
                    <Select.Item value={link.id}
                      >{link.slug} — {link.title ||
                        link.destination_url}</Select.Item
                    >
                  {/each}
                </Select.Content>
              </Select.Root>
            </div>
          {:else if sourceType === "text"}
            <div class="fieldset min-w-0">
              <label class="label font-semibold text-base-content" for="qr-text"
                >Text</label
              >
              <textarea
                id="qr-text"
                class="textarea border-base-300 w-full textarea-sm"
                bind:value={sourceValue}
                rows={4}
              ></textarea>
            </div>
          {:else}
            <div class="fieldset min-w-0">
              <label class="label font-semibold text-base-content" for="qr-url"
                >URL</label
              >
              <input
                id="qr-url"
                type="url"
                class="input border-base-300 w-full input-sm"
                bind:value={sourceValue}
                placeholder="https://example.com"
              />
            </div>
          {/if}

          <div class="fieldset min-w-0">
            <label class="label font-semibold text-base-content" for="qr-error-correction"
              >Error Correction</label
            >
            <Select.Root type="single" bind:value={ecLevel}>
              <Select.Trigger id="qr-error-correction">{ecLevel}</Select.Trigger>
              <Select.Content>
                <Select.Item value="L">L (Low)</Select.Item>
                <Select.Item value="M">M (Medium)</Select.Item>
                <Select.Item value="Q">Q (Quartile)</Select.Item>
                <Select.Item value="H">H (High)</Select.Item>
              </Select.Content>
            </Select.Root>
          </div>

          <div class="fieldset min-w-0">
            <label class="label font-semibold text-base-content" for="qr-size"
              >Size (px)</label
            >
            <input
              id="qr-size"
              type="number"
              class="input border-base-300 w-full input-sm"
              bind:value={size}
              min={50}
              max={1000}
            />
          </div>

          <div class="fieldset min-w-0">
            <label class="label font-semibold text-base-content" for="qr-format">Format</label>
            <Select.Root type="single" bind:value={format}>
              <Select.Trigger id="qr-format">{format.toUpperCase()}</Select.Trigger>
              <Select.Content>
                <Select.Item value="svg">SVG</Select.Item>
                <Select.Item value="png">PNG</Select.Item>
              </Select.Content>
            </Select.Root>
          </div>

          <div class="fieldset min-w-0">
            <label class="label font-semibold text-base-content" for="qr-fg"
              >Foreground Color</label
            >
            <input
              id="qr-fg"
              type="color"
              class="input border-base-300 w-full input-sm"
              bind:value={fgColor}
            />
          </div>

          <div class="fieldset min-w-0">
            <label class="label font-semibold text-base-content" for="qr-bg"
              >Background Color</label
            >
            <input
              id="qr-bg"
              type="color"
              class="input border-base-300 w-full input-sm"
              bind:value={bgColor}
            />
          </div>
        </div>

        <button
          type="button"
          class="btn btn-primary btn-sm mt-4"
          onclick={generate}
          disabled={generating}
        >
          {generating ? "Generating..." : "Generate"}
        </button>
      </div>
    </section>

    <section class="card bg-base-100 shadow-sm">
      <header class="flex flex-col gap-2 p-5 pb-4">
        <h3 class="card-title text-base font-semibold">Preview</h3>
      </header>
      <div class="px-5 pb-5 flex flex-col items-center gap-4">
        {#if dataUrl}
          <img src={dataUrl} alt="QR Code" class="border rounded-md" />
          {#if recordId}
            <button
              type="button"
              onclick={() => download(recordId!, format)}
              class="btn btn-outline border-base-300 btn-sm"
            >
              Download {format.toUpperCase()}
            </button>
          {/if}
        {:else}
          <p class="text-base-content/60">Generated QR will appear here</p>
        {/if}
      </div>
    </section>
  </div>

  <section class="card bg-base-100 shadow-sm mt-6">
    <header class="flex flex-col gap-2 p-5 pb-4">
      <h3 class="card-title text-base font-semibold">History</h3>
    </header>
    <div class="px-5 pb-5">
      {#if loading}
        <p class="text-base-content/60">Loading...</p>
      {:else}
        <table class="table table-zebra">
          <thead>
            <tr>
              <th>Type</th>
              <th>Source</th>
              <th>Format</th>
              <th>Size</th>
              <th class="w-[180px]">Actions</th>
            </tr>
          </thead>
          <tbody>
            {#each history as item (item.id)}
              <tr>
                <td>{item.source_type}</td>
                <td class="max-w-[200px] truncate">{item.source_value}</td>
                <td>{item.format}</td>
                <td>{item.size}</td>
                <td>
                  <div class="flex gap-1">
                    <button
                      type="button"
                      onclick={() => reRender(item)}
                      class="btn btn-outline border-base-300 btn-sm"
                      >View</button
                    >
                    <button
                      type="button"
                      onclick={() => download(item.id, item.format)}
                      class="btn btn-outline border-base-300 btn-sm"
                      >Download</button
                    >
                  </div>
                </td>
              </tr>
            {:else}
              <tr>
                <td colspan={5} class="text-center">
                  <DataTableEmptyState
                    title="No QR codes yet"
                    description="Generated QR codes will appear here."
                  />
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
        {#if historyTotal > 0}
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
        {/if}
      {/if}
    </div>
  </section>
</Tabs.Content>
