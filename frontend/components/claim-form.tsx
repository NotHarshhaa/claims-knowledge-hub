"use client";

import { useActionState } from "react";
import { SelectField, TextAreaField, TextField } from "@/components/form-fields";
import { FormStatus } from "@/components/form-status";
import { Button } from "@/components/ui/button";
import { FieldDescription, FieldGroup, FieldLegend, FieldSet } from "@/components/ui/field";
import type { FormState } from "@/lib/form-state";
import { OPTIONS } from "@/lib/format";

const FROM_TEXT = { unknown: "Read from the description" };

/** The form for a new claim, and for editing one when `initial` holds its current values. */
export function ClaimForm({
  action,
  regions,
  canRestrict,
  initial,
}: {
  action: (previous: FormState, form: FormData) => Promise<FormState>;
  regions: string[];
  canRestrict: boolean;
  initial?: Record<string, string>;
}) {
  const [state, submit, isPending] = useActionState(action, { attempt: 0 });
  const values = state.values ?? initial ?? {};
  const isEdit = initial !== undefined;
  const field = (name: string) => ({ name, required: true, defaultValue: values[name] });

  return (
    <form
      key={state.attempt}
      action={submit}
      className="flex max-w-3xl flex-col gap-10 rounded-lg border-[0.5px] bg-card p-5 sm:p-6"
    >
      <FieldSet>
        <FieldLegend>What happened</FieldLegend>
        <FieldGroup>
          <TextField label="Short title" {...field("title")} />
          <TextAreaField
            label="Description of the incident"
            help="Say how and where it happened. This is what past claims are matched against."
            rows={5}
            {...field("description")}
          />
          <TextAreaField label="Description of the damage" {...field("damage_description")} />
          <div className="grid gap-5 sm:grid-cols-2">
            <TextField label="Date of loss" type="date" {...field("incident_date")} />
            <TextField label="Date reported" type="date" {...field("reported_date")} />
          </div>
          <TextField label="Location" {...field("location")} />
        </FieldGroup>
      </FieldSet>

      <FieldSet>
        <FieldLegend>Policy and claimant</FieldLegend>
        <FieldGroup>
          <div className="grid gap-5 sm:grid-cols-2">
            <TextField label="Claimant name" {...field("claimant_name")} />
            <TextField label="Policy number" {...field("policy_number")} maxLength={64} />
            <SelectField
              label="Type of insurance"
              options={OPTIONS.line_of_business}
              {...field("line_of_business")}
            />
            <SelectField label="Region" options={regions} {...field("region")} />
          </div>
          <TextField label="Vehicle, property or vessel" {...field("asset")} />
          {canRestrict && (
            <SelectField
              label="Who can see it"
              options={["standard", "restricted"]}
              names={{
                standard: "Everyone in the region",
                restricted: "Supervisors and admins only",
              }}
              {...field("sensitivity")}
            />
          )}
        </FieldGroup>
      </FieldSet>

      <FieldSet>
        <FieldLegend>What you know so far</FieldLegend>
        <FieldDescription>Leave anything you are unsure of as not known.</FieldDescription>
        <FieldGroup>
          <div className="grid gap-5 sm:grid-cols-3">
            <SelectField
              label="Policy status"
              options={OPTIONS.coverage_context}
              {...field("coverage_context")}
            />
            <SelectField
              label="Liability"
              options={OPTIONS.liability_context}
              {...field("liability_context")}
            />
            <SelectField
              label="Vehicle use"
              options={OPTIONS.vehicle_use}
              {...field("vehicle_use")}
            />
          </div>
          <TextField
            label="Policy exclusions (optional)"
            help="Separate with commas, for example: racing, commercial delivery use."
            {...field("policy_exclusions")}
            required={false}
            maxLength={2000}
          />
        </FieldGroup>
      </FieldSet>

      {isEdit && (
        <FieldSet>
          <FieldLegend>Classification</FieldLegend>
          <FieldDescription>
            Choose a value only if the analysis read the description wrongly.
          </FieldDescription>
          <div className="grid gap-5 sm:grid-cols-2">
            <SelectField
              label="Type of loss"
              options={OPTIONS.loss_type}
              names={FROM_TEXT}
              {...field("loss_type")}
            />
            <SelectField
              label="Circumstances"
              options={OPTIONS.incident_context}
              names={FROM_TEXT}
              {...field("incident_context")}
            />
            <SelectField
              label="Damage"
              options={OPTIONS.damage_category}
              names={FROM_TEXT}
              {...field("damage_category")}
            />
            <SelectField
              label="Severity"
              options={OPTIONS.severity}
              names={FROM_TEXT}
              {...field("severity")}
            />
          </div>
        </FieldSet>
      )}

      <FormStatus error={state.error} />
      <Button type="submit" size="lg" disabled={isPending} className="self-start">
        {isEdit
          ? isPending
            ? "Saving changes"
            : "Save changes"
          : isPending
            ? "Creating claim"
            : "Create claim"}
      </Button>
    </form>
  );
}
