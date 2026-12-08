import { writable } from 'svelte/store';
import { browser } from '$app/environment';
import { get } from 'svelte/store';
import { clearActiveWorkspaceId } from '$lib/workspaces/context';
import { clearQueryCache } from '$lib/api/query-keys';

export interface User {
	id: string;
	username: string;
	email: string;
	full_name: string;
	is_superuser: boolean;
	roles: string[];
}

export interface AuthState {
	token: string | null;
	user: User | null;
}

// The access token lives only in memory. The refresh token is an httponly
// cookie that JavaScript cannot read. The hint below is a non-secret flag that
// tells the app a session may exist, so a reload can restore it.
const SESSION_HINT_KEY = 'session_active';
const LEGACY_TOKEN_KEYS = ['token', 'refresh_token', 'user'];

const ROLE_LABELS: Record<string, string> = {
	administrator: 'Administrator',
	project_manager: 'Project Manager',
	hr: 'HR',
	employee: 'Employee',
	technician: 'Technician',
	viewer: 'Viewer'
};

if (browser) {
	for (const key of LEGACY_TOKEN_KEYS) localStorage.removeItem(key);
}

export const auth = writable<AuthState>({ token: null, user: null });

export function setAuth(token: string, user: User) {
	clearActiveWorkspaceId();
	if (browser) localStorage.setItem(SESSION_HINT_KEY, '1');
	auth.set({ token, user });
}

export function setToken(token: string) {
	auth.update((s) => ({ ...s, token }));
}

export function setUser(user: User) {
	auth.update((s) => ({ ...s, user }));
}

export function clearAuth() {
	clearActiveWorkspaceId();
	clearQueryCache();
	if (browser) localStorage.removeItem(SESSION_HINT_KEY);
	auth.set({ token: null, user: null });
}

export function getToken(): string | null {
	return get(auth).token;
}

export function hasSessionHint(): boolean {
	return browser && localStorage.getItem(SESSION_HINT_KEY) === '1';
}

export function getUser(): User | null {
	return get(auth).user;
}

export function roleLabel(code: string): string {
	return ROLE_LABELS[code] ?? code;
}

export function isProjectManager(user: User | null): boolean {
	if (!user) return false;
	if (user.is_superuser) return true;
	return user.roles.some((role) => role === 'administrator' || role === 'project_manager');
}
