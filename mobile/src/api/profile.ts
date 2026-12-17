import { apiClient, unwrap } from "./client";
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
  const result = await apiClient.GET("/api/profile").then(unwrap);
  return (result as { data?: Profile }).data as Profile;
}

export async function updateProfile(body: ProfileUpdateBody): Promise<Profile> {
  const result = await apiClient.PUT("/api/profile", { body }).then(unwrap);
  return (result as { data?: Profile }).data as Profile;
}

export async function updatePassword(body: PasswordUpdateBody): Promise<void> {
  await apiClient.PUT("/api/profile/password", { body }).then(unwrap);
}

export interface AvatarUploadAsset {
  uri: string;
  fileName?: string | null;
  mimeType?: string | null;
}

export async function uploadProfileAvatar(asset: AvatarUploadAsset): Promise<Profile> {
  const formData = new FormData();
  const filename = asset.fileName || `profile-${Date.now()}.jpg`;
  formData.append(
    "file",
    {
      uri: asset.uri,
      name: filename,
      type: asset.mimeType || "image/jpeg",
    } as unknown as Blob,
  );
  const result = await apiClient.POST("/api/profile/avatar", {
    body: formData as unknown as components["schemas"]["Body_upload_profile_avatar_api_profile_avatar_post"],
  }).then(unwrap);
  return (result as { data?: Profile }).data as Profile;
}

export async function deleteProfileAvatar(): Promise<Profile> {
  const result = await apiClient.DELETE("/api/profile/avatar").then(unwrap);
  return (result as { data?: Profile }).data as Profile;
}
