import { env } from '$env/dynamic/private';
import type { RequestHandler } from './$types';

const PASS_THROUGH_HEADERS = [
	'content-type',
	'content-security-policy',
	'referrer-policy',
	'cache-control',
	'location',
];

export const GET: RequestHandler = async ({ params, request, url, getClientAddress }) => {
	const apiBase = (env.API_URL ?? 'http://localhost:8005').replace(/\/$/, '');
	const target = new URL(`${apiBase}/api/utils/go/${encodeURIComponent(params.slug)}`);
	target.search = url.search;

	const headers = new Headers();
	const userAgent = request.headers.get('user-agent');
	const referer = request.headers.get('referer');
	if (userAgent) headers.set('user-agent', userAgent);
	if (referer) headers.set('referer', referer);
	headers.set('x-forwarded-for', getClientAddress());
	headers.set('x-forwarded-proto', url.protocol.replace(':', ''));

	const upstream = await fetch(target, {
		method: 'GET',
		headers,
		redirect: 'manual',
	});

	const responseHeaders = new Headers();
	for (const name of PASS_THROUGH_HEADERS) {
		const value = upstream.headers.get(name);
		if (value) responseHeaders.set(name, value);
	}

	return new Response(upstream.body, {
		status: upstream.status,
		statusText: upstream.statusText,
		headers: responseHeaders,
	});
};
