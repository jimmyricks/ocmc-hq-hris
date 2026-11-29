export function formatAttendanceDateTime(
  value: string | null | undefined,
  timezone = "Asia/Manila",
) {
  if (!value) return "—";
  const date = new Intl.DateTimeFormat("en-US", {
    month: "long",
    day: "numeric",
    year: "numeric",
    timeZone: timezone,
  }).format(new Date(value));
  const time = new Intl.DateTimeFormat("en-US", {
    hour: "numeric",
    minute: "2-digit",
    timeZone: timezone,
  }).format(new Date(value));
  return `${date} ${time}`;
}

export function formatAttendanceDate(value: string, timezone = "Asia/Manila") {
  const [year, month, day] = value.split("-").map(Number);
  return new Intl.DateTimeFormat("en-US", {
    month: "long",
    day: "numeric",
    year: "numeric",
    timeZone: timezone,
  }).format(new Date(Date.UTC(year, month - 1, day, 12)));
}

export function formatAttendanceTime(
  value: string | null | undefined,
  timezone = "Asia/Manila",
) {
  if (!value) return "—";
  return new Intl.DateTimeFormat("en-US", {
    hour: "numeric",
    minute: "2-digit",
    timeZone: timezone,
  }).format(new Date(value));
}

export function formatAttendanceHours(value: number | null | undefined) {
  return value === null || value === undefined
    ? "—"
    : `${value.toFixed(2)} hours`;
}
