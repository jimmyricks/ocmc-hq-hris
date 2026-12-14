import { apiJSON } from './index.js';

export interface Invite {
	id: string;
	email: string | null;
	status: 'pending' | 'awaiting_approval' | 'registered' | 'revoked' | 'expired';
	created_at: string;
	expires_at: string;
	consumed_at: string | null;
	revoked_at: string | null;
	applicant: { username: string; full_name: string; email: string } | null;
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

export async function approveInvite(inviteId: string): Promise<Invite> {
	const res = await apiJSON(`/api/admin/invites/${inviteId}/approve`, { method: 'POST' });
	return res.data;
}

export async function rejectInvite(inviteId: string): Promise<Invite> {
	const res = await apiJSON(`/api/admin/invites/${inviteId}/reject`, { method: 'POST' });
	return res.data;
}
