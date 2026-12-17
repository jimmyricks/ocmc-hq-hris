import { apiClient, unwrap } from "./client";
import type { components } from "./schema";

type ProjectListItem = components["schemas"]["ProjectListItem"];
export type ProjectMemberAvatar = components["schemas"]["ProjectMemberAvatar"];
// Detail/create responses use ProjectRead while list rows include member identities.
// Keep members optional at the client boundary so both response shapes are safe.
export type Project = Omit<ProjectListItem, "members"> & { members?: ProjectMemberAvatar[] };
export type ProjectListPage = components["schemas"]["ListPage_ProjectListItem_"];
export type ProjectCreateBody = components["schemas"]["ProjectCreate"];
export type ProjectUpdateBody = components["schemas"]["ProjectUpdate"];

export async function listProjects(page = 1, pageSize = 20): Promise<ProjectListPage> {
  const result = await apiClient.GET("/api/project-tasks/projects", {
    params: { query: { page, page_size: pageSize } },
  });
  return unwrap(result);
}

export async function getProject(projectId: string): Promise<Project> {
  const result = await apiClient.GET("/api/project-tasks/projects/{project_id}", {
    params: { path: { project_id: projectId } },
  });
  const envelope = unwrap(result);
  return envelope.data;
}

// Same paging strategy as listAllTasks: pages of 100, capped at 10 requests.
export async function listAllProjects(): Promise<Project[]> {
  const pageSize = 100;
  const all: Project[] = [];
  for (let page = 1; page <= 10; page += 1) {
    const res = await listProjects(page, pageSize);
    all.push(...res.data);
    if (res.data.length < pageSize || all.length >= res.total) break;
  }
  return all;
}

export async function createProject(body: ProjectCreateBody): Promise<Project> {
  const result = await apiClient.POST("/api/project-tasks/projects", { body });
  const envelope = unwrap(result);
  return envelope.data;
}

export async function updateProject(projectId: string, body: ProjectUpdateBody): Promise<Project> {
  const result = await apiClient.PATCH("/api/project-tasks/projects/{project_id}", {
    params: { path: { project_id: projectId } },
    body,
  });
  const envelope = unwrap(result);
  return envelope.data;
}
