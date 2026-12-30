import { apiClient, unwrap } from './client';
import type { components } from './schema';

export type DashboardAttention = components['schemas']['DashboardAttentionRead'];
export type DashboardDailyActivity = components['schemas']['DailyActivityRead'];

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

export async function getDashboardDailyActivity(
	days = 30,
	timezone = 'UTC'
): Promise<DashboardDailyActivity> {
	const body = await apiClient
		.GET('/api/dashboard/daily-activity', {
			params: {
				query: {
					days,
					timezone
				}
			}
		})
		.then(unwrap);
	return body.data;
}
