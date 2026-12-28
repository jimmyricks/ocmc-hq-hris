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

export async function listInvites(query: {
	page?: number;
	page_size?: number;
	sort?: string;
	order?: 'asc' | 'desc';
} = {}): Promise<{ invites: Invite[]; total: number; page: number; page_size: number }> {
	const params = new URLSearchParams();
	if (query.page) params.set('page', String(query.page));
	if (query.page_size) params.set('page_size', String(query.page_size));
	if (query.sort) params.set('sort', query.sort);
	if (query.order) params.set('order', query.order);
	const suffix = params.size ? `?${params.toString()}` : '';
	const res = await apiJSON(`/api/admin/invites${suffix}`);
	const data = res.data ?? {};
	return {
		invites: data.invites ?? [],
		total: Number(data.total ?? (data.invites ?? []).length),
		page: Number(data.page ?? query.page ?? 1),
		page_size: Number(data.page_size ?? query.page_size ?? 50)
	};
}

export async function rotateInviteLink(inviteId: string): Promise<Invite> {
	const res = await apiJSON(`/api/admin/invites/${inviteId}/rotate-link`, { method: 'POST' });
	return res.data;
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
