<script lang="ts">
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

  function readAndStripToken() {
    const value = tokenFromHash();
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
    token = readAndStripToken();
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
      phase = "submitted";
    } catch (error) {
      serverError = error instanceof Error ? error.message : "Registration could not be completed.";
    } finally {
      submitting = false;
    }
  }
</script>

<div class="flex min-h-dvh items-center justify-center bg-base-200 p-4">
  <section class="card w-full max-w-md bg-base-100 shadow-sm" aria-labelledby="register-title">
    <div class="card-body gap-5 p-6">
      <div>
        <h1 id="register-title" class="text-2xl font-semibold text-base-content">Create your account</h1>
        <p class="mt-2 text-sm text-base-content/70">Use your invitation to register for OC HQ.</p>
      </div>

      {#if phase === "loading"}
        <p class="text-sm text-base-content/70" role="status">Checking your invitation...</p>
      {:else if phase === "invalid"}
        <div class="alert alert-error text-sm" role="alert">{invalidMessage}</div>
        <a class="btn btn-outline btn-primary" href="/login">Back to sign in</a>
      {:else if phase === "submitted"}
        <div class="space-y-4">
          <div class="alert alert-success text-sm" role="status">
            Your registration was submitted. An administrator will review it. Once approved, sign in with your email or username and password.
          </div>
          <a class="btn btn-outline w-full" href="/login">Back to sign in</a>
        </div>
      {:else}
        {#if invitedEmail}
          <div class="rounded-lg border border-base-300 bg-base-200/60 p-3">
            <span class="block text-sm font-medium text-base-content/70">Invited email</span>
            <span class="mt-1 block text-base font-medium text-base-content">{invitedEmail}</span>
          </div>
        {/if}

        <form method="POST" action="/register" use:enhance aria-labelledby="register-title">
          <div class="flex min-w-0 flex-col gap-4">
            {#if !invitedEmail}
              <div class="fieldset min-w-0">
                <label class="label font-semibold text-base-content" for="email-{id}">Email</label>
                <input
                  id="email-{id}"
                  type="email"
                  class="input input-bordered w-full"
                  autocomplete="email"
                  required
                  aria-invalid={emailError ? "true" : undefined}
                  bind:value={emailInput}
                />
                {#if emailError}
                  <p class="m-0 text-sm text-error">{emailError}</p>
                {/if}
              </div>
            {/if}
            <div class="fieldset min-w-0">
              <label class="label font-semibold text-base-content" for="username-{id}">Username</label>
              <input
                id="username-{id}"
                type="text"
                class="input input-bordered w-full"
                name="username"
                autocomplete="username"
                autocorrect="off"
                autocapitalize="none"
                spellcheck="false"
                minlength="3"
                maxlength="100"
                required
                aria-invalid={$errors.username?.length ? "true" : undefined}
                bind:value={$form.username}
              />
              {#each ($errors.username ?? []).filter(Boolean) as message}
                <p class="m-0 text-sm text-error">{message}</p>
              {/each}
            </div>

            <div class="fieldset min-w-0">
              <label class="label font-semibold text-base-content" for="full-name-{id}">Full name</label>
              <input
                id="full-name-{id}"
                type="text"
                class="input input-bordered w-full"
                name="full_name"
                autocomplete="name"
                maxlength="255"
                required
                aria-invalid={$errors.full_name?.length ? "true" : undefined}
                bind:value={$form.full_name}
              />
              {#each ($errors.full_name ?? []).filter(Boolean) as message}
                <p class="m-0 text-sm text-error">{message}</p>
              {/each}
            </div>

            <div class="fieldset min-w-0">
              <label class="label font-semibold text-base-content" for="password-{id}">Password</label>
              <div class="join w-full">
                <input
                  id="password-{id}"
                  type={showPassword ? "text" : "password"}
                  class="input input-bordered join-item w-full"
                  name="password"
                  autocomplete="new-password"
                  minlength="12"
                  maxlength="128"
                  required
                  aria-invalid={$errors.password?.length ? "true" : undefined}
                  aria-describedby="password-help-{id}"
                  bind:value={$form.password}
                />
                <button
                  type="button"
                  class="btn btn-outline join-item"
                  aria-pressed={showPassword}
                  onclick={() => (showPassword = !showPassword)}
                >{showPassword ? "Hide" : "Show"}</button>
              </div>
              <p id="password-help-{id}" class="m-0 text-sm text-base-content/60">Use 12 to 128 characters. Do not use your username.</p>
              {#each ($errors.password ?? []).filter(Boolean) as message}
                <p class="m-0 text-sm text-error">{message}</p>
              {/each}
            </div>

            {#if serverError}
              <p class="m-0 text-sm text-error" role="alert">{serverError}</p>
            {/if}
            <button type="submit" class="btn btn-primary w-full" disabled={submitting}>
              {submitting ? "Submitting..." : "Submit for approval"}
            </button>
          </div>
        </form>
      {/if}
    </div>
  </section>
</div>
