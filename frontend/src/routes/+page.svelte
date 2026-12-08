<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { hasSessionHint } from '$lib/auth';

	onMount(() => {
		goto(hasSessionHint() ? '/dashboard' : '/login');
	});
</script>

<div class="flex h-dvh items-center justify-center">
	<p class="text-base-content/60">Loading...</p>
</div>
