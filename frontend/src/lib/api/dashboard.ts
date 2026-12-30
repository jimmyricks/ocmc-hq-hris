import { apiClient, unwrap } from './client';
import type { components } from './schema';

export type DashboardAttention = components['schemas']['DashboardAttentionRead'];

export async function getDashboardAttention(taskLimit = 8): Promise<DashboardAttention> {
	const body = await apiClient
		.GET('/api/dashboard/attention', {
			params: {
				query: {
					task_limit: taskLimit
				}
			}
		})
		.then(unwrap);
	return body.data;
}
