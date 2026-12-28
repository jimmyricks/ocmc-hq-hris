import type { Component } from "svelte";

import FolderIcon from "phosphor-svelte/lib/Folder";
import BriefcaseIcon from "phosphor-svelte/lib/Briefcase";
import RocketIcon from "phosphor-svelte/lib/RocketLaunch";
import CodeIcon from "phosphor-svelte/lib/Code";
import PaletteIcon from "phosphor-svelte/lib/Palette";
import MegaphoneIcon from "phosphor-svelte/lib/Megaphone";
import MusicNoteIcon from "phosphor-svelte/lib/MusicNotes";
import PosterIcon from "phosphor-svelte/lib/ImageSquare";
import VideoIcon from "phosphor-svelte/lib/VideoCamera";
import PhotoIcon from "phosphor-svelte/lib/Camera";
import MicIcon from "phosphor-svelte/lib/MicrophoneStage";
import StarIcon from "phosphor-svelte/lib/Star";
import BookIcon from "phosphor-svelte/lib/BookOpen";
import FlagIcon from "phosphor-svelte/lib/Flag";
import TrophyIcon from "phosphor-svelte/lib/Trophy";
import GlobeIcon from "phosphor-svelte/lib/Globe";

export const PROJECT_ICONS: Record<string, Component> = {
	folder: FolderIcon,
	briefcase: BriefcaseIcon,
	rocket: RocketIcon,
	code: CodeIcon,
	design: PaletteIcon,
	marketing: MegaphoneIcon,
	music: MusicNoteIcon,
	poster: PosterIcon,
	video: VideoIcon,
	photo: PhotoIcon,
	mic: MicIcon,
	star: StarIcon,
	book: BookIcon,
	flag: FlagIcon,
	trophy: TrophyIcon,
	globe: GlobeIcon,
};

export const ICON_OPTIONS = [
	{ value: "folder", label: "Folder", icon: FolderIcon },
	{ value: "music", label: "Music", icon: MusicNoteIcon },
	{ value: "poster", label: "Poster", icon: PosterIcon },
	{ value: "video", label: "Video", icon: VideoIcon },
	{ value: "photo", label: "Photo", icon: PhotoIcon },
	{ value: "mic", label: "Microphone", icon: MicIcon },
	{ value: "briefcase", label: "Briefcase", icon: BriefcaseIcon },
	{ value: "rocket", label: "Rocket", icon: RocketIcon },
	{ value: "code", label: "Code", icon: CodeIcon },
	{ value: "design", label: "Design", icon: PaletteIcon },
	{ value: "marketing", label: "Marketing", icon: MegaphoneIcon },
	{ value: "star", label: "Star", icon: StarIcon },
	{ value: "book", label: "Book", icon: BookIcon },
	{ value: "flag", label: "Flag", icon: FlagIcon },
	{ value: "trophy", label: "Trophy", icon: TrophyIcon },
	{ value: "globe", label: "Globe", icon: GlobeIcon },
];

export const PROJECT_TYPE_DEFAULT_ICONS: Record<string, string> = {
	album_ep: "music",
	event: "poster",
	general: "folder",
};

export function projectIcon(value: string | null | undefined): Component {
	return (value && PROJECT_ICONS[value]) || FolderIcon;
}
