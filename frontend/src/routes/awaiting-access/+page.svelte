<script lang="ts">
  import { goto } from "$app/navigation";
  import { useAppState } from "$lib/app-state.svelte.js";

  const appState = useAppState();

  async function signOut() {
    appState.signOut();
    await goto("/login");
  }
</script>

<div class="flex min-h-[70dvh] items-center justify-center">
  <section class="card w-full max-w-lg bg-base-100 shadow-sm" aria-labelledby="awaiting-access-title">
    <div class="card-body gap-4 p-6">
      <h1 id="awaiting-access-title" class="text-2xl font-semibold text-base-content">Your account is active</h1>
      <p class="text-base text-base-content/75">
        An administrator still needs to assign your role and workspace access. You will be able to use OC HQ after that access is granted.
      </p>
      <p class="text-sm text-base-content/60">
        Contact your administrator if you expected access already.
      </p>
      <div class="card-actions mt-2">
        <button type="button" class="btn btn-outline" onclick={signOut}>Sign out</button>
      </div>
    </div>
  </section>
</div>
