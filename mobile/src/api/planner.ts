import { apiClient, unwrap } from "./client";

// Row shape of GET /api/planner/activities — a union of tasks, planner
// events, schedule occurrences, and project milestones. The endpoint is
// untyped in the OpenAPI schema, so this interface is maintained by hand
// from backend/app/api/app/planner.py (_activity_dict).
export interface PlannerActivity {
  id?: string;
  source_type: "task" | "planner_event" | "schedule_occurrence" | "project_start" | "project_deadline";
  source_id: string;
  kind: string;
  title: string;
  starts_at: string;
  ends_at: string;
  all_day: boolean;
  status?: string | null;
  workspace?: { id: string; name: string; color: string } | null;
  project?: { id: string; name: string } | null;
  team?: { id: string; name: string } | null;
  assignee_user_id?: string | null;
  assignee_name?: string | null;
}

interface ActivitiesPage {
  status: string;
  data: PlannerActivity[];
  total: number;
  page: number;
  page_size: number;
}

export interface ActivityFilters {
  project_id?: string;
  team_id?: string;
  workspace_id?: string;
}

export async function listPlannerActivities(start: Date, end: Date, filters: ActivityFilters = {}): Promise<PlannerActivity[]> {
  const pageSize = 500;
  const all: PlannerActivity[] = [];
  for (let page = 1; page <= 4; page += 1) {
    const result = await apiClient.GET("/api/planner/activities", {
      params: {
        query: {
          start: start.toISOString(),
          end: end.toISOString(),
          page,
          page_size: pageSize,
          project_id: filters.project_id ?? null,
          team_id: filters.team_id ?? null,
          workspace_id: filters.workspace_id ?? null,
        },
      },
    });
    const res = unwrap(result) as unknown as ActivitiesPage;
    all.push(...(res.data ?? []));
    if ((res.data ?? []).length < pageSize || all.length >= res.total) break;
  }
  return all;
}

export interface WorkspaceItem {
  id: string;
  name: string;
  color: string;
  slug: string;
  timezone: string;
  is_active: boolean;
}

export interface TeamItem {
  id: string;
  workspace_id: string;
  name: string;
  slug: string;
}

export async function listWorkspaces(): Promise<WorkspaceItem[]> {
  const result = await apiClient.GET("/api/workspaces");
  const envelope = unwrap(result) as { data?: WorkspaceItem[] };
  return envelope.data ?? [];
}

export async function listWorkspaceTeams(workspaceId: string): Promise<TeamItem[]> {
  const result = await apiClient.GET("/api/workspaces/{workspace_id}/teams", {
    params: { path: { workspace_id: workspaceId } },
  });
  const envelope = unwrap(result) as { data?: TeamItem[] };
  return envelope.data ?? [];
}

export interface PlannerEventCreateBody {
  title: string;
  description?: string | null;
  event_type: "plan" | "milestone" | "event" | "lesson" | "recording" | "holiday" | "non_working";
  project_id?: string | null;
  workspace_id?: string | null;
  team_id?: string | null;
  starts_at: string;
  ends_at: string;
  timezone?: string | null;
  all_day: boolean;
  artist_portal_visible: boolean;
}

export async function createPlannerEvent(body: PlannerEventCreateBody): Promise<void> {
  const result = await apiClient.POST("/api/planner/events", { body });
  unwrap(result);
}
