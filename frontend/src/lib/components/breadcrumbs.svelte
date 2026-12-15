<script lang="ts">
  import * as Breadcrumb from "$lib/components/ui/breadcrumb/index.js";

  type BreadcrumbItem = {
    label: string;
    href?: string;
  };

  let {
    items = [],
    class: className = "",
    "aria-label": ariaLabel = "Breadcrumb",
  }: {
    items?: BreadcrumbItem[];
    class?: string;
    "aria-label"?: string;
  } = $props();
</script>

<Breadcrumb.Root aria-label={ariaLabel} class={className}>
  <Breadcrumb.List>
    {#each items as item, index (item.href ?? `${item.label}-${index}`)}
      {#if index > 0}
        <Breadcrumb.Separator />
      {/if}
      <Breadcrumb.Item>
        {#if item.href && index < items.length - 1}
          <Breadcrumb.Link href={item.href}>{item.label}</Breadcrumb.Link>
        {:else}
          <Breadcrumb.Page>{item.label}</Breadcrumb.Page>
        {/if}
      </Breadcrumb.Item>
    {/each}
  </Breadcrumb.List>
</Breadcrumb.Root>
