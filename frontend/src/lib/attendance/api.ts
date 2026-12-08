import { ApiError, apiJSON, toPaginatedResult } from "$lib/api";
import { apiClient } from "$lib/api/client";
import { invalidateQueryKey } from "$lib/api/query-keys";
import type {
  AttendanceEmployeeGroup,
  AttendanceEmployeePage,
  AttendancePeriodApprovalRow,
  AttendanceCorrectionRequest,
  AttendancePage,
  AttendanceRecord,
} from "./types";

export const attendanceApi = {
  async getToday(): Promise<{
    work_date: string;
    timezone: string;
    records: AttendanceRecord[];
  }> {
    const result = await apiClient.GET("/api/attendance/today");
    if (result.error || !result.data) {
      throw new ApiError("Today's attendance could not load.", result.response.status);
    }
    const payload = result.data as {
      data?: {
        work_date: string;
        timezone: string;
        records: AttendanceRecord[];
      };
      work_date: string;
      timezone: string;
      records: AttendanceRecord[];
    };
    const today = payload.data ?? payload;
    if (!Array.isArray(today.records)) {
      throw new ApiError("Today's attendance response was invalid.", 502);
    }
    return today;
  },

  async getMine(
    page = 1,
    pageSize = 25,
  ): Promise<AttendancePage> {
    const result = await apiClient.GET("/api/attendance/mine", {
      params: { query: { page, page_size: pageSize } },
    });
    if (result.error || !result.data) {
      throw new ApiError("Attendance records could not load.", result.response.status);
    }
    return toPaginatedResult<AttendanceRecord>(
      result.data as Record<string, any>,
      page,
      pageSize,
    );
  },

  async punch(direction: "time-in" | "time-out"): Promise<AttendanceRecord> {
    const result =
      direction === "time-in"
        ? await apiClient.POST("/api/attendance/time-in")
        : await apiClient.POST("/api/attendance/time-out");
    if (result.error || !result.data) {
      throw new ApiError("Attendance punch could not be recorded.", result.response.status);
    }
    invalidateQueryKey(["attendance"]);
    return (result.data as { data?: AttendanceRecord }).data ?? result.data as AttendanceRecord;
  },

  async getPending(page = 1, pageSize = 50): Promise<AttendancePage> {
    const result = await apiClient.GET("/api/attendance/hr/pending", {
      params: { query: { page, page_size: pageSize } },
    });
    if (result.error || !result.data) {
      throw new ApiError("Attendance review queue could not load.", result.response.status);
    }
    return toPaginatedResult<AttendanceRecord>(
      result.data as Record<string, any>,
      page,
      pageSize,
    );
  },

  async getPeriodEmployees(
    payrollPeriodId: string,
    page = 1,
    pageSize = 25,
  ): Promise<AttendanceEmployeePage> {
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
    });
    const response = await apiJSON(
      `/api/attendance/hr/payroll-periods/${encodeURIComponent(payrollPeriodId)}/employees?${params}`,
    );
    return {
      items: (response.data ?? []) as AttendanceEmployeeGroup[],
      total: Number(response.total ?? 0),
      page: Number(response.page ?? page),
      page_size: Number(response.page_size ?? pageSize),
    };
  },

  async getEmployeePeriodRecords(
    payrollPeriodId: string,
    userId: string,
  ): Promise<AttendanceRecord[]> {
    const response = await apiJSON(
      `/api/attendance/hr/payroll-periods/${encodeURIComponent(payrollPeriodId)}/employees/${encodeURIComponent(userId)}/records`,
    );
    return (response.data ?? []) as AttendanceRecord[];
  },

  async approveEmployeePeriod(
    payrollPeriodId: string,
    userId: string,
    records: AttendancePeriodApprovalRow[],
  ): Promise<{
    approved_count: number;
    approved_dtr_count: number;
    approved_correction_count: number;
    records: AttendanceRecord[];
  }> {
    const response = await apiJSON(
      `/api/attendance/hr/payroll-periods/${encodeURIComponent(payrollPeriodId)}/employees/${encodeURIComponent(userId)}/approve`,
      {
        method: "POST",
        body: JSON.stringify({ records }),
      },
    );
    invalidateQueryKey(["attendance"]);
    return response.data as {
      approved_count: number;
      approved_dtr_count: number;
      approved_correction_count: number;
      records: AttendanceRecord[];
    };
  },

  async review(
    recordId: string,
    decision: "approved" | "rejected",
    note?: string,
  ): Promise<AttendanceRecord> {
    const result = await apiClient.POST("/api/attendance/hr/{record_id}/decision", {
      params: { path: { record_id: recordId } },
      body: { decision, note },
    });
    if (result.error || !result.data) {
      throw new ApiError("Attendance decision could not be saved.", result.response.status);
    }
    invalidateQueryKey(["attendance"]);
    return (result.data as { data?: AttendanceRecord }).data ?? result.data as AttendanceRecord;
  },

  async requestCorrection(
    recordId: string,
    payload: { started_at: string; ended_at: string; reason: string },
  ): Promise<AttendanceCorrectionRequest> {
    const result = await apiClient.POST("/api/attendance/{record_id}/correction-requests", {
      params: { path: { record_id: recordId } },
      body: payload,
    });
    if (result.error || !result.data) {
      throw new ApiError("Attendance correction could not be submitted.", result.response.status);
    }
    invalidateQueryKey(["attendance"]);
    return (result.data as { data?: AttendanceCorrectionRequest }).data ?? result.data as AttendanceCorrectionRequest;
  },

  async getPendingCorrections(): Promise<AttendanceCorrectionRequest[]> {
    const result = await apiClient.GET("/api/attendance/hr/corrections/pending");
    if (result.error || !result.data) {
      throw new ApiError("Pending attendance corrections could not load.", result.response.status);
    }
    return (result.data as { data?: AttendanceCorrectionRequest[] }).data ?? [];
  },

  async reviewCorrection(
    correctionId: string,
    decision: "approved" | "rejected",
    note?: string,
  ): Promise<AttendanceCorrectionRequest> {
    const result = await apiClient.POST(
      "/api/attendance/hr/corrections/{correction_id}/decision",
      {
        params: { path: { correction_id: correctionId } },
        body: { decision, note },
      },
    );
    if (result.error || !result.data) {
      throw new ApiError("Attendance correction decision could not be saved.", result.response.status);
    }
    invalidateQueryKey(["attendance"]);
    return (result.data as { data?: AttendanceCorrectionRequest }).data ?? result.data as AttendanceCorrectionRequest;
  },
};
