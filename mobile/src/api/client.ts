import createClient from "openapi-fetch";
import { API_BASE_URL } from "./config";
import type { paths } from "./schema";

// The 15-minute access token lives in memory only, same as the web app.
// The refresh token is an httponly cookie held by the native networking
// stack; /api/auth/refresh rotates it for a new access token.
let accessToken: string | null = null;
let refreshPromise: Promise<boolean> | null = null;
let onSessionExpired: (() => void) | null = null;

export function getAccessToken(): string | null {
  return accessToken;
}

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

export function setSessionExpiredHandler(handler: (() => void) | null): void {
  onSessionExpired = handler;
}

const AUTH_PATHS = ["/api/auth/login", "/api/auth/refresh", "/api/auth/logout", "/api/auth/boot", "/api/auth/register"];

function isAuthPath(pathname: string): boolean {
  return AUTH_PATHS.some((p) => pathname.startsWith(p));
}

export async function refreshAccessToken(): Promise<boolean> {
  if (refreshPromise) return refreshPromise;

  refreshPromise = (async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/auth/refresh`, {
        method: "POST",
        credentials: "include",
      });
      if (!res.ok) return false;
      const json = (await res.json()) as { access_token?: string };
      if (!json.access_token) return false;
      accessToken = json.access_token;
      return true;
    } catch {
      return false;
    } finally {
      refreshPromise = null;
    }
  })();

  return refreshPromise;
}

export const apiClient = createClient<paths>({
  baseUrl: API_BASE_URL,
  fetch: async (input: Request) => {
    const retryRequest = input.clone();
    const send = (token: string | null, request: Request) => {
      const headers = new Headers(request.headers);
      if (token) headers.set("Authorization", `Bearer ${token}`);
      return fetch(request.url, {
        method: request.method,
        headers,
        body: (request as Request & { _bodyInit?: BodyInit | null })._bodyInit ?? request.body,
        signal: request.signal,
      });
    };

    let response = await send(accessToken, input);
    if (response.status === 401) {
      const pathname = new URL(input.url).pathname;
      if (!isAuthPath(pathname)) {
        if (await refreshAccessToken()) {
          response = await send(accessToken, retryRequest);
        } else {
          onSessionExpired?.();
        }
      }
    }
    return response;
  },
});

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public detail?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export function unwrap<T>(result: {
  data?: T;
  error?: unknown;
  response: Response;
}): T {
  if (result.error !== undefined || !result.response.ok) {
    const detail = result.error as { detail?: unknown; message?: string } | undefined;
    const base =
      (typeof detail?.detail === "string" ? detail.detail : undefined) ??
      detail?.message ??
      `Request failed with status ${result.response.status}`;
    throw new ApiError(base, result.response.status, detail);
  }
  return result.data as T;
}
