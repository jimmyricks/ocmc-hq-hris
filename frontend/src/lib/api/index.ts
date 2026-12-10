import { getToken, hasSessionHint, setToken, clearAuth } from '$lib/auth';
import { browser } from '$app/environment';
import { getActiveWorkspaceId } from '$lib/workspaces/context';

const API_BASE = ''; // use relative paths; Vite proxy forwards /api and /uploads to the backend

// ---------------------------------------------------------------------------
// Token refresh single-flight
// ---------------------------------------------------------------------------
// When the access token expires, many parallel requests may fail with 401 at
// once. We only want ONE /api/auth/refresh call in flight; every other caller
// awaits the same promise and retries with the freshly issued access token.

let refreshPromise: Promise<string | null> | null = null;

async function refreshAccessToken(): Promise<string | null> {
	if (refreshPromise) return refreshPromise;

	refreshPromise = (async () => {
		try {
			const res = await fetch(`${API_BASE}/api/auth/refresh`, {
				method: 'POST',
				credentials: 'include'
			});
			if (!res.ok) return null;
			const json = (await res.json()) as { access_token?: string };
			const newToken = json.access_token ?? null;
			if (newToken) setToken(newToken);
			return newToken;
		} catch {
			return null;
		} finally {
			refreshPromise = null;
		}
	})();

	return refreshPromise;
}

export async function restoreSession(): Promise<boolean> {
	if (!browser || !hasSessionHint()) return false;
	if (await refreshAccessToken()) return true;
	clearAuth();
	return false;
}

const AUTH_ENDPOINTS_WITHOUT_REFRESH = ['/api/auth/login', '/api/auth/refresh', '/api/auth/logout'];

// ---------------------------------------------------------------------------
// In-flight GET dedupe
// ---------------------------------------------------------------------------
// Several components often request the same GET at the same time (e.g. a page
// and the breadcrumb resolver). Concurrent identical requests share one
// network call; each caller still gets its own Response to consume.

type ResponseSnapshot = {
	status: number;
	statusText: string;
	headers: Headers;
	text: string;
};

const inflightGets = new Map<string, Promise<ResponseSnapshot>>();

// ---------------------------------------------------------------------------
// Short-lived GET cache (5 minutes)
// ---------------------------------------------------------------------------
// Reference/config endpoints that change rarely are cached in memory so
// navigating between pages does not refetch them. The cache is wiped by any
// mutating request, on boot/refresh, and on workspace switches, so writes are
// never served stale. Transactional lists (tasks, payroll, attendance,
// audit, inventory movements) are intentionally NOT cached.

const GET_CACHE_TTL_MS = 5 * 60 * 1000;

const CACHEABLE_GET_PATHS = new Set([
	'/api/project-tasks/task-types',
	'/api/project-tasks/task-categories',
	'/api/project-tasks/projects',
	'/api/project-tasks/eligibility',
	'/api/workflow/states',
	'/api/workflow/actions',
	'/api/admin/roles',
	'/api/planner/resources',
	'/api/inventory/groups',
	'/api/workspaces/directory',
	'/api/workspaces/context',
	'/api/departments',
	'/api/notifications/catalog',
	'/api/notifications/subscriptions/me',
	'/api/payroll/rate-options',
]);

type GetCacheEntry = ResponseSnapshot & { expiresAt: number };
const getCache = new Map<string, GetCacheEntry>();

export function clearGetCache(): void {
	getCache.clear();
}

function cacheableGetKey(path: string): string | null {
	const pathname = path.split('?')[0];
	if (!CACHEABLE_GET_PATHS.has(pathname)) return null;
	return `${getToken() ?? ''}|${getActiveWorkspaceId() ?? ''}|${path}`;
}

function snapshotFromResponse(res: Response): Promise<ResponseSnapshot> {
	return res.text().then((text) => ({
		status: res.status,
		statusText: res.statusText,
		headers: new Headers(res.headers),
		text,
	}));
}

function responseFromSnapshot(snapshot: ResponseSnapshot): Response {
	return new Response(snapshot.text || null, {
		status: snapshot.status,
		statusText: snapshot.statusText,
		headers: snapshot.headers,
	});
}

