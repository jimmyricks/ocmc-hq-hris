import { apiClient, unwrap } from "./client";
import type { components } from "./schema";

export type Department = components["schemas"]["DepartmentListItem"];
export type DepartmentCreateBody = components["schemas"]["DepartmentCreate"];
export type DepartmentUpdateBody = components["schemas"]["DepartmentUpdate"];

export function listDepartments(query: { page?: number; page_size?: number } = {}) {
  return apiClient.GET("/api/departments", { params: { query } }).then(unwrap);
}

export function createDepartment(body: DepartmentCreateBody) {
  return apiClient.POST("/api/departments", { body }).then(unwrap);
}

export function updateDepartment(departmentId: string, body: DepartmentUpdateBody) {
  return apiClient
    .PATCH("/api/departments/{department_id}", { params: { path: { department_id: departmentId } }, body })
    .then(unwrap);
}
