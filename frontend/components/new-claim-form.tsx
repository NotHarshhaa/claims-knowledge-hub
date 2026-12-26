"use client";

import { useActionState } from "react";
import { createClaim } from "@/app/actions";
import { FormStatus } from "@/components/form-status";
import { Button } from "@/components/ui/button";
import {
  Field,
  FieldDescription,
  FieldGroup,
  FieldLabel,
  FieldLegend,
  FieldSet,
} from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";
import { Textarea } from "@/components/ui/textarea";
import { label } from "@/lib/format";

const COVERAGE = ["unknown", "active_policy", "lapsed_policy", "coverage_in_question"];
const LIABILITY = [
  "unknown",
  "under_investigation",
  "insured_at_fault",
  "third_party_at_fault",
  "shared_fault",
  "not_applicable",
];
const VEHICLE_USE = ["unknown", "personal", "commercial_delivery", "not_applicable"];

export function NewClaimForm({
  regions,
  canRestrict,
}: {
  regions: string[];
  canRestrict: boolean;
}) {
  const [state, action, isPending] = useActionState(createClaim, { attempt: 0 });
  const values = state.values ?? {};

  const text = (name: string, title: string, props: React.ComponentProps<"input"> = {}) => (
    <Field>
      <FieldLabel htmlFor={name}>{title}</FieldLabel>
      <Input id={name} name={name} required maxLength={255} defaultValue={values[name]} {...props} />
    </Field>
  );
  const select = (name: string, title: string, options: string[]) => (
    <Field>
      <FieldLabel htmlFor={name}>{title}</FieldLabel>
      <NativeSelect
        id={name}
        name={name}
        defaultValue={values[name] ?? options[0]}
        className="w-full"
      >
        {options.map((option) => (
          <NativeSelectOption key={option} value={option}>
            {label(option)}
          </NativeSelectOption>
        ))}
      </NativeSelect>
    </Field>
  );

  return (
    <form
      key={state.attempt}
      action={action}
      className="flex max-w-3xl flex-col gap-10 rounded-lg border-[0.5px] bg-card p-5 sm:p-6"
    >
      <FieldSet>
        <FieldLegend>What happened</FieldLegend>
        <FieldGroup>
          {text("title", "Short title")}
          <Field>
            <FieldLabel htmlFor="description">Description of the incident</FieldLabel>
            <Textarea
              id="description"
              name="description"
              required
              rows={5}
              maxLength={20000}
              defaultValue={values.description}
            />
            <FieldDescription>
              Say how and where it happened. This is what past claims are matched against.
            </FieldDescription>
          </Field>
          <Field>
            <FieldLabel htmlFor="damage_description">Description of the damage</FieldLabel>
            <Textarea
              id="damage_description"
              name="damage_description"
              required
              maxLength={20000}
              defaultValue={values.damage_description}
            />
          </Field>
          <div className="grid gap-5 sm:grid-cols-2">
            {text("incident_date", "Date of loss", { type: "date" })}
            {text("reported_date", "Date reported", { type: "date" })}
          </div>
          {text("location", "Location")}
        </FieldGroup>
      </FieldSet>

      <FieldSet>
        <FieldLegend>Policy and claimant</FieldLegend>
        <FieldGroup>
          <div className="grid gap-5 sm:grid-cols-2">
            {text("claimant_name", "Claimant name")}
            {text("policy_number", "Policy number", { maxLength: 64 })}
            {select("line_of_business", "Type of insurance", ["auto", "property", "marine"])}
            {select("region", "Region", regions)}
          </div>
          {text("asset", "Vehicle, property or vessel")}
          {canRestrict && select("sensitivity", "Who can see it", ["standard", "restricted"])}
        </FieldGroup>
      </FieldSet>

      <FieldSet>
        <FieldLegend>What you know so far</FieldLegend>
        <FieldDescription>Leave anything you are unsure of as not known.</FieldDescription>
        <FieldGroup>
          <div className="grid gap-5 sm:grid-cols-3">
            {select("coverage_context", "Policy status", COVERAGE)}
            {select("liability_context", "Liability", LIABILITY)}
            {select("vehicle_use", "Vehicle use", VEHICLE_USE)}
          </div>
          <Field>
            <FieldLabel htmlFor="policy_exclusions">Policy exclusions (optional)</FieldLabel>
            <Input
              id="policy_exclusions"
              name="policy_exclusions"
              defaultValue={values.policy_exclusions}
            />
            <FieldDescription>
              Separate with commas, for example: racing, commercial delivery use.
            </FieldDescription>
          </Field>
        </FieldGroup>
      </FieldSet>

      <FormStatus error={state.error} />
      <Button type="submit" size="lg" disabled={isPending} className="self-start">
        {isPending ? "Creating claim" : "Create claim"}
      </Button>
    </form>
  );
}
