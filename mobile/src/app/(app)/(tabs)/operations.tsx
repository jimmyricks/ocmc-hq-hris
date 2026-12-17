import { Boxes } from "lucide-react-native";
import { ScreenHeader } from "@/components/screen-header";
import { ComingSoon } from "@/components/coming-soon";
import { View } from "@/components/ui/view";
import { useColor } from "@/hooks/useColor";

export default function OperationsScreen() {
  const backgroundColor = useColor("background");

  return (
    <View style={{ flex: 1, backgroundColor }}>
      <ScreenHeader title="Operations" />
      <ComingSoon
        icon={Boxes}
        title="Operations"
        message="HRIS and inventory tools are coming soon."
      />
    </View>
  );
}
