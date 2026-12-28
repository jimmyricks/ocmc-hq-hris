<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import * as Field from "$lib/components/ui/field/index.js";
  import * as Alert from "$lib/components/ui/alert/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { Input } from "$lib/components/ui/input/index.js";
  import { afterNavigate, replaceState } from "$app/navigation";
  import { defaults, superForm } from "sveltekit-superforms/client";
  import { zod4Client } from "sveltekit-superforms/adapters";
  import { registerSchema } from "$lib/schemas/auth";
  import { registerAccount, validateInvite } from "$lib/api/auth";

  const id = $props.id();
  let token = $state("");
  let invitedEmail = $state("");
  let emailInput = $state("");
  let emailError = $state("");
  let phase = $state<"loading" | "invalid" | "form" | "submitted">("loading");
  let invalidMessage = $state("");
  let serverError = $state("");
  let submitting = $state(false);
  let showPassword = $state(false);

  const registerAdapter = zod4Client(registerSchema);
  const registrationForm = superForm(
    defaults({ username: "", full_name: "", password: "" }, registerAdapter),
    {
      SPA: true,
      id: "registration-form",
      validators: registerAdapter,
      validationMethod: "onsubmit",
      onUpdate: async ({ form }) => {
        if (form.valid) await submitRegistration(form.data);
      },
    },
  );
  const { form, errors, enhance } = registrationForm;

  function tokenFromHash() {
    const params = new URLSearchParams(window.location.hash.replace(/^#/, ""));
    return params.get("token") ?? "";
  }

  const TOKEN_STORAGE_KEY = "oc-register-invite-token";

  function storedToken() {
    try {
      return sessionStorage.getItem(TOKEN_STORAGE_KEY) ?? "";
    } catch {
      return "";
    }
  }

  function rememberToken(value: string) {
    try {
      sessionStorage.setItem(TOKEN_STORAGE_KEY, value);
    } catch {
      // Storage unavailable; the form still works until a reload.
    }
  }

  function forgetToken() {
    try {
      sessionStorage.removeItem(TOKEN_STORAGE_KEY);
    } catch {
      // Nothing to clean up.
    }
  }

  function readAndStripToken() {
    const value = tokenFromHash();
    if (value) rememberToken(value);
    const cleanUrl = `${window.location.pathname}${window.location.search}`;
    setTimeout(() => replaceState(cleanUrl, {}), 0);
    return value;
  }

  let initialTokenRead = false;
  afterNavigate(() => {
    const hasToken = Boolean(tokenFromHash());
    if (initialTokenRead && !hasToken) return;
    initialTokenRead = true;
    void initializeRegistration();
  });

  async function initializeRegistration() {
    token = readAndStripToken() || storedToken();
    if (!token) {
      invalidMessage = "This invitation link is incomplete. Open the original invitation and use its full link.";
      phase = "invalid";
      return;
    }
    try {
      const result = await validateInvite(token);
      invitedEmail = result.email ?? "";
      phase = "form";
    } catch (error) {
      invalidMessage =
        error instanceof Error && error.message
          ? error.message
          : "This invitation link is invalid or expired. Contact an administrator for a new invitation.";
      phase = "invalid";
    }
  }

  async function submitRegistration(data: { username: string; full_name: string; password: string }) {
    serverError = "";
    emailError = "";
    let email: string | undefined;
    if (!invitedEmail) {
      const value = emailInput.trim();
      if (!value || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) {
        emailError = "Enter a valid email address.";
        return;
      }
      email = value;
    }
    submitting = true;
    try {
      await registerAccount({ invite_token: token, ...(email ? { email } : {}), ...data });
      forgetToken();
      phase = "submitted";
    } catch (error) {
      serverError = error instanceof Error ? error.message : "Registration could not be completed.";
    } finally {
      submitting = false;
    }
  }
</script>

<div class="flex min-h-dvh items-center justify-center bg-muted p-4">
  <Card.Root role="region" class="w-full max-w-md py-0" aria-labelledby="register-title">
    <div class="gap-5 p-6">
      <div>
        <h1 id="register-title" class="text-2xl font-semibold text-foreground">Create your account</h1>
        <p class="mt-2 text-sm text-foreground/70">Use your invitation to register for OC HQ.</p>
      </div>

      {#if phase === "loading"}
        <p class="text-sm text-foreground/70" role="status">Checking your invitation...</p>
      {:else if phase === "invalid"}
        <Alert.Root variant="destructive">{invalidMessage}</Alert.Root>
        <Button variant="default" href="/login">Back to sign in</Button>
      {:else if phase === "submitted"}
        <div class="space-y-4">
          <Alert.Root variant="success" role="status">
            Your registration was submitted. An administrator will review it. Once approved, sign in with your email or username and password.
          </Alert.Root>
          <Button variant="outline" class="w-full" href="/login">Back to sign in</Button>
        </div>
      {:else}
        {#if invitedEmail}
          <div class="rounded-lg border border-border bg-muted/60 p-3">
            <span class="block label/70">Invited email</span>
            <span class="mt-1 block text-base font-medium text-foreground">{invitedEmail}</span>
          </div>
        {/if}

        <form method="POST" action="/register" use:enhance aria-labelledby="register-title" novalidate>
          <div class="flex min-w-0 flex-col gap-4">
            {#if !invitedEmail}
              <Field.Field>
                <Field.Label for="email-{id}">Email</Field.Label>
                <Input
                  id="email-{id}"
                  type="email"
                  autocomplete="email"
                  required
                  aria-invalid={emailError ? "true" : undefined}
                  bind:value={emailInput}
                />
                {#if emailError}
                  <Field.Error>{emailError}</Field.Error>
                {/if}
              </Field.Field>
            {/if}
            <Field.Field>
              <Field.Label for="username-{id}">Username</Field.Label>
              <Input
                id="username-{id}"
                type="text"
                name="username"
                autocomplete="username"
                autocorrect="off"
                autocapitalize="none"
                spellcheck="false"
                minlength={3}
                maxlength={100}
                required
                aria-invalid={$errors.username?.length ? "true" : undefined}
                bind:value={$form.username}
              />
              {#each ($errors.username ?? []).filter(Boolean) as message}
                <Field.Error>{message}</Field.Error>
              {/each}
            </Field.Field>

            <Field.Field>
              <Field.Label for="full-name-{id}">Full name</Field.Label>
              <Input
                id="full-name-{id}"
                type="text"
                name="full_name"
                autocomplete="name"
                maxlength={255}
                required
                aria-invalid={$errors.full_name?.length ? "true" : undefined}
                bind:value={$form.full_name}
              />
              {#each ($errors.full_name ?? []).filter(Boolean) as message}
                <Field.Error>{message}</Field.Error>
              {/each}
            </Field.Field>

            <Field.Field>
              <Field.Label for="password-{id}">Password</Field.Label>
              <div class="inline-flex items-stretch w-full">
                <Input
                  id="password-{id}"
                  type={showPassword ? "text" : "password"}
                  class="-ml-px rounded-none first:ml-0 first:rounded-s-lg last:rounded-e-lg"
                  name="password"
                  autocomplete="new-password"
                  minlength={12}
                  maxlength={128}
                  required
                  aria-invalid={$errors.password?.length ? "true" : undefined}
                  aria-describedby="password-help-{id}"
                  bind:value={$form.password}
                />
                <Button variant="outline"
                  type="button"
                  class="-ml-px rounded-none first:ml-0 first:rounded-s-lg last:rounded-e-lg"
                  aria-pressed={showPassword}
                  onclick={() => (showPassword = !showPassword)}
                >{showPassword ? "Hide" : "Show"}</Button>
              </div>
              <p id="password-help-{id}" class="m-0 text-sm text-foreground/60">Use 12 to 128 characters. Do not use your username.</p>
              {#each ($errors.password ?? []).filter(Boolean) as message}
                <Field.Error>{message}</Field.Error>
              {/each}
            </Field.Field>

            {#if serverError}
              <Field.Error>{serverError}</Field.Error>
            {/if}
            <Button type="submit" class="w-full" disabled={submitting}>
              {submitting ? "Submitting..." : "Submit for approval"}
            </Button>
          </div>
        </form>
      {/if}
    </div>
  </Card.Root>
</div>
