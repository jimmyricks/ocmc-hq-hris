import { apiJSON } from '$lib/api/index.js';

export function validateInvite(token: string) {
	return apiJSON('/api/auth/register/validate-invite', {
		method: 'POST',
		body: JSON.stringify({ token }),
		skipAuth: true,
	});
}

export function registerAccount(data: {
	invite_token: string;
	email?: string;
	username: string;
	full_name: string;
	password: string;
}) {
	return apiJSON('/api/auth/register', {
		method: 'POST',
		body: JSON.stringify(data),
		skipAuth: true,
	});
}
