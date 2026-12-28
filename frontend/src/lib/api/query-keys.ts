export const queryKeys = {
  attendance: {
    mine: (userId: string, page: number, pageSize: number) =>
      ["attendance", "mine", userId, page, pageSize] as const,
    pending: (userId: string, page: number, pageSize: number) =>
      ["attendance", "pending", userId, page, pageSize] as const,
  },
  tasks: {
    project: (
      userId: string,
      projectId: string,
      page: number,
      pageSize: number,
      search: string,
      state: string,
      taskType: string,
      assigneeId: string,
    ) =>
      [
        "tasks",
        "project",
        userId,
        projectId,
        page,
        pageSize,
        search,
        state,
        taskType,
        assigneeId,
      ] as const,
    mine: (userId: string, page: number, pageSize: number) =>
      ["tasks", "mine", userId, page, pageSize] as const,
  },
  payroll: {
    period: (userId: string, periodId: string) =>
      ["payroll", "period", userId, periodId] as const,
    entries: (userId: string, periodId: string, page: number) =>
      ["payroll", "entries", userId, periodId, page] as const,
  },
  inventory: {
    overview: (userId: string) =>
      ["inventory", "overview", userId] as const,
  },
};

export function clearQueryCache(): void {
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event("oc:clear-query-cache"));
  }
}

export function invalidateQueryKey(queryKey: readonly unknown[]): void {
  if (typeof window !== "undefined") {
    window.dispatchEvent(
      new CustomEvent("oc:invalidate-query", { detail: queryKey }),
    );
  }
}
