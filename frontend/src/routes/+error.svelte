<script lang="ts">
  import { page } from "$app/state";
  import { invalidateAll } from "$app/navigation";
  import * as Card from "$lib/components/ui/card/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import CompassIcon from "@lucide/svelte/icons/compass";

  const status = $derived(page.status);
  const isNotFound = $derived(status === 404);
  const title = $derived(isNotFound ? "Page not found" : "Something went wrong");
  const description = $derived(
    isNotFound
      ? "The page you're looking for doesn't exist or may have been moved."
      : "An unexpected error occurred while loading this page.",
  );
</script>

<svelte:head>
  <title>{isNotFound ? "Page not found" : "Error"} · OCMC HQ</title>
</svelte:head>

<div class="flex min-h-dvh items-center justify-center">
  <Card.Root role="region" class="w-full max-w-md py-0" aria-labelledby="error-title">
    <div class="flex flex-col items-center gap-4 p-6 text-center">
      <span
        class="flex size-12 items-center justify-center rounded-full bg-muted text-muted-foreground"
        aria-hidden="true"
      >
        <CompassIcon class="size-6" />
      </span>
      <div class="flex flex-col gap-1.5">
        <p class="text-sm font-semibold text-muted-foreground tabular-nums">
          {status}
        </p>
        <h1 id="error-title" class="text-2xl font-semibold tracking-tight">
          {title}
        </h1>
        <p class="text-sm text-foreground/70">{description}</p>
      </div>
      <div class="flex flex-wrap items-center justify-center gap-2">
        {#if !isNotFound}
          <Button variant="outline" type="button" onclick={() => invalidateAll()}>
            Try again
          </Button>
        {/if}
        <Button href="/dashboard">Go to Overview</Button>
      </div>
    </div>
  </Card.Root>
</div>
