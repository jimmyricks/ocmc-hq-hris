<script lang="ts">
  import logo from "$lib/assets/OCMClogo.png";
  import * as Sidebar from "$lib/components/ui/sidebar/index.js";

  let {
    workspaceLabel = "Operations",
  }: {
    workspaceLabel?: string;
  } = $props();
</script>

<Sidebar.Menu>
  <Sidebar.MenuItem>
    <div
      class="flex h-12 items-center gap-2 overflow-hidden rounded-md p-2 text-left text-sm group-data-[collapsible=icon]:size-8 group-data-[collapsible=icon]:p-0"
      aria-label={`OCMC HQ, ${workspaceLabel}`}
    >
      <div class="flex aspect-square size-8 shrink-0 items-center justify-center">
        <img src={logo} alt="" class="max-h-full max-w-full object-contain" />
      </div>
      <div class="grid flex-1 text-start text-sm leading-tight group-data-[collapsible=icon]:hidden">
        <span class="truncate font-medium">OCMC HQ</span>
        <span class="truncate text-sidebar-foreground/70">{workspaceLabel}</span>
      </div>
    </div>
  </Sidebar.MenuItem>
</Sidebar.Menu>
