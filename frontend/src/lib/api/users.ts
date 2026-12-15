import { apiClient, unwrap } from "./client";
import type { components } from "./schema";
import type { User } from "$lib/task-manager/types.js";
import { cacheUsers } from "$lib/user-avatar-cache.svelte.js";

export type UserCreateBody = components["schemas"]["UserCreate"];
export type UserUpdateBody = components["schemas"]["UserUpdate"];

export function listUsers(
  query: {
    page?: number;
    page_size?: number;
    search?: string;
    role?: string[];
    is_active?: boolean[];
    sort?: string;
    order?: "asc" | "desc";
  } = {},
) {
  return apiClient.GET("/api/admin/users", { params: { query } }).then(unwrap);
}

export function createUser(body: UserCreateBody) {
  return apiClient.POST("/api/admin/users", { body }).then(unwrap);
}

export function updateUser(userId: string, body: UserUpdateBody) {
  return apiClient.PUT("/api/admin/users/{user_id}", { params: { path: { user_id: userId } }, body }).then(unwrap);
}

export function deleteUser(userId: string) {
  return apiClient.DELETE("/api/admin/users/{user_id}", { params: { path: { user_id: userId } } }).then(unwrap);
}

export function assignRoleToUser(userId: string, roleId: string) {
  return apiClient
    .POST("/api/admin/users/{user_id}/roles", { params: { path: { user_id: userId } }, body: { role_id: roleId } })
    .then(unwrap);
}

export async function lookupUsers(options: {
  search?: string;
  projectId?: string;
  page?: number;
  pageSize?: number;
} = {}): Promise<User[]> {
  const response = await apiClient
    .GET("/api/workspaces/directory", {
      params: {
        query: {
          page: options.page,
          page_size: options.pageSize,
          search: options.search?.trim() || undefined,
          project_id: options.projectId || undefined,
        },
      },
    })
    .then(unwrap);
  const users = (response.data ?? []) as User[];
  cacheUsers(users);
  return users;
}
