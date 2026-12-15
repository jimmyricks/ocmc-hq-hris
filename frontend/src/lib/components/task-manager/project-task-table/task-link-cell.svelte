<script lang="ts">
  import ExternalLinkIcon from "@lucide/svelte/icons/external-link";
  import FileTextIcon from "@lucide/svelte/icons/file-text";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import type { Task } from "$lib/task-manager/types.js";

  let { task }: { task: Task } = $props();

  const deliverableUrl = $derived(task.deliverable?.deliverable_url);
</script>

{#if deliverableUrl}
  <Button
    variant="ghost"
    size="sm"
    type="button"
    class="h-auto px-1 py-0"
    aria-label={`Open 1 link for ${task.title} in a new tab`}
    onclick={(event) => {
      event.stopPropagation();
      window.open(deliverableUrl, "_blank", "noopener,noreferrer");
    }}
  >
    <Badge variant="destructive">1</Badge>
    <ExternalLinkIcon data-icon="inline-end" aria-hidden="true" />
  </Button>
{:else if task.deliverable?.has_deliverable}
  <span
    class="inline-flex items-center text-foreground/70"
    title="Text Deliverable Submitted"
  >
    <FileTextIcon class="size-4" aria-hidden="true" />
    <span class="sr-only">Text deliverable submitted</span>
  </span>
{:else}
  <span class="text-foreground/40">—</span>
{/if}
