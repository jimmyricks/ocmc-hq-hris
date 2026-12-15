/**
 * Shared form-validation helpers.
 *
 * Standard for all forms in this app:
 * - Native attributes first: `required`, `type`, `min`/`max`, `maxlength`.
 * - Inline `Field.Error` for anything native validation cannot express
 *   (whitespace-only text, cross-field rules, duplicates, server validation).
 *   Never use a toast for validation — toasts render below modal overlays.
 * - Wire `data-invalid` on `Field.Field` and `aria-invalid` on the control.
 * - Toasts are reserved for network/server failures, never for user input.
 */
export interface FormErrorsApi {
  readonly errors: Record<string, string>;
  setError(field: string, message: string): void;
  clearError(field: string): void;
  clearAll(): void;
  hasErrors(): boolean;
  /** Error message for a field, or undefined — use in aria-invalid/aria-describedby wiring. */
  forField(field: string): string | undefined;
  /** True when valid. Sets/clears `${label} is required.` for blank or whitespace-only text. */
  requireText(field: string, value: string | null | undefined, label: string): boolean;
  /** True when valid. value must be a positive number when `allowZero` is false. */
  requirePositiveNumber(
    field: string,
    value: string | number | null | undefined,
    label: string,
    options?: { allowZero?: boolean },
  ): boolean;
  /** True when valid. Requires an absolute http(s) URL. */
  requireUrl(field: string, value: string | null | undefined, label: string): boolean;
  /** Map zod issues into the bag, keyed by first path segment. Returns true when there were none. */
  applyZodIssues(issues: { path: PropertyKey[]; message: string }[]): boolean;
}

export function createFormErrors(): FormErrorsApi {
  const errors = $state<Record<string, string>>({});

  function setError(field: string, message: string) {
    errors[field] = message;
  }

  function clearError(field: string) {
    delete errors[field];
  }

  function clearAll() {
    for (const key of Object.keys(errors)) delete errors[key];
  }

  function hasErrors() {
    return Object.keys(errors).length > 0;
  }

  function forField(field: string) {
    return errors[field];
  }

  function requireText(
    field: string,
    value: string | null | undefined,
    label: string,
  ): boolean {
    if (!value?.trim()) {
      errors[field] = `${label} is required.`;
      return false;
    }
    delete errors[field];
    return true;
  }

  function requirePositiveNumber(
    field: string,
    value: string | number | null | undefined,
    label: string,
    options?: { allowZero?: boolean },
  ): boolean {
    const numeric = typeof value === "number" ? value : Number(value);
    const blank = value === null || value === undefined || value === "";
    const valid =
      !blank && Number.isFinite(numeric) && (options?.allowZero ? numeric >= 0 : numeric > 0);
    if (!valid) {
      errors[field] = blank
        ? `${label} is required.`
        : `${label} must be ${options?.allowZero ? "zero or more" : "greater than zero"}.`;
      return false;
    }
    delete errors[field];
    return true;
  }

  function requireUrl(
    field: string,
    value: string | null | undefined,
    label: string,
  ): boolean {
    const trimmed = value?.trim() ?? "";
    if (!trimmed) {
      errors[field] = `${label} is required.`;
      return false;
    }
    try {
      const url = new URL(trimmed);
      if (url.protocol !== "http:" && url.protocol !== "https:") throw new Error("bad protocol");
    } catch {
      errors[field] = `Enter a valid URL, including https://`;
      return false;
    }
    delete errors[field];
    return true;
  }

  function applyZodIssues(issues: { path: PropertyKey[]; message: string }[]): boolean {
    for (const issue of issues) {
      const key = String(issue.path[0] ?? "form");
      if (!(key in errors)) errors[key] = issue.message;
    }
    return issues.length === 0;
  }

  return {
    get errors() {
      return errors;
    },
    setError,
    clearError,
    clearAll,
    hasErrors,
    forField,
    requireText,
    requirePositiveNumber,
    requireUrl,
    applyZodIssues,
  };
}
