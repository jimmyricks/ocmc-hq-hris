<script lang="ts">
  import { onMount } from "svelte";
  import { getProfile, updateProfile, uploadAvatar, type Profile } from "$lib/api/profile.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { roleLabel } from "$lib/auth";
  import * as Avatar from "$lib/components/ui/avatar/index.js";
  import { Spinner } from "$lib/components/ui/spinner/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import * as Card from "$lib/components/ui/card/index.js";
  import * as Field from "$lib/components/ui/field/index.js";
  import { Input } from "$lib/components/ui/input/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import { toast } from "svelte-sonner";
  import { cacheUserAvatar } from "$lib/user-avatar-cache.svelte.js";
  import CameraIcon from "@lucide/svelte/icons/camera";
  import CheckIcon from "@lucide/svelte/icons/check";

  const appState = useAppState();

  let profile = $state<Profile | null>(null);
  let loading = $state(true);
  let saving = $state(false);
  let uploadingAvatar = $state(false);

  let fullName = $state("");
  let nickname = $state("");
  let email = $state("");
  let contactNumber = $state("");

  let avatarInput = $state<HTMLInputElement>();
  let avatarPreview = $state<string | null>(null);
  let avatarDirty = $state(false);
  let pendingAvatar = $state<File | null>(null);

  const displayName = $derived(
    profile?.nickname ||
      profile?.full_name ||
      appState.user?.nickname ||
      appState.user?.full_name ||
      appState.user?.username ||
      "Your account",
  );
  const avatarSrc = $derived(avatarPreview ?? profile?.avatar_url ?? appState.user?.avatar_url ?? undefined);
  const initials = $derived(
    (displayName || "U")
      .split(/\s+/)
      .map((part) => part[0])
      .filter(Boolean)
      .slice(0, 2)
      .join("")
      .toUpperCase(),
  );
  const roles = $derived(profile?.roles ?? appState.user?.roles ?? []);
  const dirty = $derived(
    profile !== null &&
      (fullName !== (profile.full_name ?? "") ||
        nickname !== (profile.nickname ?? "") ||
        email !== (profile.email ?? "") ||
        contactNumber !== (profile.contact_number ?? "")),
  );

  const readOnlyFields = $derived(
    [
      { label: "Employee ID", value: profile?.employee_id },
      { label: "Department", value: profile?.department },
      { label: "Site", value: profile?.site },
    ].filter((field) => field.value),
  );

  onMount(async () => {
    try {
      profile = await getProfile();
      fullName = profile.full_name ?? "";
      nickname = profile.nickname ?? "";
      email = profile.email ?? "";
      contactNumber = profile.contact_number ?? "";
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not load profile.");
    } finally {
      loading = false;
    }
  });

  function pickAvatar() {
    avatarInput?.click();
  }

  function onAvatarSelected(event: Event) {
    const input = event.currentTarget as HTMLInputElement;
    const file = input.files?.[0];
    input.value = "";
    if (!file) return;
    if (!file.type.startsWith("image/")) {
      toast.error("Choose an image file for your photo.");
      return;
    }
    if (file.size > 1024 * 1024) {
      toast.error("Photo must be smaller than 1 MB.");
      return;
    }
    pendingAvatar = file;
    avatarPreview = URL.createObjectURL(file);
    avatarDirty = true;
  }

  async function saveAvatar() {
    if (!pendingAvatar || uploadingAvatar) return;
    uploadingAvatar = true;
    try {
      const result = await uploadAvatar(pendingAvatar);
      if (profile) profile.avatar_url = result.avatar_url ?? profile.avatar_url;
      if (appState.user?.id) cacheUserAvatar(appState.user.id, result.avatar_url ?? null);
      if (appState.user) {
        appState.user = { ...appState.user, avatar_url: result.avatar_url ?? appState.user.avatar_url };
      }
      pendingAvatar = null;
      avatarDirty = false;
      if (avatarPreview) URL.revokeObjectURL(avatarPreview);
      avatarPreview = null;
      toast.success("Profile photo updated.");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not upload photo.");
    } finally {
      uploadingAvatar = false;
    }
  }

  async function saveProfile() {
    if (!dirty || saving) return;
    saving = true;
    try {
      const updated = await updateProfile({
        full_name: fullName || null,
        nickname: nickname || null,
        email: email || null,
        contact_number: contactNumber || null,
      });
      profile = updated;
      if (appState.user) {
        appState.user = {
          ...appState.user,
          full_name: updated.full_name ?? appState.user.full_name,
          nickname: updated.nickname ?? appState.user.nickname,
          contact_number: updated.contact_number ?? appState.user.contact_number,
          email: updated.email ?? appState.user.email,
        };
      }
      toast.success("Profile updated.");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not save profile.");
    } finally {
      saving = false;
    }
  }
