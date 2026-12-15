<script lang="ts">
  import * as Field from "$lib/components/ui/field/index.js";
  import { page } from "$app/state";
  import { goto } from "$app/navigation";
  import { type Snippet } from "svelte";
  import * as Select from "$lib/components/ui/select/index.js";
  import PageHeader from "$lib/components/page-header.svelte";

  let { children }: { children?: Snippet } = $props();
  let active = $derived(page.url.pathname === "/utils/qr" ? "qr" : "links");

  const toolItems = [
    { value: "links", label: "Link Shortener" },
    { value: "qr", label: "QR Generator" },
  ];

  function handleToolChange(value: string) {
    void goto(value === "qr" ? "/utils/qr" : "/utils/links");
  }
</script>

<div class="flex w-full min-w-0 flex-col gap-6">
  <PageHeader
    title="Tools"
    subtitle="Create trackable short links and downloadable QR codes."
  >
    <Field.Field class="w-full sm:w-64">
      <Field.Label for="tool-select">Tool</Field.Label>
      <Select.Root
        type="single"
        value={active}
        onValueChange={handleToolChange}
        items={toolItems}
      >
        <Select.Trigger id="tool-select" class="w-full" aria-label="Tool">
          <Select.Value />
        </Select.Trigger>
        <Select.Content>
          {#each toolItems as item (item.value)}
            <Select.Item value={item.value} label={item.label}>{item.label}</Select.Item>
          {/each}
        </Select.Content>
      </Select.Root>
    </Field.Field>
  </PageHeader>

  {#if children}{@render children()}{/if}
</div>