function dedupeKey(path: string, method: string, token: string | null, workspaceId: string | null): string | null {
	const verb = method.toUpperCase();
	if (verb !== 'GET' && verb !== 'HEAD') return null;
	return `${verb}|${token ?? ''}|${workspaceId ?? ''}|${path}`;
}

async function fetchDeduped(
	path: string,
	options: ApiRequestOptions,
	run: () => Promise<Response>,
): Promise<Response> {
	const method = (options.method ?? 'GET').toUpperCase();
	if (method !== 'GET' && method !== 'HEAD') return run();
	if (options.body) return run();
	const key = dedupeKey(path, method, getToken(), getActiveWorkspaceId());
	if (!key) return run();

	const cacheKey = cacheableGetKey(path);
	if (cacheKey) {
		const cached = getCache.get(cacheKey);
		if (cached && cached.expiresAt > Date.now()) {
			return responseFromSnapshot(cached);
		}
		if (cached) getCache.delete(cacheKey);
	}

	let pending = inflightGets.get(key);
	if (!pending) {
		pending = run().then(snapshotFromResponse);
		inflightGets.set(key, pending);
		const cleanup = () => {
			if (inflightGets.get(key) === pending) inflightGets.delete(key);
		};
		void pending.then(cleanup, cleanup);
	}
	const snapshot = await pending;
	if (cacheKey && snapshot.status >= 200 && snapshot.status < 300) {
		getCache.set(cacheKey, { ...snapshot, expiresAt: Date.now() + GET_CACHE_TTL_MS });
	}
	return responseFromSnapshot(snapshot);
}

function redirectToLogin() {
	if (browser && !location.pathname.startsWith('/login')) {
		location.assign('/login');
	}
}

export class ApiError extends Error {
	status: number;
	details?: Record<string, any>;
	constructor(message: string, status: number, details?: Record<string, any>) {
		super(message);
		this.name = 'ApiError';
		this.status = status;
		this.details = details;
	}
}

export interface ApiRequestOptions extends RequestInit {
	timeout?: number;
	skipAuth?: boolean;
	skipContentType?: boolean;
}

// Turns a validation field path into a readable label. Technical paths like
// "body" or "body.due_date" are meaningless to end users — "body" itself is
// dropped, and nested paths keep only their last segment.
function humanizeField(field: string): string {
	let name = field.replace(/^body\.?/, '').replace(/\[.*?\]/g, '');
	if (!name) return '';
	const parts = name.split('.');
	name = parts[parts.length - 1];
	name = name.replace(/[_-]+/g, ' ').trim();
	if (!name) return '';
	return name.charAt(0).toUpperCase() + name.slice(1);
}

// Renders one validation error the way you would say it to a person:
// "Due date is required", or the bare message when there is no useful field.
function humanizeError(e: any): string {
	if (typeof e === 'string') return e;
	if (!e || typeof e !== 'object' || !e.message) return String(e);
	const label = e.field ? humanizeField(String(e.field)) : '';
	let message = String(e.message);
	if (message === 'Field required') message = 'is required';
	if (!label) return message.charAt(0).toUpperCase() + message.slice(1);
	if (/^is\b/.test(message)) return `${label} ${message}`;
	return `${label}: ${message}`;
}

export function formatDetails(json: Record<string, any>): string {
	const details = json.details || json.errors;
	if (!details) return '';
	if (Array.isArray(details)) {
		return details.map((e: any) => humanizeError(e)).join('; ');
	}
	if (details.errors && Array.isArray(details.errors)) {
		return details.errors.map((e: any) => humanizeError(e)).join('; ');
	}
	if (typeof details === 'object') {
		return Object.entries(details)
			.filter(([k]) => k !== 'path')
			.map(([k, v]) => `${k}: ${v}`)
			.join('; ');
	}
	return String(details);
}

function extractMessage(json: Record<string, any>, status: number): string {
	const base = (json.message as string) || (json.detail as string) || '';
	const details = formatDetails(json);
	// "Validation error" adds no information beyond what the details already
	// say, so prefer the readable details on their own.
	if (base === 'Validation error' && details) return details;
	if (base && details) return `${base} (${details})`;
	if (base) return base;
	if (details) return details;
	return `Request failed with status ${status}`;
}

