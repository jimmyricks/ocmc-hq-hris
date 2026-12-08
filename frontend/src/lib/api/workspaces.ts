import { apiClient, unwrap } from "./client";
import type { components } from "./schema";
import type { DirectoryUser, WorkspaceContext } from "$lib/workspaces/types";

export type WorkspaceUpdateBody = components["schemas"]["WorkspaceUpdate"];

export async function getWorkspaceContext(): Promise<WorkspaceContext> {
  const response = await apiClient.GET("/api/workspaces/context").then(unwrap);
  return response.data as WorkspaceContext;
}

export function selectWorkspace(workspaceId: string | null) {
  return apiClient.POST("/api/workspaces/context", { body: { workspace_id: workspaceId } }).then(unwrap);
}

export async function listWorkspaceMembers(workspaceId: string) {
  const response = await apiClient
    .GET("/api/workspaces/{workspace_id}/memberships", { params: { path: { workspace_id: workspaceId } } })
    .then(unwrap);
  return response.data ?? [];
}

export function assignWorkspaceMember(workspaceId: string, userId: string, membershipRole: "supervisor" = "supervisor") {
  return apiClient
    .POST("/api/workspaces/{workspace_id}/memberships", {
      params: { path: { workspace_id: workspaceId } },
      body: { user_id: userId, membership_role: membershipRole, is_home: false },
    })
    .then(unwrap);
}

export function removeWorkspaceMember(workspaceId: string, membershipId: string) {
  return apiClient
    .DELETE("/api/workspaces/{workspace_id}/memberships/{membership_id}", {
      params: { path: { workspace_id: workspaceId, membership_id: membershipId } },
    })
    .then(unwrap);
}

export function updateWorkspace(workspaceId: string, body: WorkspaceUpdateBody) {
  return apiClient
    .PATCH("/api/workspaces/{workspace_id}", { params: { path: { workspace_id: workspaceId } }, body })
    .then(unwrap);
}

export async function listWorkspaceTeams(workspaceId: string) {
  const response = await apiClient
    .GET("/api/workspaces/{workspace_id}/teams", { params: { path: { workspace_id: workspaceId } } })
    .then(unwrap);
  return response.data ?? [];
}

export async function getHRDirectory(page = 1, pageSize = 50, search = "") {
  const response = await apiClient
    .GET("/api/workspaces/hr-directory", {
      params: { query: { page, page_size: pageSize, search: search.trim() || undefined } },
    })
    .then(unwrap);
  return {
    users: (response.data ?? []) as DirectoryUser[],
    total: Number(response.total ?? 0),
    page: Number(response.page ?? page),
    page_size: Number(response.page_size ?? pageSize),
  };
}
