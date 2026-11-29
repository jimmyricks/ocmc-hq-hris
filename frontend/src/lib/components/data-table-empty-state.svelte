<script lang="ts">
  import * as Empty from "$lib/components/ui/empty/index.js";
  import PlusIcon from "@lucide/svelte/icons/plus";

  let {
    title,
    description,
  }: {
    title: string;
    description: string;
  } = $props();
</script>

<Empty.Root class="py-8">
  <Empty.Media variant="icon">
    <PlusIcon aria-hidden="true" />
  </Empty.Media>
  <Empty.Header>
    <Empty.Title>{title}</Empty.Title>
    <Empty.Description>{description}</Empty.Description>
  </Empty.Header>
</Empty.Root>
