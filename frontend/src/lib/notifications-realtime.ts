import { browser } from "$app/environment";
import { getToken } from "$lib/auth";
import { refreshAccessToken } from "$lib/api/index";

type RealtimeOptions = {
  onInvalidate: (entity: string | null) => void;
  onInterrupted?: () => void;
};

const RETRY_MS = 2500;

function parseEvent(block: string): { event: string | null; entity: string | null } {
  let event: string | null = null;
  let entity: string | null = null;
  for (const line of block.split("\n")) {
    if (line.startsWith("event:")) event = line.slice(6).trim();
    if (line.startsWith("data:")) {
      try {
        const data = JSON.parse(line.slice(5).trim());
        if (typeof data?.entity === "string") entity = data.entity;
      } catch {
        // Ignore malformed data frames; the event type still applies.
      }
    }
  }
  return { event, entity };
}

async function readStream(
  response: Response,
  signal: AbortSignal,
  onInvalidate: (entity: string | null) => void,
): Promise<"closed" | "eof"> {
  if (!response.body) return "eof";
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let serverClosed = false;

  const abort = () => void reader.cancel().catch(() => {});
  signal.addEventListener("abort", abort, { once: true });
  try {
    while (!signal.aborted) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const blocks = buffer.split("\n\n");
      buffer = blocks.pop() ?? "";
      for (const block of blocks) {
        const { event, entity } = parseEvent(block);
        if (event === "invalidate") onInvalidate(entity);
        if (event === "close") serverClosed = true;
      }
    }
    // Flush any multi-byte code point the stream split across the final chunks.
    buffer += decoder.decode();
  } finally {
    signal.removeEventListener("abort", abort);
    reader.releaseLock();
  }
  return serverClosed ? "closed" : "eof";
}

export function startNotificationRealtime(options: RealtimeOptions): () => void {
  if (!browser) return () => {};
  const controller = new AbortController();
  let stopped = false;

  const stop = () => {
    stopped = true;
    controller.abort();
  };

  void (async () => {
    // The first connect of a session is not a reconnect: pages fetch fresh
    // data when they mount, so reconciling here would only double every
    // initial query. Reconcile on later connects, where events may have
    // been missed while the stream was down.
    let hasConnected = false;
    while (!stopped) {
      try {
        let token = getToken();
        if (!token) token = await refreshAccessToken();
        if (!token || stopped) return;

        let response = await fetch("/api/notifications/stream", {
          headers: { Authorization: `Bearer ${token}`, Accept: "text/event-stream" },
          credentials: "include",
          cache: "no-store",
          signal: controller.signal,
        });
        if (response.status === 401) {
          token = await refreshAccessToken();
          if (!token || stopped) return;
          response = await fetch("/api/notifications/stream", {
            headers: { Authorization: `Bearer ${token}`, Accept: "text/event-stream" },
            credentials: "include",
            cache: "no-store",
            signal: controller.signal,
          });
        }
        if (!response.ok) throw new Error(`Notification stream failed (${response.status})`);

        // Reconnecting clients always reconcile with the durable inbox.
        if (hasConnected) options.onInvalidate(null);
        hasConnected = true;
        const ending = await readStream(response, controller.signal, options.onInvalidate);
        if (stopped) return;
        if (ending === "closed") {
          await refreshAccessToken();
          continue;
        }
      } catch (error) {
        if (stopped || controller.signal.aborted) return;
        options.onInterrupted?.();
      }
      await new Promise((resolve) => setTimeout(resolve, RETRY_MS));
    }
  })();

  return stop;
}
