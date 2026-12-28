<script lang="ts">
	import { Avatar as AvatarPrimitive } from "bits-ui";
	import { avatarFallbackStyle } from "$lib/avatar-color.js";
	import { cn } from "$lib/utils.js";

	let {
		ref = $bindable(null),
		class: className,
		seed,
		style,
		...restProps
	}: AvatarPrimitive.FallbackProps & { seed?: string | null } = $props();

	const hashedStyle = $derived.by(() => {
		const colorStyle = avatarFallbackStyle(seed);
		if (!colorStyle) return style;
		return style ? `${colorStyle}; ${style}` : colorStyle;
	});
</script>

<AvatarPrimitive.Fallback
	bind:ref
	data-slot="avatar-fallback"
	class={cn(
		"bg-muted text-muted-foreground rounded-full flex size-full items-center justify-center text-sm group-data-[size=sm]/avatar:text-xs",
		className
	)}
	style={hashedStyle}
	{...restProps}
/>
