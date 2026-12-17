import { SplashScreen, Stack } from "expo-router";
import {
  useFonts,
  Figtree_400Regular,
  Figtree_500Medium,
  Figtree_600SemiBold,
  Figtree_700Bold,
  Figtree_800ExtraBold,
} from "@expo-google-fonts/figtree";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { useEffect } from "react";
import { SessionProvider, useSession } from "@/lib/session";
import { ModeProvider, type ModeStorage } from "@/providers/mode-provider";
import * as SecureStore from "expo-secure-store";

// Persists the light/dark/system choice across launches via SecureStore.
const modeStorage: ModeStorage = {
  getItem: (key) => SecureStore.getItemAsync(key),
  setItem: (key, value) => SecureStore.setItemAsync(key, value),
};

export default function Root() {
  return (
    <GestureHandlerRootView style={{ flex: 1 }}>
      <ModeProvider storage={modeStorage} defaultMode="dark">
        <SessionProvider>
          <SplashScreenController />
          <RootNavigator />
        </SessionProvider>
      </ModeProvider>
    </GestureHandlerRootView>
  );
}

function SplashScreenController() {
  const { status } = useSession();
  const [fontsLoaded] = useFonts({
    Figtree_400Regular,
    Figtree_500Medium,
    Figtree_600SemiBold,
    Figtree_700Bold,
    Figtree_800ExtraBold,
  });

  useEffect(() => {
    if (status !== "loading" && fontsLoaded) {
      SplashScreen.hide();
    }
  }, [status, fontsLoaded]);

  return null;
}

function RootNavigator() {
  const { status } = useSession();

  // While the stored session is being restored, neither Protected guard
  // passes and the navigator warns that every route is inaccessible.
  // The splash screen is still covering the UI, so render nothing yet.
  if (status === "loading") return null;

  return (
    <Stack screenOptions={{ headerShown: false }}>
      <Stack.Protected guard={status === "signed-in"}>
        <Stack.Screen name="(app)" />
      </Stack.Protected>
      <Stack.Protected guard={status === "signed-out"}>
        <Stack.Screen name="sign-in" />
      </Stack.Protected>
    </Stack>
  );
}
