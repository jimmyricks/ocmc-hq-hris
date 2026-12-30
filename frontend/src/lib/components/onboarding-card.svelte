<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import CheckCircle2Icon from "@lucide/svelte/icons/check-circle-2";
  import CircleIcon from "@lucide/svelte/icons/circle";
  import ArrowRightIcon from "@lucide/svelte/icons/arrow-right";

  type Step = {
    key: string;
    label: string;
    done: boolean;
    detail?: string;
  };

  type Setup = {
    key: string;
    title: string;
    description: string;
    steps: Step[];
    href: string;
    actionLabel: string;
  };

  let { setup }: { setup: Setup } = $props();

  const nextStep = $derived(setup.steps.find((step) => !step.done));
</script>

{#if nextStep}
  <Card.Root size="sm">
    <Card.Header>
      <Card.Title>{setup.title}</Card.Title>
      <Card.Description>{setup.description}</Card.Description>
    </Card.Header>
    <Card.Content>
      <ul class="flex flex-col gap-3" role="list">
        {#each setup.steps as step (step.key)}
          <li class="flex items-start gap-2.5 text-sm">
            {#if step.done}
              <CheckCircle2Icon class="mt-0.5 size-4.5 shrink-0 text-primary" aria-hidden="true" />
              <span class="text-muted-foreground line-through">{step.label}</span>
            {:else}
              <CircleIcon class="mt-0.5 size-4.5 shrink-0 text-muted-foreground" aria-hidden="true" />
              <div class="min-w-0">
                <span class="font-medium">{step.label}</span>
                {#if step.detail}
                  <p class="mt-0.5 text-sm text-muted-foreground">{step.detail}</p>
                {/if}
              </div>
            {/if}
          </li>
        {/each}
      </ul>
    </Card.Content>
    <Card.Footer>
      <Button href={setup.href} variant="outline" size="sm" class="w-full">
        {setup.actionLabel}
        <ArrowRightIcon data-icon="inline-end" aria-hidden="true" />
      </Button>
    </Card.Footer>
  </Card.Root>
{/if}
