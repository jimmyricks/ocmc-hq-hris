import createClient from "openapi-fetch";
import { apiFetch } from "$lib/api/index.js";
import type { paths } from "./generated";

export const typedApi = createClient<paths>({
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
