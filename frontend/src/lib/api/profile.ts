import { apiClient, unwrap } from "./client";
import { apiFetch } from "$lib/api/index.js";
import type { components } from "./schema";

export interface Profile {
  id: string;
  username: string;
  email: string;
  full_name: string;
  nickname?: string | null;
  first_name?: string | null;
  last_name?: string | null;
  contact_number?: string | null;
  department?: string | null;
  site?: string | null;
  employee_id?: string | null;
  is_active?: boolean;
  is_superuser?: boolean;
  roles?: string[];
  avatar_url?: string | null;
}

export type ProfileUpdateBody = components["schemas"]["ProfileUpdate"];
export type PasswordUpdateBody = components["schemas"]["PasswordUpdate"];

export async function getProfile(): Promise<Profile> {
  const result = (await apiClient.GET("/api/profile").then(unwrap)) as {
    data?: Profile;
  };
  return result.data as Profile;
}

export async function updateProfile(body: ProfileUpdateBody): Promise<Profile> {
  const result = (await apiClient
    .PUT("/api/profile", { body })
    .then(unwrap)) as { data?: Profile };
  return result.data as Profile;
}

export async function updatePassword(body: PasswordUpdateBody): Promise<void> {
  await apiClient.PUT("/api/profile/password", { body }).then(unwrap);
}

// Endpoint is not implemented on the backend yet. The UI already calls this so
// wiring up `POST /api/profile/avatar` (multipart field `file`) is all that's
// needed once the backend is ready.
export async function uploadAvatar(file: File): Promise<{ avatar_url?: string }> {
  const form = new FormData();
  form.append("file", file);
  const res = await apiFetch("/api/profile/avatar", {
    method: "POST",
    body: form,
  });
  const json = (await res.json().catch(() => ({}))) as Record<string, any>;
  if (!res.ok || json.status === "error") {
    throw new Error(
      json.message ||
        (typeof json.detail === "string" ? json.detail : undefined) ||
        "Could not upload photo",
    );
  }
  return (json.data ?? json) as { avatar_url?: string };
}
