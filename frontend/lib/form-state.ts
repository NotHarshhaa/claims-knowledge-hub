import { ApiError } from "@/lib/api";

export interface FormState {
  error?: string;
  success?: string;
  /** What the user typed, so a failed submit does not clear the form. */
  values?: Record<string, string>;
  /** Changes on every submit. Used as a key to redraw the form with `values`. */
  attempt: number;
}

/** The text fields of a form. Leaves out files and the fields React adds. */
export function textValues(form: FormData): Record<string, string> {
  return Object.fromEntries(
    [...form].filter(
      (entry): entry is [string, string] => typeof entry[1] === "string" && !entry[0].startsWith("$"),
    ),
  );
}

/** Turn an API error into a message. Anything else, such as a redirect, is passed on. */
export function toMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  throw error;
}

export const json = (method: "POST" | "PUT", body: unknown): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});
