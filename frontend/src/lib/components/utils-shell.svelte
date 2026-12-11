<script lang="ts">
  import { page } from "$app/state";
  import { goto } from "$app/navigation";
  import { type Snippet } from "svelte";
  import NativeSelect from "$lib/components/ui/select/native-select.svelte";

  let { children }: { children?: Snippet } = $props();
  let active = $derived(page.url.pathname === "/utils/qr" ? "qr" : "links");

  function handleToolChange(event: Event) {
    const value = (event.currentTarget as HTMLSelectElement).value;
    void goto(value === "qr" ? "/utils/qr" : "/utils/links");
  }
</script>

<div class="flex w-full min-w-0 flex-col gap-6">
  <div class="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
    <header>
      <h1 class="text-2xl font-semibold tracking-tight">Tools</h1>
      <p class="mt-1 text-sm text-base-content/65">
        Create trackable short links and downloadable QR codes.
      </p>
    </header>

    <fieldset class="fieldset w-full sm:w-64">
      <label class="label" for="tool-select">Tool</label>
      <NativeSelect
        id="tool-select"
        size="md"
        value={active}
        onchange={handleToolChange}
        aria-label="Tool"
      >
        <option value="links">Link Shortener</option>
        <option value="qr">QR Generator</option>
      </NativeSelect>
    </fieldset>
  </div>

  {#if children}{@render children()}{/if}
</div>
