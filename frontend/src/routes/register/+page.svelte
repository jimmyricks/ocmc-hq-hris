<script lang="ts">
  import { onDestroy } from "svelte";
  import { afterNavigate, replaceState } from "$app/navigation";
  import { defaults, superForm } from "sveltekit-superforms/client";
  import { zod4Client } from "sveltekit-superforms/adapters";
  import { registerSchema } from "$lib/schemas/auth";
  import { registerAccount, resendVerification, validateInvite } from "$lib/api/auth";
  import { ApiError } from "$lib/api/index.js";

  const id = $props.id();
  let token = $state("");
  let invitedEmail = $state("");
  let emailInput = $state("");
  let emailError = $state("");
  let phase = $state<"loading" | "invalid" | "form" | "sent">("loading");
  let incompleteLink = $state(false);
  let serverError = $state("");
  let submitting = $state(false);
  let resending = $state(false);
  let resendMessage = $state("");
  let countdown = $state(0);
  let showPassword = $state(false);
  let initialEmailSent = $state(true);
  let timer: ReturnType<typeof setInterval> | null = null;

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

  function startCountdown(seconds: number) {
    countdown = Math.max(0, Math.ceil(seconds));
    if (timer) clearInterval(timer);
    timer = setInterval(() => {
      countdown -= 1;
      if (countdown <= 0 && timer) {
        clearInterval(timer);
        timer = null;
        countdown = 0;
      }
    }, 1000);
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
      incompleteLink = true;
      phase = "invalid";
      return;
    }
    try {
      const result = await validateInvite(token);
      invitedEmail = result.email ?? "";
      phase = "form";
    } catch {
      phase = "invalid";
    }
  }

  onDestroy(() => {
    if (timer) clearInterval(timer);
  });

  async function submitRegistration(data: { username: string; full_name: string; password: string }) {
    serverError = "";
    emailError = "";
    resendMessage = "";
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
      initialEmailSent = true;
      phase = "sent";
      startCountdown(60);
    } catch (error) {
      if (error instanceof ApiError && error.status === 503) {
        initialEmailSent = false;
        phase = "sent";
        startCountdown(60);
      } else {
        serverError = error instanceof Error ? error.message : "Registration could not be completed.";
      }
    } finally {
      submitting = false;
    }
  }

  async function resend() {
    if (!token || countdown > 0 || resending) return;
    resending = true;
    resendMessage = "";
    serverError = "";
    try {
      await resendVerification(token);
      resendMessage = "If this link is still associated with a pending registration, we sent a new email.";
      startCountdown(60);
    } catch (error) {
      if (error instanceof ApiError && typeof error.details?.retry_after === "number") {
        startCountdown(error.details.retry_after);
      }
      serverError = error instanceof Error ? error.message : "The email could not be sent.";
    } finally {
      resending = false;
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
        <div class="alert alert-error text-sm" role="alert">
          {#if incompleteLink}
            This invitation link is incomplete. Open the original invitation email and use its full link.
          {:else}
            This invitation link is invalid or expired. Contact an administrator for a new invitation.
          {/if}
        </div>
        <a class="btn btn-outline btn-primary" href="/login">Back to sign in</a>
      {:else if phase === "sent"}
        <div class="space-y-4">
          {#if initialEmailSent}
            <div class="alert alert-success text-sm" role="status">
              Check your email for a verification link. Your account is not created until you open that link and select Verify email.
            </div>
          {:else}
            <div class="alert alert-warning text-sm" role="alert">
              Your registration was saved, but the verification email could not be sent yet. Use resend when it becomes available.
            </div>
          {/if}
          {#if resendMessage}
            <p class="text-sm text-success" role="status">{resendMessage}</p>
          {/if}
          {#if serverError}
            <p class="text-sm text-error" role="alert">{serverError}</p>
          {/if}
          <button type="button" class="btn btn-outline w-full" onclick={resend} disabled={resending || countdown > 0}>
            {#if countdown > 0}
              Resend available in {countdown}s
            {:else if resending}
              Sending...
            {:else}
              Resend verification email
            {/if}
          </button>
          <a class="btn btn-ghost w-full" href="/login">Back to sign in</a>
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
              {submitting ? "Creating registration..." : "Continue"}
            </button>
          </div>
        </form>
      {/if}
    </div>
  </section>
</div>
