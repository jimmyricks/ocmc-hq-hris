<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import CheckCircle2Icon from "@lucide/svelte/icons/check-circle-2";
  import CircleIcon from "@lucide/svelte/icons/circle";
  import ArrowRightIcon from "@lucide/svelte/icons/arrow-right";

  const appState = useAppState();

  type Step = { key: string; label: string; done: boolean };

  const steps = $derived.by((): Step[] => {
    const user = appState.user;
    if (!user) return [];
    return [
      { key: "photo", label: "Add a profile photo", done: Boolean(user.avatar_url) },
      { key: "nickname", label: "Add a nickname", done: Boolean(user.nickname?.trim()) },
      {
        key: "contact",
        label: "Add your contact number",
        done: Boolean(user.contact_number?.trim()),
      },
    ];
  });

  const incomplete = $derived(steps.filter((step) => !step.done));
</script>

{#if incomplete.length > 0}
  <Card.Root>
    <Card.Header class="flex flex-row items-start justify-between gap-3">
      <div class="min-w-0">
        <Card.Title>Complete your profile</Card.Title>
        <Card.Description>
          A few details help your teammates recognize you and reach you.
        </Card.Description>
      </div>
      <Button href="/profile" variant="outline" size="sm" class="shrink-0">
        Go to your profile
        <ArrowRightIcon data-icon="inline-end" />
      </Button>
    </Card.Header>
    <Card.Content>
      <ul class="flex flex-col gap-2.5">
        {#each steps as step (step.key)}
          <li class="flex items-center gap-2.5 text-sm">
            {#if step.done}
              <CheckCircle2Icon class="size-4.5 shrink-0 text-primary" />
              <span class="text-muted-foreground line-through">{step.label}</span>
            {:else}
              <CircleIcon class="size-4.5 shrink-0 text-muted-foreground" />
              <span>{step.label}</span>
            {/if}
          </li>
        {/each}
      </ul>
    </Card.Content>
  </Card.Root>
{/if}
