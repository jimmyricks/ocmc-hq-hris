import { Stack, useLocalSearchParams } from "expo-router";
import { TaskDetailView } from "@/components/tasks/task-detail";
import { View } from "@/components/ui/view";
import { useColor } from "@/hooks/useColor";

export default function NewTaskScreen() {
  const { project_id } = useLocalSearchParams<{ project_id?: string }>();
  const backgroundColor = useColor("background");

  return (
    <View style={{ flex: 1, backgroundColor }}>
      <Stack.Screen options={{ title: "New Task" }} />
      <TaskDetailView createMode defaultProjectId={project_id} />
    </View>
  );
}
