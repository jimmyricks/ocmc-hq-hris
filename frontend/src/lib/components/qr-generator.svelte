<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import * as Field from "$lib/components/ui/field/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import * as Table from "$lib/components/ui/table/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { Textarea } from "$lib/components/ui/textarea/index.js";
  import { Input } from "$lib/components/ui/input/index.js";
  import { createFormErrors } from "$lib/forms/validation.svelte.js";
  import FormError from "$lib/components/form-error.svelte";
  import * as Select from "$lib/components/ui/select/index.js";
  import { onDestroy, onMount } from "svelte";
  import { toast } from "svelte-sonner";
  import DOMPurify from "dompurify";
  import { apiFetch, apiJSON, toPaginatedResult } from "$lib/api/index.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";
  import DownloadIcon from "@lucide/svelte/icons/download";
  import * as RadioGroup from "$lib/components/ui/radio-group/index.js";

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

  const qrErrors = createFormErrors();

  async function saveQr() {
    qrErrors.clearAll();
    if (!qrErrors.requireText("source", sourceValue, sourceType === "short_link" ? "Short link" : "QR content")) {
      return;
    }
    const payload = buildPayload();
    if (!payload) {
      qrErrors.setError("source", sourceType === "short_link" ? "Select a short link first." : "Enter QR content first.");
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

<Card.Root role="region" class="py-0">
  <div class="grid lg:grid-cols-2 lg:divide-x lg:divide-border">
    <div class="p-5">
      <header>
        <h2 class="text-lg font-semibold">QR details</h2>
        <p class="mt-1 text-sm text-foreground/65">
          The preview updates as you edit. Saving keeps a record for seven days.
        </p>
      </header>

      <form class="mt-5 grid gap-4" onsubmit={handleSave} novalidate>
        <Field.Field>
          <Field.Label for="qr-source-type">Source type</Field.Label>
          <Select.Root
            type="single"
            bind:value={sourceType}
            items={[
              { value: "url", label: "URL" },
              { value: "text", label: "Text" },
              { value: "short_link", label: "Short link" },
            ]}
          >
            <Select.Trigger size="sm" id="qr-source-type" class="w-full min-w-0">
              <Select.Value />
            </Select.Trigger>
            <Select.Content>
              <Select.Item value="url" label="URL">URL</Select.Item>
              <Select.Item value="text" label="Text">Text</Select.Item>
              <Select.Item value="short_link" label="Short link">Short link</Select.Item>
            </Select.Content>
          </Select.Root>
        </Field.Field>

        {#if sourceType === "short_link"}
          <Field.Field>
            <Field.Label for="qr-short-link">Short link</Field.Label>
            <Select.Root
              type="single"
              bind:value={shortLinkId}
              items={shortLinks.map((link) => ({
                value: link.id,
                label: `${link.slug} — ${link.title || link.destination_url}`,
              }))}
            >
              <Select.Trigger size="sm" id="qr-short-link" class="w-full min-w-0">
                <Select.Value placeholder="Select a short link" />
              </Select.Trigger>
              <Select.Content>
                {#each shortLinks as link (link.id)}
                  <Select.Item value={link.id} label={`${link.slug} — ${link.title || link.destination_url}`}>{link.slug} — {link.title || link.destination_url}</Select.Item>
                {/each}
              </Select.Content>
            </Select.Root>
          </Field.Field>
        {:else if sourceType === "text"}
          <Field.Field data-invalid={!!qrErrors.errors.source || undefined}>
            <Field.Label for="qr-text">Text</Field.Label>
            <Textarea
              id="qr-text"
              name="source_value"
              class="min-h-28"
              bind:value={sourceValue}
              maxlength={4096}
              required
              aria-invalid={!!qrErrors.errors.source || undefined}
              oninput={() => qrErrors.clearError("source")}
            ></Textarea>
            <FormError errors={qrErrors.errors} field="source" />
          </Field.Field>
        {:else}
          <Field.Field data-invalid={!!qrErrors.errors.source || undefined}>
            <Field.Label for="qr-url">URL</Field.Label>
            <Input
              id="qr-url"
              name="source_value"
              type="url"
              bind:value={sourceValue}
              placeholder="https://example.com"
              required
              autocorrect="off"
              autocapitalize="none"
              spellcheck="false"
              aria-invalid={!!qrErrors.errors.source || undefined}
              oninput={() => qrErrors.clearError("source")}
            />
            <FormError errors={qrErrors.errors} field="source" />
          </Field.Field>
        {/if}

        <div class="grid gap-4 sm:grid-cols-2">
          <Field.Field>
            <Field.Label for="qr-size">Size in pixels</Field.Label>
            <Input
              id="qr-size"
              name="size"
              type="number"
              bind:value={size}
              min="50"
              max="4096"
              step="1"
              required
            />
          </Field.Field>

          <Field.Field>
            <Field.Label for="qr-error-correction">Error correction</Field.Label>
            <Select.Root
              type="single"
              bind:value={ecLevel}
              items={[
                { value: "L", label: "L — Low" },
                { value: "M", label: "M — Medium" },
                { value: "Q", label: "Q — Quartile" },
                { value: "H", label: "H — High" },
              ]}
            >
              <Select.Trigger size="sm" id="qr-error-correction" class="w-full min-w-0" aria-label="Error correction">
                <Select.Value />
              </Select.Trigger>
              <Select.Content>
                <Select.Item value="L" label="L — Low">L — Low</Select.Item>
                <Select.Item value="M" label="M — Medium">M — Medium</Select.Item>
                <Select.Item value="Q" label="Q — Quartile">Q — Quartile</Select.Item>
                <Select.Item value="H" label="H — High">H — High</Select.Item>
              </Select.Content>
            </Select.Root>
          </Field.Field>
        </div>

        <div class="grid gap-4 sm:grid-cols-2">
          <Field.Field>
            <Field.Label for="qr-foreground">Foreground</Field.Label>
            <Input
              id="qr-foreground"
              name="fg_color"
              type="color"
              class="p-1"
              bind:value={fgColor}
            />
          </Field.Field>

          <Field.Field>
            <Field.Label for="qr-background">Background</Field.Label>
            <Input
              id="qr-background"
              name="bg_color"
              type="color"
              class="p-1"
              bind:value={bgColor}
            />
          </Field.Field>
        </div>

        <Button type="submit" class="w-full" disabled={saving}>
          {saving ? "Saving..." : "Save QR Code"}
        </Button>
      </form>
    </div>

    <div class="border-t border-border p-5 lg:border-t-0">
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 class="text-lg font-semibold">Preview</h2>
          <p class="mt-1 text-sm text-foreground/65">
            {size} × {size}px
          </p>
        </div>
        <RadioGroup.Root
          bind:value={previewFormat}
          class="flex items-center gap-4"
          aria-label="Preview format"
        >
          <Field.Label class="flex items-center gap-2 text-base" for="preview-svg">
            <RadioGroup.Item id="preview-svg" value="svg" />
            SVG
          </Field.Label>
          <Field.Label class="flex items-center gap-2 text-base" for="preview-png">
            <RadioGroup.Item id="preview-png" value="png" />
            PNG
          </Field.Label>
        </RadioGroup.Root>
      </div>

      <div class="mt-5 grid justify-items-center gap-5">
        <div class="grid aspect-square w-full max-w-96 place-items-center rounded-xl border border-border bg-muted/40 p-4">
          {#if previewDataUrl}
            <img
              src={previewDataUrl}
              alt="QR code preview"
              class="h-full w-full rounded-md object-contain shadow-sm"
              class:opacity-50={previewLoading}
            />
          {:else if previewLoading}
            <Skeleton class="size-full"></Skeleton>
          {:else}
            <p class="max-w-64 text-center text-sm text-foreground/60">
              {previewError || "QR preview will appear here"}
            </p>
          {/if}
        </div>

        {#if previewError && previewDataUrl}
          <p class="text-sm text-destructive">{previewError}</p>
        {/if}

        <div class="grid w-full max-w-96 grid-cols-3 gap-2">
          <Button variant="outline"
            type="button"
            onclick={() => downloadCurrent("jpg")}
            disabled={!previewDataUrl || Boolean(downloading)}
          >
            <DownloadIcon class="size-4" aria-hidden="true" />
            {downloading === "jpg" ? "..." : "JPG"}
          </Button>
          <Button variant="outline"
            type="button"
            onclick={() => downloadCurrent("png")}
            disabled={!previewDataUrl || Boolean(downloading)}
          >
            <DownloadIcon class="size-4" aria-hidden="true" />
            {downloading === "png" ? "..." : "PNG"}
          </Button>
          <Button variant="outline"
            type="button"
            onclick={() => downloadCurrent("svg")}
            disabled={!previewDataUrl || Boolean(downloading)}
          >
            <DownloadIcon class="size-4" aria-hidden="true" />
            {downloading === "svg" ? "..." : "SVG"}
          </Button>
        </div>
      </div>
    </div>
  </div>
</Card.Root>

<Card.Root role="region" class="py-0">
  <Card.Header class="p-5 pb-4">
    <Card.Title>Generated QR codes</Card.Title>
    <Card.Description>
      Records expire seven days after they are generated.
    </Card.Description>
  </Card.Header>

  <Card.Content class="px-5 pb-5">
    {#if loading}
      <div class="grid gap-3 py-4" aria-label="Loading QR codes">
        <Skeleton class="h-10 w-full"></Skeleton>
        <Skeleton class="h-10 w-full"></Skeleton>
        <Skeleton class="h-10 w-full"></Skeleton>
      </div>
    {:else}
      <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
      <div
        class="overflow-x-auto rounded-xl border border-border"
        role="region"
        aria-labelledby="qr-history-table-caption"
        tabindex="0"
      >
        <Table.Root>
          <Table.Caption id="qr-history-table-caption" class="sr-only">
            Generated QR codes
          </Table.Caption>
          <Table.Header>
            <Table.Row>
              <Table.Head scope="col">Source</Table.Head>
              <Table.Head scope="col">Type</Table.Head>
              <Table.Head scope="col">Size</Table.Head>
              <Table.Head scope="col">Created</Table.Head>
              <Table.Head scope="col">Expires</Table.Head>
              <Table.Head scope="col">Status</Table.Head>
              <Table.Head scope="col" class="w-52">Actions</Table.Head>
            </Table.Row>
          </Table.Header>
          <Table.Body>
            {#each history as item (item.id)}
              <Table.Row>
                <Table.Head scope="row" class="max-w-80 truncate font-medium" title={item.source_value}>
                  {item.source_value}
                </Table.Head>
                <Table.Cell>{item.source_type.replace("_", " ")}</Table.Cell>
                <Table.Cell>{item.size}px</Table.Cell>
                <Table.Cell>{formatDate(item.created_at)}</Table.Cell>
                <Table.Cell>{formatDate(item.expires_at)}</Table.Cell>
                <Table.Cell>
                  <Badge variant={item.is_expired ? "destructive" : "success"}>
                    {item.is_expired ? "expired" : "active"}
                  </Badge>
                </Table.Cell>
                <Table.Cell>
                  <div class="flex flex-wrap gap-1.5">
                    <Button variant="outline" size="sm"
                      type="button"
                      onclick={() => loadIntoForm(item)}
                    >
                      View
                    </Button>
                    <Button variant="outline" size="sm"
                      type="button"
                      onclick={() => downloadRecord(item, item.format)}
                      disabled={item.is_expired}
                    >
                      Download
                    </Button>
                  </div>
                </Table.Cell>
              </Table.Row>
            {:else}
              <Table.Row>
                <Table.Cell colspan={7} class="text-center">
                  <DataTableEmptyState
                    title="No QR codes yet"
                    description="Saved QR codes will appear here with their seven-day expiry."
                    ctaLabel="Create QR Code"
                    onCta={() => (document.getElementById("qr-url") ?? document.getElementById("qr-text"))?.focus()}
                  />
                </Table.Cell>
              </Table.Row>
            {/each}
          </Table.Body>
        </Table.Root>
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
  </Card.Content>
</Card.Root>
