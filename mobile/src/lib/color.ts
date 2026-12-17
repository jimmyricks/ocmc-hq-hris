// Hex color helpers for deriving tinted backgrounds from project colors.

function hexToRgb(hex: string): [number, number, number] | null {
  const m = /^#?([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(hex.trim());
  if (!m) return null;
  let h = m[1];
  if (h.length === 3) h = h.split("").map((c) => c + c).join("");
  const n = parseInt(h, 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

function rgbToHex(r: number, g: number, b: number): string {
  const c = (v: number) => Math.round(Math.min(255, Math.max(0, v))).toString(16).padStart(2, "0");
  return `#${c(r)}${c(g)}${c(b)}`;
}

// Mixes `fg` into `bg` at the given weight (0-1) and returns a hex color.
// Returns null when `fg` is not a parseable hex color.
export function mixHex(fg: string, bg: string, weight = 0.15): string | null {
  const f = hexToRgb(fg);
  const b = hexToRgb(bg);
  if (!f || !b) return null;
  return rgbToHex(
    f[0] * weight + b[0] * (1 - weight),
    f[1] * weight + b[1] * (1 - weight),
    f[2] * weight + b[2] * (1 - weight),
  );
}
