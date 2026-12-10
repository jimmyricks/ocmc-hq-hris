import { browser } from "$app/environment";

export const VIEW_SETTINGS_STORAGE_KEY = "ocmc-project-view-settings";

export type TableColumnKey = "type" | "assignee" | "priority" | "state" | "due" | "link";

export const TABLE_COLUMN_LABELS: Record<TableColumnKey, string> = {
	type: "Type",
	assignee: "Assignee",
	priority: "Priority",
	state: "State",
	due: "Due",
	link: "Link",
};

export const KANBAN_COLUMNS: { slug: string; label: string }[] = [
	{ slug: "to_do", label: "To Do" },
	{ slug: "in_progress", label: "In Progress" },
	{ slug: "for_review", label: "For Review" },
	{ slug: "approved", label: "Approved" },
	{ slug: "closed", label: "Closed" },
];

type ViewSettings = {
	table: Record<TableColumnKey, boolean>;
	kanbanHidden: string[];
};

function defaults(): ViewSettings {
	return {
		table: {
			type: true,
			assignee: true,
			priority: true,
			state: true,
			due: true,
			link: true,
		},
		kanbanHidden: ["closed"],
	};
}

function load(): ViewSettings {
	const base = defaults();
	if (!browser) return base;
	try {
		const raw = window.localStorage.getItem(VIEW_SETTINGS_STORAGE_KEY);
		if (!raw) return base;
		const parsed = JSON.parse(raw);
		if (parsed && typeof parsed === "object") {
			for (const key of Object.keys(base.table) as TableColumnKey[]) {
				if (typeof parsed.table?.[key] === "boolean") {
					base.table[key] = parsed.table[key];
				}
			}
			if (Array.isArray(parsed.kanbanHidden)) {
				base.kanbanHidden = (parsed.kanbanHidden as unknown[]).filter(
					(slug): slug is string => typeof slug === "string",
				);
			}
		}
	} catch {
		return base;
	}
	return base;
}

function persist(settings: ViewSettings): void {
	if (!browser) return;
	try {
		window.localStorage.setItem(
			VIEW_SETTINGS_STORAGE_KEY,
			JSON.stringify({
				table: settings.table,
				kanbanHidden: settings.kanbanHidden,
			}),
		);
	} catch {
		return;
	}
}

export const viewSettings = $state<ViewSettings>(load());

export function toggleTableColumn(key: TableColumnKey): void {
	viewSettings.table[key] = !viewSettings.table[key];
	persist(viewSettings);
}

export function toggleKanbanColumn(slug: string): void {
	if (viewSettings.kanbanHidden.includes(slug)) {
		viewSettings.kanbanHidden = viewSettings.kanbanHidden.filter(
			(hidden) => hidden !== slug,
		);
	} else {
		viewSettings.kanbanHidden = [...viewSettings.kanbanHidden, slug];
	}
	persist(viewSettings);
}

export function isKanbanColumnHidden(slug: string): boolean {
	return viewSettings.kanbanHidden.includes(slug);
}
