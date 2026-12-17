import { apiClient, unwrap } from "./client";
import type { components } from "./schema";

export type DirectoryUser = components["schemas"]["DirectoryUserRead"];

// Workspace user directory, optionally scoped to active project members —
// the same endpoint the web assignee combobox searches.
export async function lookupUsers(options: {
  search?: string;
  projectId?: string;
  pageSize?: number;
} = {}): Promise<DirectoryUser[]> {
  const res = await apiClient.GET("/api/workspaces/directory", {
    params: {
      query: {
        search: options.search?.trim() || undefined,
        project_id: options.projectId || undefined,
        page_size: options.pageSize ?? 100,
      },
    },
  });
  const body = unwrap(res) as { data?: DirectoryUser[] };
  return body.data ?? [];
}
