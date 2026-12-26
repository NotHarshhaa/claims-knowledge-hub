"use client";

import { useActionState } from "react";
import { resolveClaim } from "@/app/actions";
import { SelectField, TextAreaField, TextField } from "@/components/form-fields";
import { FormStatus } from "@/components/form-status";
import { Button } from "@/components/ui/button";
import { FieldDescription, FieldGroup, FieldLegend, FieldSet } from "@/components/ui/field";
import { label, OPTIONS, STEP_LABELS } from "@/lib/format";
import type { ClaimDetail } from "@/types/api";

const STEP_ROWS = [1, 2, 3];
const SETTLED = OPTIONS.liability_context.filter(
  (code) => code !== "unknown" && code !== "under_investigation",
);

export function ResolveForm({ claim, today }: { claim: ClaimDetail; today: string }) {
  const [state, action, isPending] = useActionState(resolveClaim.bind(null, claim.claim_id), {
    attempt: 0,
  });
  const { attributes } = claim;
  const values: Record<string, string> = state.values ?? {
    resolved_date: today,
    liability_context: SETTLED.includes(attributes.liability_context)
      ? attributes.liability_context
      : SETTLED[0],
  };
  const field = (name: string) => ({ name, defaultValue: values[name] });
  const sources = Object.fromEntries([
    [claim.claim_id, "The claim itself"],
    ...claim.sources.map((source) => [source.ref, `${source.ref}: ${source.title}`]),
  ]);

  return (
    <form
      key={state.attempt}
      action={action}
      className="flex max-w-3xl flex-col gap-10 rounded-lg border-[0.5px] bg-card p-5 sm:p-6"
    >
      <FieldSet>
        <FieldLegend>What was decided</FieldLegend>
        <FieldGroup>
          <div className="grid gap-5 sm:grid-cols-2">
            <SelectField label="Outcome" options={OPTIONS.outcome} {...field("outcome")} />
            <TextField
              label="Date decided"
              type="date"
              required
              max={today}
              min={claim.incident_date}
              {...field("resolved_date")}
            />
            <SelectField label="Liability" options={SETTLED} {...field("liability_context")} />
            <TextField
              label="Liability in your words"
              placeholder="Third party 100% at fault"
              required
              {...field("liability_finding")}
            />
            <TextField
              label="Settlement in US dollars (optional)"
              type="number"
              min={0}
              step="0.01"
              {...field("settlement_amount")}
            />
            <TextField
              label="Exclusion that decided it (optional)"
              list="exclusions"
              help="Later claims are checked for the same exclusion."
              {...field("applied_exclusion")}
              maxLength={64}
            />
            <datalist id="exclusions">
              {attributes.policy_exclusions.map((code) => (
                <option key={code} value={label(code)} />
              ))}
            </datalist>
          </div>
          <TextAreaField
            label="Why it ended this way"
            help="People reading a later, similar claim will see this."
            required
            {...field("summary")}
          />
        </FieldGroup>
      </FieldSet>

      <FieldSet>
        <FieldLegend>What helped the investigation (optional)</FieldLegend>
        <FieldDescription>
          These are suggested as next steps when a similar claim comes in.
        </FieldDescription>
        <div className="flex flex-col gap-6">
          {STEP_ROWS.map((row) => (
            <div
              key={row}
              className="grid gap-4 border-t border-dotted border-pine pt-5 first:border-0 first:pt-0 sm:grid-cols-2"
            >
              <SelectField
                label={`Step ${row}`}
                options={["", ...Object.keys(STEP_LABELS)]}
                names={{ "": "None", ...STEP_LABELS }}
                {...field(`step_${row}`)}
              />
              <SelectField
                label="Where it is recorded"
                options={Object.keys(sources)}
                names={sources}
                {...field(`source_${row}`)}
              />
              <div className="sm:col-span-2">
                <TextField
                  label="What you learned from it"
                  maxLength={1000}
                  {...field(`finding_${row}`)}
                />
              </div>
            </div>
          ))}
        </div>
      </FieldSet>

      <FormStatus error={state.error} />
      <Button type="submit" size="lg" disabled={isPending} className="self-start">
        {isPending ? "Saving outcome" : "Save outcome and close claim"}
      </Button>
    </form>
  );
}
