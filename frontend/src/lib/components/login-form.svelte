<script lang="ts">
  import type { Action } from "svelte/action";
  import GalleryVerticalEndIcon from "@lucide/svelte/icons/gallery-vertical-end";
  import * as Field from "$lib/components/ui/field/index.js";
  import { Input } from "$lib/components/ui/input/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { Spinner } from "$lib/components/ui/spinner/index.js";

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

<div class="flex flex-col gap-6">
  <div class="flex flex-col items-center gap-2 text-center">
    <div class="flex size-8 items-center justify-center rounded-md" aria-hidden="true">
      <GalleryVerticalEndIcon class="size-6" />
    </div>
    <h1 class="text-xl font-bold">Welcome to OC HQ</h1>
    <Field.Description class="text-center">
      Use your username or email and password to sign in.
    </Field.Description>
  </div>

  <form
    method="POST"
    data-hydrated={hydrated ? "true" : undefined}
    use:formEnhance novalidate>
    <Field.Group>
      <Field.Field data-invalid={$formErrors.username?.length ? true : undefined}>
        <Field.Label for="username-{id}">{usernameLabel}</Field.Label>
        <Input
          id="username-{id}"
          type="text"
          placeholder={usernamePlaceholder}
          name="username"
          autocomplete="username"
          autocorrect="off"
          autocapitalize="none"
          spellcheck="false"
          enterkeyhint="next"
          required
          aria-invalid={$formErrors.username?.length ? "true" : undefined}
          aria-describedby={$formErrors.username?.length ? `username-${id}-error` : undefined}
          bind:value={$formState.username}
        />
        {#if $formErrors.username?.length}
          <Field.Error id="username-{id}-error">
            {#each ($formErrors.username ?? []).filter(Boolean) as message (message)}
              <span class="block">{message}</span>
            {/each}
          </Field.Error>
        {/if}
      </Field.Field>

      <Field.Field data-invalid={$formErrors.password?.length ? true : undefined}>
        <Field.Label for="password-{id}">Password</Field.Label>
        <Input
          id="password-{id}"
          type="password"
          name="password"
          autocomplete="current-password"
          enterkeyhint="done"
          required
          aria-invalid={$formErrors.password?.length ? "true" : undefined}
          aria-describedby={$formErrors.password?.length ? `password-${id}-error` : undefined}
          bind:value={$formState.password}
        />
        {#if $formErrors.password?.length}
          <Field.Error id="password-{id}-error">
            {#each ($formErrors.password ?? []).filter(Boolean) as message (message)}
              <span class="block">{message}</span>
            {/each}
          </Field.Error>
        {/if}
      </Field.Field>

      <Field.Field>
        {#if error}
          <Field.Error>{error}</Field.Error>
        {/if}
        <Button type="submit" class="w-full" disabled={loading}>
          {#if loading}<Spinner data-icon="inline-start" aria-hidden="true" />{/if}
          {loading ? loadingText : buttonText}
        </Button>
      </Field.Field>
    </Field.Group>
  </form>
</div>