</script>

{#if loading}
  <Card.Root>
    <Card.Content class="flex flex-col gap-5 p-6">
      <div class="flex items-center gap-4">
        <Skeleton class="size-16 rounded-full" />
        <div class="flex flex-1 flex-col gap-2">
          <Skeleton class="h-5 w-40" />
          <Skeleton class="h-4 w-56" />
        </div>
      </div>
      <Skeleton class="h-10 w-full" />
      <Skeleton class="h-10 w-full" />
      <Skeleton class="h-10 w-2/3" />
    </Card.Content>
  </Card.Root>
{:else}
  <Card.Root>
    <Card.Header class="flex flex-col gap-4 sm:flex-row sm:items-center">
      <div class="flex items-center gap-4">
        <Avatar.Root class="size-16">
          <Avatar.Image src={avatarSrc} alt={displayName} />
          <Avatar.Fallback seed={displayName} class="text-xl font-semibold">{initials}</Avatar.Fallback>
        </Avatar.Root>
        <div class="min-w-0">
          <Card.Title class="truncate">{displayName}</Card.Title>
          <Card.Description class="truncate">{profile?.email || appState.user?.email}</Card.Description>
          {#if roles.length}
            <div class="mt-2 flex flex-wrap gap-1.5">
              {#each roles as role (role)}
                <Badge variant="secondary">{roleLabel(role)}</Badge>
              {/each}
            </div>
          {/if}
        </div>
      </div>
      <div class="flex items-center gap-2 sm:ml-auto">
        {#if avatarDirty}
          <Button onclick={saveAvatar} disabled={uploadingAvatar}>
            {#if uploadingAvatar}
              <Spinner class="size-4" aria-hidden="true" />
              Uploading…
            {:else}
              <CheckIcon data-icon="inline-start" />
              Save photo
            {/if}
          </Button>
        {/if}
        <Button variant="outline" onclick={pickAvatar} disabled={uploadingAvatar}>
          <CameraIcon data-icon="inline-start" />
          Change photo
        </Button>
        <input
          bind:this={avatarInput}
          type="file"
          accept="image/*"
          class="hidden"
          onchange={onAvatarSelected}
        />
      </div>
    </Card.Header>

    <form
      id="profile-account-form"
      class="contents"
      onsubmit={(event) => {
        event.preventDefault();
        void saveProfile();
      }} novalidate>
    <Card.Content class="flex flex-col gap-6">
      <Field.FieldGroup>
        <div class="grid gap-4 sm:grid-cols-2">
          <Field.Field>
            <Field.Label for="profile-username">Username</Field.Label>
            <Input
              id="profile-username"
              value={profile?.username ?? appState.user?.username ?? ""}
              disabled
              autocomplete="off"
            />
          </Field.Field>
          <Field.Field>
            <Field.Label for="profile-full-name">Full name</Field.Label>
            <Input id="profile-full-name" bind:value={fullName} autocomplete="name" />
          </Field.Field>
          <Field.Field>
            <Field.Label for="profile-nickname">Nickname</Field.Label>
            <Input
              id="profile-nickname"
              bind:value={nickname}
              autocomplete="nickname"
              maxlength={100}
              placeholder="What should we call you?"
            />
          </Field.Field>
          <Field.Field>
            <Field.Label for="profile-email">Email</Field.Label>
            <Input id="profile-email" type="email" bind:value={email} autocomplete="email" />
          </Field.Field>
          <Field.Field>
            <Field.Label for="profile-contact">Contact number</Field.Label>
            <Input id="profile-contact" type="tel" bind:value={contactNumber} autocomplete="tel" />
          </Field.Field>
        </div>
      </Field.FieldGroup>

      {#if readOnlyFields.length}
        <dl class="grid gap-x-8 gap-y-4 border-t border-border pt-5 sm:grid-cols-2">
          {#each readOnlyFields as field (field.label)}
            <div class="min-w-0">
              <dt class="text-sm text-muted-foreground">{field.label}</dt>
              <dd class="mt-0.5 truncate text-sm font-medium">{field.value}</dd>
            </div>
          {/each}
        </dl>
      {/if}
    </Card.Content>

    <Card.Footer class="justify-end">
      <Button type="submit" disabled={!dirty || saving}>
        {#if saving}
          <Spinner class="size-4" aria-hidden="true" />
          Saving…
        {:else}
          Save changes
        {/if}
      </Button>
    </Card.Footer>
    </form>
  </Card.Root>
{/if}
