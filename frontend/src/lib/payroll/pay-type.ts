export type PayTypeFlags = { is_monthly: boolean; is_task_based: boolean };

export function payTypeLabel({ is_monthly, is_task_based }: PayTypeFlags) {
	if (is_monthly && is_task_based) return 'Monthly + task-based';
	if (is_monthly) return 'Monthly';
	if (is_task_based) return 'Task-based';
	return 'No pay type';
}