export async function apiFetch(path: string, options: ApiRequestOptions = {}): Promise<Response> {
	const {
		timeout = 30000,
		skipAuth = false,
		skipContentType = false,
		...fetchOptions
	} = options;

	async function doFetch(): Promise<Response> {
		const token = getToken();
		const headers = new Headers(fetchOptions.headers);

		// Add authentication header
		if (!skipAuth && token) {
			headers.set('Authorization', `Bearer ${token}`);
		}
		const workspaceId = getActiveWorkspaceId();
		if (workspaceId) headers.set('X-Workspace-ID', workspaceId);

		// Add Content-Type for JSON bodies
		if (
			!skipContentType &&
			fetchOptions.body &&
			!(fetchOptions.body instanceof FormData || fetchOptions.body instanceof URLSearchParams)
		) {
			headers.set('Content-Type', 'application/json');
		}

		// Create abort controller for timeout
		const controller = new AbortController();
		const timeoutId = setTimeout(() => controller.abort(), timeout);

		try {
			const res = await fetch(`${API_BASE}${path}`, {
				...fetchOptions,
				headers,
				signal: controller.signal,
				credentials: 'include'
			});

			clearTimeout(timeoutId);
			return res;
		} catch (error) {
			clearTimeout(timeoutId);

			if (error instanceof Error && error.name === 'AbortError') {
				throw new ApiError('Request timeout', 408);
			}

			throw error;
		}
	}

	// Any mutating request invalidates the GET cache so follow-up reads are fresh.
	const requestMethod = (options.method ?? 'GET').toUpperCase();
	if (requestMethod !== 'GET' && requestMethod !== 'HEAD') clearGetCache();

	const res = await fetchDeduped(path, options, doFetch);

	// 401 → try to refresh the access token once, then retry the original
	// request. Only attempt refresh for authenticated requests (skipAuth=false)
	// and never recurse into the refresh endpoint itself.
	if (
		res.status === 401 &&
		browser &&
		!skipAuth &&
		!AUTH_ENDPOINTS_WITHOUT_REFRESH.some((endpoint) => path.startsWith(endpoint))
	) {
		const newToken = await refreshAccessToken();
		if (newToken) {
			return fetchDeduped(path, options, doFetch);
		}
		// Refresh failed — session is truly dead.
		clearAuth();
		redirectToLogin();
	}

	return res;
}

export async function apiJSON(path: string, options: ApiRequestOptions = {}) {
	const res = await apiFetch(path, options);
	const text = await res.text();
	let json: Record<string, any> = {};
	if (text) {
		try {
			json = JSON.parse(text) as Record<string, any>;
		} catch {
			json = { status: 'error', message: text };
		}
	}

	// Backend may return 200 with status: 'error' (ActionResponse) or a non-2xx with message/detail.
	if (!res.ok || json.status === 'error') {
		const message = extractMessage(json, res.status);
		throw new ApiError(message, res.status, json.details || json.errors || json);
	}
	return json;
}

export async function login(username: string, password: string) {
	const body = new URLSearchParams({ username, password });
	return apiJSON('/api/auth/login', { method: 'POST', body });
}

export interface PaginatedResult<T> {
	items: T[];
	total: number;
	page: number;
	page_size: number;
}

export function toPaginatedResult<T>(
	response: Record<string, any>,
	fallbackPage = 1,
	fallbackPageSize = 20,
	itemKeys: string[] = ['items', 'data', 'users'],
): PaginatedResult<T> {
	const data = response.data;
	const items = Array.isArray(data)
		? data
		: (itemKeys
				.map((key) => data?.[key])
				.find((value) => Array.isArray(value)) ?? []);
	return {
		items: items as T[],
		total: Number(response.total ?? data?.total ?? items.length),
		page: Number(response.page ?? data?.page ?? fallbackPage),
		page_size: Number(response.page_size ?? data?.page_size ?? fallbackPageSize),
	};
}

