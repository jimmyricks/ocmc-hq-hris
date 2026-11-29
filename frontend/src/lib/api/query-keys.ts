export const queryKeys = {
  attendance: {
    mine: (userId: string, workspaceId: string, page: number, pageSize: number) =>
      ["attendance", "mine", userId, workspaceId, page, pageSize] as const,
    pending: (userId: string, workspaceId: string, page: number, pageSize: number) =>
      ["attendance", "pending", userId, workspaceId, page, pageSize] as const,
  },
  tasks: {
    project: (
      userId: string,
      workspaceId: string,
      projectId: string,
      page: number,
      pageSize: number,
      search: string,
      state: string,
      assigneeId: string,
    ) =>
      [
        "tasks",
        "project",
        userId,
        workspaceId,
        projectId,
        page,
        pageSize,
        search,
        state,
        assigneeId,
      ] as const,
    mine: (userId: string, workspaceId: string, page: number, pageSize: number) =>
      ["tasks", "mine", userId, workspaceId, page, pageSize] as const,
  },
  payroll: {
    period: (userId: string, workspaceId: string, periodId: string) =>
      ["payroll", "period", userId, workspaceId, periodId] as const,
    entries: (userId: string, workspaceId: string, periodId: string, page: number) =>
      ["payroll", "entries", userId, workspaceId, periodId, page] as const,
  },
  inventory: {
    overview: (userId: string, workspaceId: string) =>
      ["inventory", "overview", userId, workspaceId] as const,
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
