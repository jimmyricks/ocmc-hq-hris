const MINUTE = 60;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;
const WEEK = 7 * DAY;
const MONTH = 30 * DAY;
const YEAR = 365 * DAY;

/** Compact relative time: "just now", "5m", "2h", "3d", "1w", "2M", "1y". */
export function timeAgo(value: string | Date | null | undefined): string {
	if (!value) return "";
	const date = value instanceof Date ? value : new Date(value);
	const seconds = Math.floor((Date.now() - date.getTime()) / 1000);
	if (Number.isNaN(seconds)) return "";
	if (seconds < MINUTE) return "just now";
	if (seconds < HOUR) return `${Math.floor(seconds / MINUTE)}m`;
	if (seconds < DAY) return `${Math.floor(seconds / HOUR)}h`;
	if (seconds < WEEK) return `${Math.floor(seconds / DAY)}d`;
	if (seconds < MONTH) return `${Math.floor(seconds / WEEK)}w`;
	if (seconds < YEAR) return `${Math.floor(seconds / MONTH)}M`;
	return `${Math.floor(seconds / YEAR)}y`;
}
