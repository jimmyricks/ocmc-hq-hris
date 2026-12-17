import { StyleSheet, useWindowDimensions } from "react-native";
import Svg, { Circle, Defs, RadialGradient, Stop } from "react-native-svg";
import { useColorScheme } from "@/hooks/useColorScheme";

// Decorative background: small soft blue/red/yellow blobs anchored to the
// bottom half of the screen. Rendered behind content; purely visual.
export function GradientBlobs() {
  const { width, height } = useWindowDimensions();
  const scheme = useColorScheme();
  const opacity = scheme === "dark" ? 0.16 : 0.28;

  const areaH = height * 0.52;
  const size = Math.max(width, areaH) * 1.1;

  return (
    <Svg
      width={width}
      height={areaH}
      style={[StyleSheet.absoluteFill, { top: 0 }]}
      pointerEvents="none"
    >
      <Defs>
        <RadialGradient id="blobBlue" cx="50%" cy="50%" r="50%">
          <Stop offset="0%" stopColor="#60a5fa" stopOpacity={opacity} />
          <Stop offset="100%" stopColor="#60a5fa" stopOpacity={0} />
        </RadialGradient>
        <RadialGradient id="blobRed" cx="50%" cy="50%" r="50%">
          <Stop offset="0%" stopColor="#f87171" stopOpacity={opacity * 0.85} />
          <Stop offset="100%" stopColor="#f87171" stopOpacity={0} />
        </RadialGradient>
        <RadialGradient id="blobYellow" cx="50%" cy="50%" r="50%">
          <Stop offset="0%" stopColor="#facc15" stopOpacity={opacity * 0.8} />
          <Stop offset="100%" stopColor="#facc15" stopOpacity={0} />
        </RadialGradient>
      </Defs>
      {/* blue — bottom left, largest */}
      <Circle cx={width * 0.1} cy={areaH * 0.28} r={size * 0.5} fill="url(#blobBlue)" />
      {/* red — mid right */}
      <Circle cx={width * 0.92} cy={areaH * 0.12} r={size * 0.36} fill="url(#blobRed)" />
      {/* yellow — bottom right, smallest */}
      <Circle cx={width * 0.55} cy={areaH * 0.75} r={size * 0.28} fill="url(#blobYellow)" />
    </Svg>
  );
}
