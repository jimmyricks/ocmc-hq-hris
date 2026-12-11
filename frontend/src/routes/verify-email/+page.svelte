<script lang="ts">
  import { onDestroy } from "svelte";
  import { afterNavigate, replaceState } from "$app/navigation";
  import { resendVerification, verifyEmail } from "$lib/api/auth";
  import { ApiError } from "$lib/api/index.js";

  let token = $state("");
  let missingToken = $state(false);
  let mounted = $state(false);
  let verifying = $state(false);
  let resending = $state(false);
  let success = $state(false);
  let conflict = $state(false);
  let errorMessage = $state("");
  let resendMessage = $state("");
  let countdown = $state(0);
  let timer: ReturnType<typeof setInterval> | null = null;

  const VERIFIED_AT_KEY = "oc:email-verified-at";
  const VERIFIED_COPY_WINDOW_MS = 10 * 60 * 1000;

  function tokenFromHash() {
    const params = new URLSearchParams(window.location.hash.replace(/^#/, ""));
    return params.get("token") ?? "";
  }

  function readAndStripToken() {
    const value = tokenFromHash();
    if (value) sessionStorage.removeItem(VERIFIED_AT_KEY);
    const cleanUrl = `${window.location.pathname}${window.location.search}`;
    setTimeout(() => replaceState(cleanUrl, {}), 0);
    return value;
  }

  function recentlyVerified() {
    const verifiedAt = Number(sessionStorage.getItem(VERIFIED_AT_KEY) ?? 0);
    return verifiedAt > 0 && Date.now() - verifiedAt < VERIFIED_COPY_WINDOW_MS;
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
    token = readAndStripToken();
    if (!token && recentlyVerified()) {
      success = true;
    } else {
      missingToken = !token;
    }
    mounted = true;
  });

  onDestroy(() => {
    if (timer) clearInterval(timer);
  });

  async function verify() {
    if (!token || verifying) return;
    verifying = true;
    errorMessage = "";
    conflict = false;
    try {
      await verifyEmail(token);
      sessionStorage.setItem(VERIFIED_AT_KEY, String(Date.now()));
      success = true;
    } catch (error) {
      if (error instanceof ApiError && error.status === 409) {
        conflict = true;
      } else {
        errorMessage = "This verification link is invalid, expired, or has already been used.";
      }
    } finally {
      verifying = false;
    }
  }

  async function resend() {
    if (!token || countdown > 0 || resending) return;
    resending = true;
    resendMessage = "";
    errorMessage = "";
    try {
      await resendVerification(token);
      resendMessage = "If this link is still associated with a pending registration, we sent a new email.";
      startCountdown(60);
    } catch (error) {
      if (error instanceof ApiError && typeof error.details?.retry_after === "number") {
        startCountdown(error.details.retry_after);
      }
      errorMessage = error instanceof Error ? error.message : "The verification email could not be sent.";
    } finally {
      resending = false;
    }
  }
</script>

<div class="flex min-h-dvh items-center justify-center bg-base-200 p-4">
  <section class="card w-full max-w-md bg-base-100 shadow-sm" aria-labelledby="verify-title">
    <div class="card-body gap-5 p-6">
      <div>
        <h1 id="verify-title" class="text-2xl font-semibold text-base-content">Verify your email</h1>
        <p class="mt-2 text-sm text-base-content/70">Confirm your email address to finish creating your account.</p>
      </div>

      {#if !mounted}
        <p class="text-sm text-base-content/70" role="status">Loading...</p>
      {:else if missingToken}
        <div class="alert alert-error text-sm" role="alert">
          This verification link is incomplete. Open the original verification email and use its full link.
        </div>
        <a class="btn btn-outline btn-primary" href="/login">Back to sign in</a>
      {:else if success}
        <div class="alert alert-success text-sm" role="status">
          Your email has been verified and your account was created. An administrator still needs to assign your role.
        </div>
        <a class="btn btn-primary w-full" href="/login">Sign in</a>
      {:else if conflict}
        <div class="alert alert-warning text-sm" role="alert">
          That username or email is already taken. Your invitation was not consumed. Use your original invitation link to register again with a different username.
        </div>
        <a class="btn btn-outline w-full" href="/login">Back to sign in</a>
      {:else}
        {#if errorMessage}
          <div class="alert alert-error text-sm" role="alert">
            <div>
              <p>{errorMessage}</p>
              <p class="mt-1">If you already verified, you can sign in.</p>
            </div>
          </div>
        {/if}
        {#if resendMessage}
          <p class="text-sm text-success" role="status">{resendMessage}</p>
        {/if}
        <form method="POST" action="/verify-email" onsubmit={(event) => { event.preventDefault(); void verify(); }}>
          <button type="submit" class="btn btn-primary w-full" disabled={verifying}>
            {verifying ? "Verifying..." : "Verify email"}
          </button>
        </form>
        <div class="grid gap-2">
          <button type="button" class="btn btn-outline w-full" onclick={resend} disabled={resending || countdown > 0}>
            {#if countdown > 0}
              Resend available in {countdown}s
            {:else if resending}
              Sending...
            {:else}
              Resend verification email
            {/if}
          </button>
          <a class="btn btn-ghost w-full" href="/login">Sign in</a>
        </div>
      {/if}
    </div>
  </section>
</div>
