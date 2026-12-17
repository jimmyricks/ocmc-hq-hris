// Tiny pub/sub so task mutations (create, edit, workflow moves, delete) can
// tell mounted task lists to refresh silently — instead of remounting them
// on every navigation focus.

type Listener = () => void;

const listeners = new Set<Listener>();

export function subscribeTaskChanges(listener: Listener): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export function emitTaskChanged(): void {
  for (const listener of listeners) listener();
}
