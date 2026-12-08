export const PROJECT_TYPE_OPTIONS = [
	{
		value: 'album_ep',
		label: 'Album / EP',
		description: 'Release work organized around songs and milestones.',
	},
	{
		value: 'event',
		label: 'Event',
		description: 'Deadline-led collateral for a concert, launch, or event.',
	},
	{
		value: 'general',
		label: 'General',
		description: 'Ongoing work for retainers, brands, and routines.',
	},
] as const;

export type ProjectType = (typeof PROJECT_TYPE_OPTIONS)[number]['value'];

export function projectTypeOf(value: string | null | undefined): ProjectType {
	switch (value) {
		case 'album_ep':
		case 'event':
		case 'general':
			return value;
		default:
			return 'general';
	}
}

export const PROJECT_TYPE_LABELS = Object.fromEntries(
	PROJECT_TYPE_OPTIONS.map(({ value, label }) => [value, label]),
) as Record<ProjectType, string>;
