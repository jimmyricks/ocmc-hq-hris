// Workspace switching has been retired. These no-op helpers remain only so
// stale imports fail soft instead of resurrecting a persisted active workspace.
export function getActiveWorkspaceId(): string | null {
  return null;
}

export function setActiveWorkspaceId(_workspaceId: string | null): void {}

export function clearActiveWorkspaceId(): void {}
