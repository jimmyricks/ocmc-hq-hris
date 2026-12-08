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

function formatDetails(json: Record<string, any>): string {
	const details = json.details || json.errors;
	if (!details) return '';
	if (Array.isArray(details)) {
		return details.map((e: any) => {
			if (typeof e === 'string') return e;
			if (e.field && e.message) return `${e.field}: ${e.message}`;
			return String(e);
		}).join('; ');
	}
	if (details.errors && Array.isArray(details.errors)) {
		return details.errors.map((e: any) => `${e.field}: ${e.message}`).join('; ');
	}
	if (typeof details === 'object') {
		return Object.entries(details)
			.map(([k, v]) => `${k}: ${v}`)
			.join('; ');
	}
	return String(details);
}

function extractMessage(json: Record<string, any>, status: number): string {
	const base = (json.message as string) || (json.detail as string) || '';
	const details = formatDetails(json);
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

	const res = await doFetch();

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
			return doFetch();
		}
		// Refresh failed — session is truly dead.
		clearAuth();
		redirectToLogin();
	}

	return res;
}

export async function apiJSON(path: string, options: RequestInit = {}) {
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

