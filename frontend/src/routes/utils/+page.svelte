<script lang="ts">
  import Link2Icon from "@lucide/svelte/icons/link-2";
  import QrCodeIcon from "@lucide/svelte/icons/qr-code";
  import PageHeader from "$lib/components/page-header.svelte";
</script>

<svelte:head>
  <title>Tools · OCMC HQ</title>
  <meta name="description" content="Open the link shortener or QR generator." />
</svelte:head>

<div class="flex w-full min-w-0 flex-col gap-6">
  <PageHeader title="Tools" subtitle="Create short links and QR codes." />

  <div class="grid gap-4 md:grid-cols-2">
    <a
      href="/utils/links"
      class="group flex min-h-48 flex-col justify-between rounded-2xl border border-border bg-card p-6 text-foreground no-underline transition-colors hover:border-primary/40 hover:bg-muted/50"
    >
      <span
        class="grid size-12 place-items-center rounded-xl bg-primary/10 text-primary"
      >
        <Link2Icon class="size-6" aria-hidden="true" />
      </span>
      <span class="mt-8">
        <span class="block text-lg font-semibold">Link Shortener</span>
        <span class="mt-1 block text-sm text-foreground/65">
          Create and track short links for your content.
        </span>
      </span>
    </a>

    <a
      href="/utils/qr"
      class="group flex min-h-48 flex-col justify-between rounded-2xl border border-border bg-card p-6 text-foreground no-underline transition-colors hover:border-primary/40 hover:bg-muted/50"
    >
      <span
        class="grid size-12 place-items-center rounded-xl bg-primary/10 text-primary"
      >
        <QrCodeIcon class="size-6" aria-hidden="true" />
      </span>
      <span class="mt-8">
        <span class="block text-lg font-semibold">QR Generator</span>
        <span class="mt-1 block text-sm text-foreground/65">
          Generate downloadable QR codes from URLs or text.
        </span>
      </span>
    </a>
  </div>
</div>
