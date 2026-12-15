<script lang="ts">
  import { updatePassword } from "$lib/api/profile.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import * as Card from "$lib/components/ui/card/index.js";
  import * as Field from "$lib/components/ui/field/index.js";
  import { Input } from "$lib/components/ui/input/index.js";
  import { toast } from "svelte-sonner";
  import { goto } from "$app/navigation";
  import KeyRoundIcon from "@lucide/svelte/icons/key-round";
  import ShieldCheckIcon from "@lucide/svelte/icons/shield-check";

  const MIN_PASSWORD_LENGTH = 12;

  let currentPassword = $state("");
  let newPassword = $state("");
  let confirmPassword = $state("");
  let saving = $state(false);

  const mismatch = $derived(
    confirmPassword.length > 0 && newPassword !== confirmPassword,
  );
  const tooShort = $derived(
    newPassword.length > 0 && newPassword.length < MIN_PASSWORD_LENGTH,
  );
  const canSubmit = $derived(
    currentPassword.length > 0 &&
      newPassword.length >= MIN_PASSWORD_LENGTH &&
      newPassword === confirmPassword &&
      !saving,
  );

  async function changePassword() {
    if (!canSubmit) return;
    saving = true;
    try {
      await updatePassword({
        current_password: currentPassword,
        new_password: newPassword,
        confirm_password: confirmPassword,
      });
      toast.success("Password updated. Please sign in again.");
      // The backend revokes all sessions on password change.
      window.setTimeout(() => goto("/login"), 800);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not update password.");
    } finally {
      saving = false;
    }
  }
</script>

<Card.Root>
  <Card.Header>
    <div class="flex items-center gap-2.5">
      <KeyRoundIcon class="size-5 text-primary" aria-hidden="true" />
      <Card.Title>Password</Card.Title>
    </div>
    <Card.Description>
      Change the password you use to sign in. All other sessions will be signed out.
    </Card.Description>
  </Card.Header>
  <Card.Content>
    <Field.FieldGroup>
      <div class="grid gap-4 sm:max-w-md">
        <Field.Field>
          <Field.Label for="current-password">Current password</Field.Label>
          <Input
            id="current-password"
            type="password"
            bind:value={currentPassword}
            autocomplete="current-password"
          />
        </Field.Field>
        <Field.Field data-invalid={tooShort || undefined}>
          <Field.Label for="new-password">New password</Field.Label>
          <Input
            id="new-password"
            type="password"
            bind:value={newPassword}
            autocomplete="new-password"
            aria-invalid={tooShort || undefined}
          />
          <Field.Description>
            At least {MIN_PASSWORD_LENGTH} characters.
          </Field.Description>
        </Field.Field>
        <Field.Field data-invalid={mismatch || undefined}>
          <Field.Label for="confirm-password">Confirm new password</Field.Label>
          <Input
            id="confirm-password"
            type="password"
            bind:value={confirmPassword}
            autocomplete="new-password"
            aria-invalid={mismatch || undefined}
          />
          {#if mismatch}
            <Field.Error>Passwords do not match.</Field.Error>
          {/if}
        </Field.Field>
      </div>
    </Field.FieldGroup>
  </Card.Content>
  <Card.Footer class="justify-between gap-3">
    <p class="flex items-center gap-1.5 text-sm text-muted-foreground">
      <ShieldCheckIcon class="size-4" aria-hidden="true" />
      Changing your password signs out all devices.
    </p>
    <Button onclick={changePassword} disabled={!canSubmit}>
      {#if saving}
        <span
          class="inline-block size-4 animate-spin rounded-full border-2 border-current border-t-transparent"
          aria-hidden="true"
        ></span>
        Updating…
      {:else}
        Update password
      {/if}
    </Button>
  </Card.Footer>
</Card.Root>
