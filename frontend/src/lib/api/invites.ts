import { apiJSON } from './index.js';

export interface Invite {
	id: string;
	email: string | null;
	status: 'pending' | 'registered' | 'revoked' | 'expired';
	created_at: string;
	expires_at: string;
	consumed_at: string | null;
	revoked_at: string | null;
	registration_url?: string;
}

export async function createInvite(email?: string): Promise<Invite> {
	const res = await apiJSON('/api/admin/invites', {
		method: 'POST',
		body: JSON.stringify({ email: email?.trim() || null })
	});
	return res.data;
}

export async function listInvites(): Promise<Invite[]> {
	const res = await apiJSON('/api/admin/invites');
	return res.data?.invites ?? [];
}

export async function revokeInvite(inviteId: string): Promise<Invite> {
	const res = await apiJSON(`/api/admin/invites/${inviteId}/revoke`, { method: 'POST' });
	return res.data;
}
