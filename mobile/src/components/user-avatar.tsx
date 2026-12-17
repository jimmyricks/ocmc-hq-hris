import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { absoluteApiUrl } from "@/api/config";
import type { ViewStyle } from "react-native";

export function userInitials(name: string | null | undefined): string {
  return (
    (name ?? "")
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part.charAt(0).toUpperCase())
      .join("") || "?"
  );
}

export function UserAvatar({
  name,
  avatarUrl,
  size = 28,
  style,
}: {
  name?: string | null;
  avatarUrl?: string | null;
  size?: number;
  style?: ViewStyle;
}) {
  return (
    <Avatar size={size} style={style}>
      {avatarUrl ? <AvatarImage source={{ uri: absoluteApiUrl(avatarUrl) }} /> : null}
      <AvatarFallback textStyle={{ fontSize: Math.max(10, size * 0.38), fontWeight: "700" }}>
        {userInitials(name)}
      </AvatarFallback>
    </Avatar>
  );
}
