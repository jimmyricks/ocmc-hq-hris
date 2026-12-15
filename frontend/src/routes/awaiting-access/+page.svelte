<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { goto } from "$app/navigation";
  import { useAppState } from "$lib/app-state.svelte.js";

  const appState = useAppState();

  async function signOut() {
    appState.signOut();
    await goto("/login");
  }
</script>

<div class="flex min-h-[70dvh] items-center justify-center">
  <Card.Root role="region" class="w-full max-w-lg py-0" aria-labelledby="awaiting-access-title">
    <div class="gap-4 p-6">
      <h1 id="awaiting-access-title" class="text-2xl font-semibold text-foreground">Your account is active</h1>
      <p class="text-base text-foreground/75">
        An administrator still needs to assign your role. You will be able to use OC HQ after that access is granted.
      </p>
      <p class="text-sm text-foreground/60">
        Contact your administrator if you expected access already.
      </p>
      <div class="flex items-center gap-2 mt-2">
        <Button variant="outline" type="button" onclick={signOut}>Sign out</Button>
      </div>
    </div>
  </Card.Root>
</div>
