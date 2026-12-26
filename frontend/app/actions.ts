"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { api, ApiError, apiRequest } from "@/lib/api";
import { saveToken } from "@/lib/session";
import type { AnalysisDetail, ClaimDetail, SourceSummary } from "@/types/api";

export interface FormState {
  error?: string;
  success?: string;
  /** What the user typed, so a failed submit does not clear the form. */
  values?: Record<string, string>;
  /** Changes on every submit. Used as a key to redraw the form with `values`. */
  attempt: number;
}

function textValues(form: FormData): Record<string, string> {
  return Object.fromEntries(
    [...form].filter((entry): entry is [string, string] => typeof entry[1] === "string"),
  );
}

/** Turn an API error into a message. Anything else, such as a redirect, is passed on. */
function toMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  throw error;
}

export async function signIn(previous: FormState, form: FormData): Promise<FormState> {
  const attempt = previous.attempt + 1;
  const { email = "", password = "" } = textValues(form);
  try {
    const response = await apiRequest("/auth/login", {
      method: "POST",
      body: new URLSearchParams({ username: email, password }),
    });
    const body = await response.json();
    if (!response.ok) {
      const error = typeof body.detail === "string" ? body.detail : "Enter your email and password.";
      return { error, values: { email }, attempt };
    }
    await saveToken(body.access_token, body.expires_in);
  } catch (error) {
    return { error: toMessage(error), values: { email }, attempt };
  }
  // The form then opens the app with a full page load. See the sign-out route for why.
  return { success: "Signed in.", attempt };
}

export async function createClaim(previous: FormState, form: FormData): Promise<FormState> {
  const values = textValues(form);
  const {
    coverage_context,
    liability_context,
    vehicle_use,
    policy_exclusions = "",
    ...claim
  } = values;
  const fields = Object.fromEntries(Object.entries(claim).filter(([key]) => !key.startsWith("$")));
  let created: ClaimDetail;
  try {
    created = await api<ClaimDetail>("/claims", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ...fields,
        attributes: {
          coverage_context,
          liability_context,
          vehicle_use,
          policy_exclusions: policy_exclusions.split(",").filter((item) => item.trim()),
        },
      }),
    });
  } catch (error) {
    return { error: toMessage(error), values, attempt: previous.attempt + 1 };
  }
  redirect(`/claims/${created.claim_id}`);
}

export async function runAnalysis(
  claimId: string,
  previous: FormState,
  _form: FormData,
): Promise<FormState> {
  void _form;
  const attempt = previous.attempt + 1;
  try {
    await api<AnalysisDetail>(`/claims/${encodeURIComponent(claimId)}/analyses`, {
      method: "POST",
    });
  } catch (error) {
    return { error: toMessage(error), attempt };
  }
  revalidatePath("/", "layout");
  return { attempt };
}

export async function uploadEvidence(
  claimId: string,
  previous: FormState,
  form: FormData,
): Promise<FormState> {
  const attempt = previous.attempt + 1;
  const { title = "", evidence_type = "", description = "" } = textValues(form);
  const values = { title, evidence_type, description };
  const file = form.get("file");
  if (!(file instanceof File) || file.size === 0) {
    return { error: "Choose a file to add.", values, attempt };
  }
  const body = new FormData();
  for (const [name, value] of Object.entries(values)) body.set(name, value);
  body.set("file", file);
  try {
    const source = await api<SourceSummary>(`/claims/${encodeURIComponent(claimId)}/evidence`, {
      method: "POST",
      body,
    });
    revalidatePath(`/claims/${claimId}`);
    return { success: `Added as ${source.ref}. Run the analysis again to include it.`, attempt };
  } catch (error) {
    return { error: toMessage(error), values, attempt };
  }
}

export async function reviewAnalysis(
  analysisId: string,
  previous: FormState,
  form: FormData,
): Promise<FormState> {
  const attempt = previous.attempt + 1;
  const { decision, notes = "" } = textValues(form);
  const values = { decision: decision ?? "", notes };
  if (!decision) return { error: "Choose one of the options.", values, attempt };
  try {
    await api<AnalysisDetail>(`/analyses/${encodeURIComponent(analysisId)}/review`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ decision, notes }),
    });
  } catch (error) {
    return { error: toMessage(error), values, attempt };
  }
  revalidatePath("/", "layout");
  return { success: "Your review was saved.", values, attempt };
}
