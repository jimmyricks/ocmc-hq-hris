<script lang="ts">
  import type { Action } from "svelte/action";

  const id = $props.id();

  let {
    formState,
    formErrors,
    formEnhance,
    loading = false,
    error = "",
    loadingText = "Signing in...",
    buttonText = "Login",
    usernameLabel = "Username or email",
    usernamePlaceholder = "admin",
    hydrated = false,
  }: {
    formState: import("svelte/store").Writable<{
      username: string;
      password: string;
    }>;
    formErrors: import("svelte/store").Readable<{
      username?: string[];
      password?: string[];
    }>;
    formEnhance: Action<HTMLFormElement>;
    loading?: boolean;
    error?: string;
    loadingText?: string;
    buttonText?: string;
    usernameLabel?: string;
    usernamePlaceholder?: string;
    hydrated?: boolean;
  } = $props();
</script>

<section class="card bg-base-100 shadow-sm mx-auto w-full max-w-sm">
  <header class="flex flex-col gap-2 p-5 pb-4">
    <h3 class="card-title text-base font-semibold text-2xl">Login</h3>
    <p class="text-sm text-base-content/60">
      Enter your username or email and password.
    </p>
  </header>
  <div class="px-5 pb-5">
    <form
      method="POST"
      data-hydrated={hydrated ? "true" : undefined}
      use:formEnhance
    >
      <div class="flex min-w-0 flex-col gap-4">
        <div class="fieldset min-w-0">
          <label class="label font-semibold text-base-content" for="username-{id}"
            >{usernameLabel}</label
          >
          <input
            id="username-{id}"
            type="text"
            class="input border-base-300 w-full input-sm"
            placeholder={usernamePlaceholder}
            name="username"
            autocomplete="username"
            autocapitalize="none"
            spellcheck="false"
            required
            aria-invalid={$formErrors.username?.length ? "true" : undefined}
            bind:value={$formState.username}
          />
          {#each ($formErrors.username ?? []).filter(Boolean) as message}
            <p class="m-0 text-xs text-error">{message}</p>
          {/each}
        </div>
        <div class="fieldset min-w-0">
          <div class="flex items-center">
            <label class="label font-semibold text-base-content" for="password-{id}"
              >Password</label
            >
            <a href="##" class="ms-auto inline-block text-sm underline">
              Forgot your password?
            </a>
          </div>
          <input
            id="password-{id}"
            type="password"
            class="input border-base-300 w-full input-sm"
            name="password"
            autocomplete="current-password"
            required
            aria-invalid={$formErrors.password?.length ? "true" : undefined}
            bind:value={$formState.password}
          />
          {#each ($formErrors.password ?? []).filter(Boolean) as message}
            <p class="m-0 text-xs text-error">{message}</p>
          {/each}
        </div>
        <div class="fieldset min-w-0">
          {#if error}
            <p class="m-0 text-xs text-error">{error}</p>
          {/if}
          <button
            type="submit"
            class="btn btn-primary btn-sm w-full"
            disabled={loading}
          >
            {loading ? loadingText : buttonText}
          </button>
        </div>
      </div>
    </form>
  </div>
</section>
