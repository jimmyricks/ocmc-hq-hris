/**
 * Cross-component state sync.
 *
 * Realtime invalidation signals carry the entity that changed (task,
 * payroll_period, ...). This module maps them to the query roots and
 * reference caches that hold copies of the data, then broadcasts an
 * `oc:entity-changed` CustomEvent so pages with hand-managed state can
 * reload without a full refresh.
 */
import { browser } from "$app/environment";
import { invalidateQueryKey } from "$lib/api/query-keys.js";

export const ENTITY_CHANGED_EVENT = "oc:entity-changed";
export const REFCACHE_INVALIDATE_EVENT = "oc:invalidate-refcache";

/** Ask every refCache consumer to drop one key (or everything). */
export function invalidateRefCache(
  key?: "users" | "task_types" | "task_categories" | "projects" | null,
): void {
  if (!browser) return;
  window.dispatchEvent(
    new CustomEvent(REFCACHE_INVALIDATE_EVENT, { detail: key ?? null }),
  );
}

type EntityAction = {
  queries?: string[];
  refCache?: "users" | "task_types" | "task_categories" | "projects";
};

const ENTITY_ACTIONS: Record<string, EntityAction> = {
  task: { queries: ["tasks", "dashboard", "projects"] },
  task_assignment: { queries: ["tasks", "dashboard", "projects"] },
  task_submission: { queries: ["tasks", "dashboard", "projects"] },
  task_approval: { queries: ["tasks", "dashboard", "projects"] },
  task_link: { queries: ["tasks", "dashboard"] },
  oc_comment: { queries: ["tasks", "dashboard"] },
  task_type: { queries: ["tasks"], refCache: "task_types" },
  task_category: { queries: ["tasks"], refCache: "task_categories" },
  project: { queries: ["tasks", "projects", "dashboard"], refCache: "projects" },
  project_member: { queries: ["tasks", "projects", "dashboard"], refCache: "projects" },
  user: { queries: ["tasks"], refCache: "users" },
  payroll_period: { queries: ["payroll", "dashboard"] },
  payroll_run: { queries: ["payroll", "dashboard"] },
  payroll_run_task: { queries: ["payroll", "dashboard"] },
  payslip: { queries: ["payroll", "dashboard"] },
  payroll_employee_profile: { queries: ["payroll", "dashboard"] },
  user_task_rate: { queries: ["payroll", "dashboard"] },
  attendance_record: { queries: ["attendance", "dashboard"] },
  attendance_correction: { queries: ["attendance", "payroll", "dashboard"] },
  time_punch: { queries: ["attendance", "dashboard"] },
  inventory_item: { queries: ["inventory"] },
  inventory_request: { queries: ["inventory"] },
};

const GENERIC_QUERY_ROOTS = [
  "tasks",
  "payroll",
  "attendance",
  "inventory",
  "directory-users",
  "project-assignees",
  "projects",
  "dashboard",
  "planner",
];

/**
 * Invalidate everything affected by one changed entity. Pass null when the
 * cause is unknown (stream reconnect, legacy payload) — then all query roots
 * and reference caches refresh so nothing stays stale.
 */
export function dispatchEntityInvalidation(entity: string | null): void {
  if (!browser) return;
  window.dispatchEvent(
    new CustomEvent(ENTITY_CHANGED_EVENT, { detail: entity }),
  );
  if (!entity) {
    for (const root of GENERIC_QUERY_ROOTS) invalidateQueryKey([root]);
    invalidateRefCache();
    return;
  }
  const action = ENTITY_ACTIONS[entity];
  if (!action) return;
  for (const root of action.queries ?? []) invalidateQueryKey([root]);
  if (action.refCache) invalidateRefCache(action.refCache);
}

/**
 * Subscribe a component to entity changes matching `match`. The handler is
 * debounced so bursts of notifications collapse into one reload. A null
 * entity (stream reconnect, unknown cause) matches every predicate.
 * Returns an unsubscribe function — call it from the component teardown.
 */
export function subscribeEntityInvalidation(
  match: (entity: string) => boolean,
  handler: () => void,
  debounceMs = 300,
): () => void {
  if (!browser) return () => {};
  let timer: ReturnType<typeof setTimeout> | undefined;
  const listener = (event: Event) => {
    const entity = (event as CustomEvent).detail as string | null;
    if (entity !== null && !match(entity)) return;
    clearTimeout(timer);
    timer = setTimeout(handler, debounceMs);
  };
  window.addEventListener(ENTITY_CHANGED_EVENT, listener);
  return () => {
    window.removeEventListener(ENTITY_CHANGED_EVENT, listener);
    clearTimeout(timer);
  };
}
