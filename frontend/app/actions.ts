"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { api } from "@/lib/api";
import { type FormState, json, textValues, toMessage } from "@/lib/form-state";
import type { AnalysisDetail, ClaimDetail, SourceSummary } from "@/types/api";

const claimPath = (claimId: string) => `/claims/${encodeURIComponent(claimId)}`;

const ATTRIBUTES = [
  "coverage_context",
  "liability_context",
  "vehicle_use",
  "loss_type",
  "damage_category",
  "incident_context",
  "severity",
];

/** The claim form as the API expects it, with the classification in its own object. */
function toClaim(values: Record<string, string>) {
  const { policy_exclusions = "", ...rest } = values;
  const isAttribute = ([name]: [string, string]) => ATTRIBUTES.includes(name);
  const entries = Object.entries(rest);
  return {
    ...Object.fromEntries(entries.filter((entry) => !isAttribute(entry))),
    attributes: {
      ...Object.fromEntries(entries.filter(isAttribute)),
      policy_exclusions: policy_exclusions.split(",").filter((item) => item.trim()),
    },
  };
}

export async function createClaim(previous: FormState, form: FormData): Promise<FormState> {
  const values = textValues(form);
  let created: ClaimDetail;
  try {
    created = await api<ClaimDetail>("/claims", json("POST", toClaim(values)));
  } catch (error) {
    return { error: toMessage(error), values, attempt: previous.attempt + 1 };
  }
  redirect(`/claims/${created.claim_id}`);
}

export async function editClaim(
  claimId: string,
  version: number,
  previous: FormState,
  form: FormData,
): Promise<FormState> {
  const values = textValues(form);
  try {
    await api<ClaimDetail>(claimPath(claimId), json("PUT", { ...toClaim(values), version }));
  } catch (error) {
    return { error: toMessage(error), values, attempt: previous.attempt + 1 };
  }
  revalidatePath("/", "layout");
  redirect(`/claims/${claimId}`);
}

export async function runAnalysis(
  claimId: string,
  previous: FormState,
  _form: FormData,
): Promise<FormState> {
  void _form;
  const attempt = previous.attempt + 1;
  try {
    await api<AnalysisDetail>(`${claimPath(claimId)}/analyses`, { method: "POST" });
  } catch (error) {
    return { error: toMessage(error), attempt };
  }
  revalidatePath("/", "layout");
  // Leaves an earlier analysis, if one was open, and shows the new one.
  redirect(`/claims/${claimId}`);
}

export async function uploadEvidence(
  claimId: string,
  previous: FormState,
  form: FormData,
): Promise<FormState> {
  const attempt = previous.attempt + 1;
  const { title = "", evidence_type = "", description = "", dated = "" } = textValues(form);
  const values = { title, evidence_type, description, dated };
  const file = form.get("file");
  if (!(file instanceof File) || file.size === 0) {
    return { error: "Choose a file to add.", values, attempt };
  }
  const body = new FormData();
  for (const [name, value] of Object.entries(values)) if (value) body.set(name, value);
  body.set("file", file);
  try {
    const source = await api<SourceSummary>(`${claimPath(claimId)}/evidence`, {
      method: "POST",
      body,
    });
    revalidatePath("/", "layout");
    return { success: `Added as ${source.ref}. Run the analysis again to include it.`, attempt };
  } catch (error) {
    return { error: toMessage(error), values, attempt };
  }
}

export async function addNote(
  claimId: string,
  previous: FormState,
  form: FormData,
): Promise<FormState> {
  const attempt = previous.attempt + 1;
  const values = textValues(form);
  try {
    const note = await api<SourceSummary>(
      `${claimPath(claimId)}/notes`,
      json("POST", { ...values, dated: values.dated || null }),
    );
    revalidatePath("/", "layout");
    return { success: `Added as ${note.ref}. Run the analysis again to include it.`, attempt };
  } catch (error) {
    return { error: toMessage(error), values, attempt };
  }
}

export async function withdrawSource(
  ref: string,
  previous: FormState,
  _form: FormData,
): Promise<FormState> {
  void _form;
  const attempt = previous.attempt + 1;
  try {
    await api<SourceSummary>(`/sources/${encodeURIComponent(ref)}/withdraw`, { method: "POST" });
  } catch (error) {
    return { error: toMessage(error), attempt };
  }
  revalidatePath("/", "layout");
  return { success: "Withdrawn. New analyses will leave it out.", attempt };
}

export async function resolveClaim(
  claimId: string,
  previous: FormState,
  form: FormData,
): Promise<FormState> {
  const attempt = previous.attempt + 1;
  const values = textValues(form);
  const fail = (error: string) => ({ error, values, attempt });

  const steps = [];
  for (let row = 1; values[`step_${row}`] !== undefined; row++) {
    const code = values[`step_${row}`];
    if (!code) continue;
    const finding = values[`finding_${row}`]?.trim();
    if (!finding) return fail("Say what you learned from each step you chose.");
    steps.push({ code, finding, source_ref: values[`source_${row}`] });
  }
  try {
    await api<ClaimDetail>(
      `${claimPath(claimId)}/resolution`,
      json("POST", {
        outcome: values.outcome,
        summary: values.summary,
        liability_context: values.liability_context,
        liability_finding: values.liability_finding,
        applied_exclusion: values.applied_exclusion || null,
        settlement_amount: values.settlement_amount ? Number(values.settlement_amount) : null,
        resolved_date: values.resolved_date,
        investigation_steps: steps,
      }),
    );
  } catch (error) {
    return fail(toMessage(error));
  }
  revalidatePath("/", "layout");
  redirect(`/claims/${claimId}`);
}

export async function reopenClaim(
  claimId: string,
  previous: FormState,
  form: FormData,
): Promise<FormState> {
  const attempt = previous.attempt + 1;
  const { reason = "" } = textValues(form);
  try {
    await api<ClaimDetail>(`${claimPath(claimId)}/reopen`, json("POST", { reason }));
  } catch (error) {
    return { error: toMessage(error), values: { reason }, attempt };
  }
  revalidatePath("/", "layout");
  redirect(`/claims/${claimId}`);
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
    await api<AnalysisDetail>(
      `/analyses/${encodeURIComponent(analysisId)}/review`,
      json("POST", { decision, notes }),
    );
  } catch (error) {
    return { error: toMessage(error), values, attempt };
  }
  revalidatePath("/", "layout");
  return { success: "Your review was saved.", values, attempt };
}
