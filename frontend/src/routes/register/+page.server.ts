import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ setHeaders }) => {
	setHeaders({
		'Referrer-Policy': 'no-referrer',
		'Cache-Control': 'no-store',
	});
	return {};
};
