import { API_BASE_URL } from "./config";
import { ApiError, getAccessToken, setAccessToken } from "./client";
import type { LoginResponse, MeResponse, User } from "./types";

async function parseError(res: Response): Promise<never> {
  let detail: unknown;
  try {
    detail = await res.json();
  } catch {
    detail = undefined;
  }
  const d = detail as { detail?: unknown } | undefined;
  const message =
    (typeof d?.detail === "string" ? d.detail : undefined) ??
    `Request failed with status ${res.status}`;
  throw new ApiError(message, res.status, detail);
}

export async function login(username: string, password: string): Promise<LoginResponse> {
  const body = new URLSearchParams({ username, password });
  const res = await fetch(`${API_BASE_URL}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: body.toString(),
    credentials: "include",
  });
  if (!res.ok) await parseError(res);
  const json = (await res.json()) as LoginResponse;
  setAccessToken(json.access_token);
  return json;
}

export async function fetchMe(): Promise<User> {
  const res = await fetch(`${API_BASE_URL}/api/auth/me`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${getAccessToken() ?? ""}`,
    },
    credentials: "include",
  });
  if (!res.ok) await parseError(res);
  const json = (await res.json()) as MeResponse;
  return json.user;
}

export async function logout(): Promise<void> {
  try {
    await fetch(`${API_BASE_URL}/api/auth/logout`, {
      method: "POST",
      credentials: "include",
    });
  } catch {
    // Best effort: the session may already be gone.
  }
}

