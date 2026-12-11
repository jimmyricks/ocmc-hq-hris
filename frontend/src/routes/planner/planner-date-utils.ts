import type { PlannerActivity } from "$lib/workspaces/types";

export const weekdayNames = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

export type ActivitySegment = {
  key: string;
  activity: PlannerActivity;
  startColumn: number;
  endColumn: number;
  lane: number;
  continuesBefore: boolean;
  continuesAfter: boolean;
};

export function dateKey(date: Date) {
  const year = date.getFullYear();
  const monthValue = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${monthValue}-${day}`;
}

export function parsePlannerDate(value?: string | null) {
  if (!value) return null;
  if (/^\d{4}-\d{2}-\d{2}$/.test(value)) {
    return new Date(`${value}T00:00:00`);
  }
  const hasTimezone = /(?:Z|[+-]\d{2}:?\d{2})$/i.test(value);
  return new Date(hasTimezone ? value : `${value}Z`);
}

export function activityStartDate(activity: PlannerActivity) {
  return parsePlannerDate(activity.starts_at) ?? new Date(0);
}

export function activityStartKey(activity: PlannerActivity) {
  const date = parsePlannerDate(activity.starts_at);
  return date ? dateKey(date) : "";
}

export function activityTime(activity: PlannerActivity) {
  return parsePlannerDate(activity.starts_at)?.getTime() ?? 0;
}

function activityLocalDateRange(activity: PlannerActivity) {
  const startDate = parsePlannerDate(activity.starts_at);
  const endDate = parsePlannerDate(activity.ends_at);
  if (!startDate || !endDate) return null;

  const start = dateKey(startDate);
  const endKey = dateKey(endDate);
  const lastDate = new Date(endDate);
  const endIsMidnight =
    endDate.getHours() === 0 &&
    endDate.getMinutes() === 0 &&
    endDate.getSeconds() === 0 &&
    endDate.getMilliseconds() === 0;
  if (endIsMidnight && endKey > start) {
    lastDate.setDate(lastDate.getDate() - 1);
  }
  return { start, end: dateKey(lastDate) };
}

function keyToLocalDate(key: string) {
  return new Date(`${key}T00:00:00`);
}

export function addDaysToKey(key: string, amount: number) {
  const date = keyToLocalDate(key);
  date.setDate(date.getDate() + amount);
  return dateKey(date);
}

export function startOfWeekKey(key: string) {
  const date = keyToLocalDate(key);
  date.setDate(date.getDate() - ((date.getDay() + 6) % 7));
  return dateKey(date);
}

function daysBetweenKeys(startKey: string, endKey: string) {
  return Math.round(
    (keyToLocalDate(endKey).getTime() - keyToLocalDate(startKey).getTime()) /
      86400000,
  );
}

export function segmentsForWindow(
  activitiesForWindow: PlannerActivity[],
  startKey: string,
  endKey: string,
) {
  const segments: ActivitySegment[] = [];
  for (const activity of activitiesForWindow) {
    const range = activityLocalDateRange(activity);
    if (!range || range.end < startKey || range.start > endKey) continue;
    const visibleStart = range.start < startKey ? startKey : range.start;
    const visibleEnd = range.end > endKey ? endKey : range.end;
    segments.push({
      key: `${activity.id}:${startKey}`,
      activity,
      startColumn: daysBetweenKeys(startKey, visibleStart) + 1,
      endColumn: daysBetweenKeys(startKey, visibleEnd) + 1,
      lane: 0,
      continuesBefore: range.start < startKey,
      continuesAfter: range.end > endKey,
    });
  }

  segments.sort(
    (a, b) =>
      a.startColumn - b.startColumn ||
      b.endColumn - b.startColumn - (a.endColumn - a.startColumn) ||
      a.activity.title.localeCompare(b.activity.title),
  );
  const laneEnds: number[] = [];
  for (const segment of segments) {
    let lane = laneEnds.findIndex(
      (endColumn) => segment.startColumn > endColumn,
    );
    if (lane === -1) {
      lane = laneEnds.length;
      laneEnds.push(0);
    }
    laneEnds[lane] = segment.endColumn;
    segment.lane = lane;
  }
  return { segments, laneCount: laneEnds.length };
}

export function activityCoversDate(activity: PlannerActivity, key: string) {
  const range = activityLocalDateRange(activity);
  return Boolean(range && key >= range.start && key <= range.end);
}

export function activityCoversRange(
  activity: PlannerActivity,
  start: string,
  end: string,
) {
  const range = activityLocalDateRange(activity);
  return Boolean(range && range.start <= end && range.end >= start);
}
