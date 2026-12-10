import createClient from "openapi-fetch";
import { ApiError, apiFetch, formatDetails } from "$lib/api/index.js";
import type { paths } from "./schema";

export const apiClient = createClient<paths>({
  baseUrl: "",
  credentials: "include",
  fetch: async (input: Request) => {
    const url = new URL(
      input.url,
      typeof location === "undefined" ? "http://localhost" : location.origin,
    );
    // Preserve a replayable body for apiFetch's token-refresh retry.
    // Do not gate on input.body: the Request stream getter is unreliable
    // across browsers (Safari can report null even when a body exists),
    // which silently drops JSON bodies. clone().text() reads the bytes either way.
    let body: string | undefined;
    if (input.method !== "GET" && input.method !== "HEAD") {
      const text = await input.clone().text();
      body = text || undefined;
    }
    return apiFetch(`${url.pathname}${url.search}`, {
      method: input.method,
      headers: input.headers,
      body,
      signal: input.signal,
    });
  },
});

export function unwrap<T>(result: { data?: T; error?: unknown; response: Response }): T {
  if (result.error !== undefined || !result.response.ok) {
    const detail = result.error as
      | { message?: string; detail?: unknown; details?: unknown; errors?: unknown }
      | undefined;
    const base =
      detail?.message ??
      (typeof detail?.detail === "string" ? detail.detail : undefined) ??
      `Request failed with status ${result.response.status}`;
    const suffix = detail ? formatDetails(detail as Record<string, any>) : "";
    const message =
      base === "Validation error" && suffix
        ? suffix
        : suffix
          ? `${base} (${suffix})`
          : base;
    throw new ApiError(message, result.response.status, detail);
  }
  return result.data as T;
}
