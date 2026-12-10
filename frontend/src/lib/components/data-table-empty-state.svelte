<script lang="ts">
  import PlusIcon from "@lucide/svelte/icons/plus";

  let {
    title,
    description,
  }: {
    title: string;
    description: string;
  } = $props();
</script>

<div class="grid justify-items-center gap-3 p-9 text-center py-8">
  <div class="grid size-10 place-items-center rounded-lg border border-base-300 bg-base-200 text-base-content/60">
    <PlusIcon aria-hidden="true" />
  </div>
  <div class="grid justify-items-center gap-1">
    <h3 class="m-0 text-base font-semibold">{title}</h3>
    <p class="m-0 max-w-md text-sm leading-5 text-base-content/60">
      {description}
    </p>
  </div>
</div>
