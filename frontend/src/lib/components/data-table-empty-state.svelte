<script lang="ts">
  import * as Empty from "$lib/components/ui/empty/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import PlusIcon from "@lucide/svelte/icons/plus";

  let {
    title,
    description,
    ctaLabel,
    onCta,
    ctaHref,
  }: {
    title: string;
    description?: string;
    ctaLabel?: string;
    onCta?: () => void;
    ctaHref?: string;
  } = $props();
</script>

<Empty.Root class="p-8">
  <Empty.Header>
    <Empty.Media variant="icon">
      <PlusIcon aria-hidden="true" />
    </Empty.Media>
    <Empty.Title>{title}</Empty.Title>
    {#if description}
      <Empty.Description>{description}</Empty.Description>
    {/if}
  </Empty.Header>
  {#if ctaLabel && (onCta || ctaHref)}
    <Empty.Content>
      <Button size="sm" href={ctaHref} onclick={onCta}>{ctaLabel}</Button>
    </Empty.Content>
  {/if}
</Empty.Root>
