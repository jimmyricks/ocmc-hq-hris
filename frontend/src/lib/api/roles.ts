import { apiClient, unwrap } from "./client";
import type { components } from "./schema";

export type RoleCreateBody = components["schemas"]["RoleCreate"];
export type RoleUpdateBody = components["schemas"]["RoleUpdate"];

export function listRoles() {
  return apiClient.GET("/api/admin/roles").then(unwrap);
}

export function createRole(body: RoleCreateBody) {
  return apiClient.POST("/api/admin/roles", { body }).then(unwrap);
}

export function updateRole(roleId: string, body: RoleUpdateBody) {
  return apiClient.PUT("/api/admin/roles/{role_id}", { params: { path: { role_id: roleId } }, body }).then(unwrap);
}

export function deleteRole(roleId: string) {
  return apiClient.DELETE("/api/admin/roles/{role_id}", { params: { path: { role_id: roleId } } }).then(unwrap);
}
