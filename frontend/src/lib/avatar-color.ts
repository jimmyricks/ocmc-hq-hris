const AVATAR_FALLBACK_COLORS = [
  "#b91c1c",
  "#c2410c",
  "#b45309",
  "#a16207",
  "#4d7c0f",
  "#15803d",
  "#047857",
  "#0f766e",
  "#0e7490",
  "#0369a1",
  "#1d4ed8",
  "#4338ca",
  "#6d28d9",
  "#7e22ce",
  "#a21caf",
  "#be185d",
  "#be123c",
] as const;

export function hashAvatarSeed(seed: string): number {
  let hash = 2166136261;
  for (let index = 0; index < seed.length; index += 1) {
    hash ^= seed.charCodeAt(index);
    hash = Math.imul(hash, 16777619);
  }
  return hash >>> 0;
}

export function avatarColorFor(seed: string | null | undefined): string | null {
  const normalized = seed?.trim().toLowerCase();
  if (!normalized) return null;
  return AVATAR_FALLBACK_COLORS[
    hashAvatarSeed(normalized) % AVATAR_FALLBACK_COLORS.length
  ];
}

export function avatarFallbackStyle(seed: string | null | undefined): string {
  const color = avatarColorFor(seed);
  return color ? `background-color: ${color}; color: #ffffff` : "";
}
