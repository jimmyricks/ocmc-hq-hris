<script lang="ts">
  let { name }: { name?: string | null } = $props();
</script>

<span class="block truncate">{name || "—"}</span>
