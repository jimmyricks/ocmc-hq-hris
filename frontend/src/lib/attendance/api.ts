import { ApiError } from "$lib/api";
import { apiClient, unwrap } from "$lib/api/client";
import { dispatchEntityInvalidation } from "$lib/entity-sync";
import type { components } from "$lib/api/schema";
import type { AttendancePeriodApprovalRow, AttendancePage, AttendanceEmployeePage } from "./types";

type ListBody<T> = { data: T[]; total: number; page: number; page_size: number };

function toPage<T>(body: ListBody<T>) {
  return { items: body.data, total: body.total, page: body.page, page_size: body.page_size };
}

export const attendanceApi = {
  async getToday() {
    const result = await apiClient.GET("/api/attendance/today");
    const today = result.data?.data;
    if (result.error || !today) {
      throw new ApiError("Today's attendance could not load.", result.response.status);
    }
    return today;
  },

  async getMine(page = 1, pageSize = 25): Promise<AttendancePage> {
    const result = await apiClient.GET("/api/attendance/mine", {
      params: { query: { page, page_size: pageSize } },
    });
    if (result.error || !result.data) {
      throw new ApiError("Attendance records could not load.", result.response.status);
    }
    return toPage(result.data);
  },

  async punch(direction: "time-in" | "time-out") {
    const result =
      direction === "time-in"
        ? await apiClient.POST("/api/attendance/time-in")
        : await apiClient.POST("/api/attendance/time-out");
    const record = result.data?.data;
    if (result.error || !record) {
      throw new ApiError("Attendance punch could not be recorded.", result.response.status);
    }
    dispatchEntityInvalidation("attendance_record");
    return record;
  },

  async getPending(page = 1, pageSize = 50): Promise<AttendancePage> {
    const result = await apiClient.GET("/api/attendance/hr/pending", {
      params: { query: { page, page_size: pageSize } },
    });
    if (result.error || !result.data) {
      throw new ApiError("Attendance review queue could not load.", result.response.status);
    }
    return toPage(result.data);
  },

  async getPeriodEmployees(
    payrollPeriodId: string,
    page = 1,
    pageSize = 25,
  ): Promise<AttendanceEmployeePage> {
    const body = await apiClient
      .GET("/api/attendance/hr/payroll-periods/{payroll_period_id}/employees", {
        params: {
          path: { payroll_period_id: payrollPeriodId },
          query: { page, page_size: pageSize },
        },
      })
      .then(unwrap);
    return toPage(body);
  },

  async getEmployeePeriodRecords(
    payrollPeriodId: string,
    userId: string,
  ): Promise<components["schemas"]["AttendanceRecordWithCorrection"][]> {
    const body = await apiClient
      .GET(
        "/api/attendance/hr/payroll-periods/{payroll_period_id}/employees/{user_id}/records",
        { params: { path: { payroll_period_id: payrollPeriodId, user_id: userId } } },
      )
      .then(unwrap);
    return body.data ?? [];
  },

  async approveEmployeePeriod(
    payrollPeriodId: string,
    userId: string,
    records: AttendancePeriodApprovalRow[],
  ) {
    const body = await apiClient
      .POST(
        "/api/attendance/hr/payroll-periods/{payroll_period_id}/employees/{user_id}/approve",
        {
          params: { path: { payroll_period_id: payrollPeriodId, user_id: userId } },
          body: { records },
        },
      )
      .then(unwrap);
    if (!body.data) throw new ApiError("Attendance approval could not be saved.", 502);
    dispatchEntityInvalidation("attendance_record");
    return body.data;
  },

  async review(recordId: string, decision: "approved" | "rejected", note?: string) {
    const result = await apiClient.POST("/api/attendance/hr/{record_id}/decision", {
      params: { path: { record_id: recordId } },
      body: { decision, note },
    });
    const record = result.data?.data;
    if (result.error || !record) {
      throw new ApiError("Attendance decision could not be saved.", result.response.status);
    }
    dispatchEntityInvalidation("attendance_record");
    return record;
  },

  async requestCorrection(
    recordId: string,
    payload: components["schemas"]["AttendanceCorrectionWrite"],
  ) {
    const result = await apiClient.POST("/api/attendance/{record_id}/correction-requests", {
      params: { path: { record_id: recordId } },
      body: payload,
    });
    const correction = result.data?.data;
    if (result.error || !correction) {
      throw new ApiError("Attendance correction could not be submitted.", result.response.status);
    }
    dispatchEntityInvalidation("attendance_record");
    return correction;
  },

  async getPendingCorrections() {
    const result = await apiClient.GET("/api/attendance/hr/corrections/pending");
    if (result.error || !result.data) {
      throw new ApiError("Pending attendance corrections could not load.", result.response.status);
    }
    return result.data.data ?? [];
  },

  async reviewCorrection(correctionId: string, decision: "approved" | "rejected", note?: string) {
    const result = await apiClient.POST(
      "/api/attendance/hr/corrections/{correction_id}/decision",
      {
        params: { path: { correction_id: correctionId } },
        body: { decision, note },
      },
    );
    const correction = result.data?.data;
    if (result.error || !correction) {
      throw new ApiError("Attendance correction decision could not be saved.", result.response.status);
    }
    dispatchEntityInvalidation("attendance_record");
    return correction;
  },
};
