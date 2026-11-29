import { ApiError, toPaginatedResult } from "$lib/api";
import { typedApi } from "$lib/api/typed-client";
import { invalidateQueryKey } from "$lib/api/query-keys";
import type {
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
    const result = await typedApi.GET("/api/attendance/today");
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
    const result = await typedApi.GET("/api/attendance/mine", {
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
        ? await typedApi.POST("/api/attendance/time-in")
        : await typedApi.POST("/api/attendance/time-out");
    if (result.error || !result.data) {
      throw new ApiError("Attendance punch could not be recorded.", result.response.status);
    }
    invalidateQueryKey(["attendance"]);
    return (result.data as { data?: AttendanceRecord }).data ?? result.data as AttendanceRecord;
  },

  async getPending(page = 1, pageSize = 50): Promise<AttendancePage> {
    const result = await typedApi.GET("/api/attendance/hr/pending", {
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

  async review(
    recordId: string,
    decision: "approved" | "rejected",
    note?: string,
  ): Promise<AttendanceRecord> {
    const result = await typedApi.POST("/api/attendance/hr/{record_id}/decision", {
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
    const result = await typedApi.POST("/api/attendance/{record_id}/correction-requests", {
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
    const result = await typedApi.GET("/api/attendance/hr/corrections/pending");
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
    const result = await typedApi.POST(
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
