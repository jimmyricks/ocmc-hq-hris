<script lang="ts">
  import * as Empty from "$lib/components/ui/empty/index.js";
  import PlusIcon from "@lucide/svelte/icons/plus";

  let {
    title,
    description,
  }: {
    title: string;
    description?: string;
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
</Empty.Root>
