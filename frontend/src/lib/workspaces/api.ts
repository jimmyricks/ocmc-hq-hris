import { apiJSON } from "$lib/api";
import type { PlannerActivity, PlannerScheduleSummary } from "./types";
export { getActiveWorkspaceId, setActiveWorkspaceId } from "./context";

export const workspaceApi = {
  async getResources(workspaceId?: string) {
    const params = new URLSearchParams();
    if (workspaceId) params.set("workspace_id", workspaceId);
    const query = params.size ? `?${params}` : "";
    const res = await apiJSON(`/api/planner/resources${query}`);
    return (res.data ?? []) as Array<{
      id: string;
      workspace_id: string;
      name: string;
      resource_type: string;
    }>;
  },

  async createResource(payload: {
    workspace_id: string;
    name: string;
    resource_type: "room" | "equipment" | "instructor" | "other";
    description?: string;
  }) {
    return apiJSON("/api/planner/resources", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async updateResource(
    resourceId: string,
    data: { name?: string; is_active?: boolean },
  ) {
    return apiJSON(`/api/planner/resources/${resourceId}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  },

  async createEvent(payload: Record<string, unknown>) {
    return apiJSON("/api/planner/events", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async createSeries(payload: Record<string, unknown>) {
    return apiJSON("/api/planner/series", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async getPlannerActivities(
    start: string,
    end: string,
    filters: { projectId?: string; teamId?: string; workspaceId?: string } = {},
  ): Promise<PlannerActivity[]> {
    const params = new URLSearchParams({ start, end });
    if (filters.projectId) params.set("project_id", filters.projectId);
    if (filters.teamId) params.set("team_id", filters.teamId);
    if (filters.workspaceId) params.set("workspace_id", filters.workspaceId);
    const pageSize = 500;
    const activities: PlannerActivity[] = [];
    let page = 1;
    let total = 0;
    do {
      params.set("page", String(page));
      params.set("page_size", String(pageSize));
      const res = await apiJSON(`/api/planner/activities?${params}`);
      activities.push(...((res.data ?? []) as PlannerActivity[]));
      total = res.total ?? activities.length;
      page += 1;
    } while (activities.length < total);
    return activities;
  },

  async getScheduleSummaries(
    start: string,
    end: string,
    workspaceId?: string,
  ): Promise<PlannerScheduleSummary[]> {
    const params = new URLSearchParams({ start, end });
    if (workspaceId) params.set("workspace_id", workspaceId);
    const pageSize = 500;
    const summaries: PlannerScheduleSummary[] = [];
    let page = 1;
    let total = 0;
    do {
      params.set("page", String(page));
      params.set("page_size", String(pageSize));
      const res = await apiJSON(`/api/planner/activities/summary?${params}`);
      summaries.push(...((res.data ?? []) as PlannerScheduleSummary[]));
      total = res.total ?? summaries.length;
      page += 1;
    } while (summaries.length < total);
    return summaries;
  },

};
