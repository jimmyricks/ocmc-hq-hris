import * as Sentry from "@sentry/sveltekit";
import { env } from "$env/dynamic/private";

const dsn = env.SENTRY_DSN ?? "";

if (dsn) {
  Sentry.init({
    dsn,
    environment: env.SENTRY_ENVIRONMENT ?? "local",
    enabled: true,
    beforeSend(event) {
      event.user = undefined;
      event.request = undefined;
      event.extra = undefined;
      event.breadcrumbs = [];
      event.contexts = undefined;
      event.tags = undefined;
      event.transaction = undefined;
      event.logentry = undefined;
      if (event.message) event.message = "Application error";
      for (const exception of event.exception?.values ?? []) {
        exception.value = "Application error";
      }
      return event;
    },
  });
}

export const handleError = Sentry.handleErrorWithSentry();
