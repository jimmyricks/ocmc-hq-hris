/**
 * Cached reference/lookup data (users, task_types, task_categories, projects)
 * that multiple pages need but rarely changes.
 *
 * Entries live in memory and are mirrored to localStorage with a 5-minute
 * expiry, so they survive reloads but never go stale for long. Call
 * `invalidate()` after a create/update/delete to force a re-fetch.
 */
import { taskApi } from "./api.js";
import { listAllProjects, listTaskCategories, listTaskTypes } from "$lib/api/project-tasks";
import type { Project, TaskCategory, TaskType, User } from "./types.js";
import { getUser } from "$lib/auth";

const TTL_MS = 5 * 60 * 1000;
const STORAGE_PREFIX = "oc:refcache:";

type CacheEntry<T> = { value: T; expiresAt: number };
type Entry<T> = { promise: Promise<T> } | CacheEntry<T> | undefined;

const _cache: Record<string, Entry<any>> = {};

const sessionCacheKey = (key: string) =>
	`${key}:${getUser()?.id ?? "anonymous"}`;

function storageKey(key: string): string {
	return `${STORAGE_PREFIX}${sessionCacheKey(key)}`;
}

function readStorage<T>(key: string): T | undefined {
	try {
		if (typeof localStorage === "undefined") return undefined;
		const raw = localStorage.getItem(storageKey(key));
		if (!raw) return undefined;
		const entry = JSON.parse(raw) as CacheEntry<T>;
		if (!entry || typeof entry.expiresAt !== "number" || entry.expiresAt <= Date.now()) {
			localStorage.removeItem(storageKey(key));
			return undefined;
		}
		return entry.value;
	} catch {
		return undefined;
	}
}

function writeStorage<T>(key: string, value: T): void {
	try {
		if (typeof localStorage === "undefined") return;
		localStorage.setItem(
			storageKey(key),
			JSON.stringify({ value, expiresAt: Date.now() + TTL_MS } satisfies CacheEntry<T>),
		);
	} catch {
		// Storage may be full or unavailable; the in-memory cache still works.
	}
}

function removeStorage(key: string): void {
	try {
		if (typeof localStorage === "undefined") return;
		for (const name of Object.keys(localStorage)) {
			if (name.startsWith(`${STORAGE_PREFIX}${key}:`)) {
				localStorage.removeItem(name);
			}
		}
	} catch {
		// Ignore storage failures.
	}
}

function removeAllStorage(): void {
	try {
		if (typeof localStorage === "undefined") return;
		for (const name of Object.keys(localStorage)) {
			if (name.startsWith(STORAGE_PREFIX)) localStorage.removeItem(name);
		}
	} catch {
		// Ignore storage failures.
	}
}

async function getOrFetch<T>(key: string, fetcher: () => Promise<T>): Promise<T> {
	const entry = _cache[key];
	if (entry) {
		if ("promise" in entry) return entry.promise;
		if (entry.expiresAt > Date.now()) return entry.value;
	}
	const stored = readStorage<T>(key);
	if (stored !== undefined) {
		_cache[key] = { value: stored, expiresAt: Date.now() + TTL_MS };
		return stored;
	}
	const pending = { promise: fetcher() };
	_cache[key] = pending;
	try {
		const value = await pending.promise;
		if (_cache[key] === pending) {
			const cached = { value, expiresAt: Date.now() + TTL_MS };
			_cache[key] = cached;
			writeStorage(key, value);
		}
		return value;
	} catch (err) {
		if (_cache[key] === pending) delete _cache[key];
		throw err;
	}
}

export const refCache = {
	async getUsers(): Promise<User[]> {
		return getOrFetch(sessionCacheKey("users"), () => taskApi.getUsers());
	},

	async getTaskTypes(): Promise<TaskType[]> {
		return getOrFetch(sessionCacheKey("task_types"), () => listTaskTypes({ page_size: 200 }).then((res) => res.data));
	},

	async getTaskCategories(): Promise<TaskCategory[]> {
		return getOrFetch(sessionCacheKey("task_categories"), () => listTaskCategories({ page_size: 200 }).then((res) => res.data));
	},

	async getProjects(): Promise<Project[]> {
		return getOrFetch(sessionCacheKey("projects"), () => listAllProjects());
	},

	/** Invalidate one key or the entire cache. */
	invalidate(key?: "users" | "task_types" | "task_categories" | "projects") {
		if (key) {
			for (const cacheKey of Object.keys(_cache)) {
				if (cacheKey.startsWith(`${key}:`)) delete _cache[cacheKey];
			}
			removeStorage(key);
		} else {
			for (const k of Object.keys(_cache)) delete _cache[k];
			removeAllStorage();
		}
	},
};

// Reference data mutations anywhere in the app (and realtime entity signals)
// drop the affected cache entries through this event instead of importing
// refCache, which would create circular imports for the API modules.
import { REFCACHE_INVALIDATE_EVENT } from "$lib/entity-sync.js";

if (typeof window !== "undefined") {
	window.addEventListener(REFCACHE_INVALIDATE_EVENT, (event) => {
		const key = (event as CustomEvent).detail as
			| "users"
			| "task_types"
			| "task_categories"
			| "projects"
			| null;
		refCache.invalidate(key ?? undefined);
	});
}
