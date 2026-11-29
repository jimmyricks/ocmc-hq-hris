<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import { Input } from "$lib/components/ui/input/index.js";
  import {
    FieldGroup,
    Field,
    FieldLabel,
    FieldDescription,
    FieldError,
  } from "$lib/components/ui/field/index.js";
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
    usernameLabel = "Username",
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

<Card.Root class="mx-auto w-full max-w-sm">
  <Card.Header>
    <Card.Title class="text-2xl">Login</Card.Title>
    <Card.Description>Enter your username and password.</Card.Description>
  </Card.Header>
  <Card.Content>
    <form
      method="POST"
      data-hydrated={hydrated ? "true" : undefined}
      use:formEnhance
    >
      <FieldGroup>
        <Field>
          <FieldLabel for="username-{id}">{usernameLabel}</FieldLabel>
          <Input
            id="username-{id}"
            type="text"
            placeholder={usernamePlaceholder}
            name="username"
            autocomplete="username"
            autocapitalize="none"
            spellcheck="false"
            required
            aria-invalid={$formErrors.username?.length ? "true" : undefined}
            bind:value={$formState.username}
          />
          <FieldError
            errors={($formErrors.username ?? []).map((message) => ({
              message,
            }))}
          />
        </Field>
        <Field>
          <div class="flex items-center">
            <FieldLabel for="password-{id}">Password</FieldLabel>
            <a href="##" class="ms-auto inline-block text-sm underline">
              Forgot your password?
            </a>
          </div>
          <Input
            id="password-{id}"
            type="password"
            name="password"
            autocomplete="current-password"
            required
            aria-invalid={$formErrors.password?.length ? "true" : undefined}
            bind:value={$formState.password}
          />
          <FieldError
            errors={($formErrors.password ?? []).map((message) => ({
              message,
            }))}
          />
        </Field>
        <Field>
          <FieldError errors={error ? [{ message: error }] : []} />
          <button
            type="submit"
            class="btn btn-primary btn-sm w-full"
            disabled={loading}
          >
            {loading ? loadingText : buttonText}
          </button>
        </Field>
      </FieldGroup>
    </form>
  </Card.Content>
</Card.Root>
