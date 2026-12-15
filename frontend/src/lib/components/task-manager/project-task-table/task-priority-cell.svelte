<script lang="ts">
  import { Badge } from "$lib/components/ui/badge/index.js";
  import { PRIORITY_META, priorityOf } from "$lib/task-manager/utils.js";

  let { priority }: { priority?: string | null } = $props();
  const meta = $derived(PRIORITY_META[priorityOf(priority)]);
</script>

<Badge variant={meta.badgeVariant}>{meta.label}</Badge>
