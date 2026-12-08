import createClient from "openapi-fetch";
import { ApiError, apiFetch } from "$lib/api/index.js";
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
    const body = input.body ? await input.clone().text() : undefined;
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
    const detail = result.error as { message?: string; detail?: unknown } | undefined;
    const message = detail?.message ?? `Request failed with status ${result.response.status}`;
    throw new ApiError(message, result.response.status, detail);
  }
  return result.data as T;
}
