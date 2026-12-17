import type { ReactNode } from "react";
import { Badge } from "@/components/ui/badge";

interface MetaBadgeProps {
  bg: string;
  fg: string;
  children: ReactNode;
}

// Compact status chip built on the BNA Badge so shape, radius and typography
// stay consistent with the design system while keeping semantic colors.
export function MetaBadge({ bg, fg, children }: MetaBadgeProps) {
  return (
    <Badge
      variant="secondary"
      style={{ backgroundColor: bg, paddingVertical: 3, paddingHorizontal: 9 }}
      textStyle={{ color: fg, fontSize: 11, fontWeight: "600" }}
    >
      {children}
    </Badge>
  );
}
