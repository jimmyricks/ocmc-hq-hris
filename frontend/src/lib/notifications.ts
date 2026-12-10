import { writable } from "svelte/store";

export type Notice = {
  id: number;
  kind: "success" | "error";
  message: string;
};

export const notices = writable<Notice[]>([]);

// Error shown inside the topmost modal <dialog>. Toasts are suppressed while
// a modal is open, so errors must surface inside the dialog itself.
export const dialogError = writable<string | null>(null);

let nextId = 1;

function modalDialogOpen(): boolean {
  return (
    typeof document !== "undefined" &&
    document.querySelector("dialog:modal") !== null
  );
}

function notify(kind: Notice["kind"], message: string): number {
  if (kind === "error" && modalDialogOpen()) {
    dialogError.set(message);
    return -1;
  }
  if (kind === "success") dialogError.set(null);
  const id = nextId++;
  notices.update((items) => [...items, { id, kind, message }]);
  return id;
}

export function dismiss(id: number) {
  notices.update((items) => items.filter((item) => item.id !== id));
}

export function clearDialogError() {
  dialogError.set(null);
}

export const toast = {
  success: (message: string) => notify("success", message),
  error: (message: string) => notify("error", message),
};
