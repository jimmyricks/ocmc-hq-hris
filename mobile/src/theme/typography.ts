// Figtree — same family as the web app (frontend uses @fontsource-variable/figtree).
// React Native can't use variable-font weight axes, so individual weights are
// loaded and fontWeight styles are mapped to the matching family.

export const FIGTREE = {
  regular: "Figtree_400Regular",
  medium: "Figtree_500Medium",
  semibold: "Figtree_600SemiBold",
  bold: "Figtree_700Bold",
  extrabold: "Figtree_800ExtraBold",
} as const;

export function figtreeFamily(fontWeight: unknown): string {
  if (fontWeight === "bold") return FIGTREE.bold;
  if (fontWeight === "normal") return FIGTREE.regular;
  const w = typeof fontWeight === "number" ? fontWeight : parseInt(String(fontWeight), 10);
  if (Number.isNaN(w)) return FIGTREE.regular;
  if (w >= 800) return FIGTREE.extrabold;
  if (w >= 700) return FIGTREE.bold;
  if (w >= 600) return FIGTREE.semibold;
  if (w >= 500) return FIGTREE.medium;
  return FIGTREE.regular;
}
