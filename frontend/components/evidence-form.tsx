"use client";

import { useActionState } from "react";
import { uploadEvidence } from "@/app/actions";
import { FormStatus } from "@/components/form-status";
import { Button } from "@/components/ui/button";
import { Field, FieldDescription, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";
import { Textarea } from "@/components/ui/textarea";
import { label } from "@/lib/format";

const TYPES = [
  "incident_report",
  "policy_document",
  "vehicle_photographs",
  "property_photographs",
  "witness_statement",
  "traffic_camera_footage",
  "dashcam_footage",
  "telematics_data",
  "repair_estimate",
  "contractor_report",
  "fire_report",
  "weather_report",
  "other",
];

export function EvidenceForm({ claimId }: { claimId: string }) {
  const [state, action, isPending] = useActionState(uploadEvidence.bind(null, claimId), {
    attempt: 0,
  });
  return (
    <details open={state.attempt > 0 || undefined}>
      <summary className="w-fit cursor-pointer">
        <span className="text-link-bracketed">Add evidence</span>
      </summary>
      <form key={state.attempt} action={action} className="mt-3 flex flex-col gap-3">
        <Field>
          <FieldLabel htmlFor="evidence-file">File</FieldLabel>
          <Input
            id="evidence-file"
            name="file"
            type="file"
            required
            accept="application/pdf,image/png,image/jpeg,text/plain"
          />
          <FieldDescription>PDF, PNG, JPEG or plain text, up to 10 MB.</FieldDescription>
        </Field>
        <Field>
          <FieldLabel htmlFor="evidence-title">Title</FieldLabel>
          <Input
            id="evidence-title"
            name="title"
            required
            maxLength={255}
            defaultValue={state.values?.title}
          />
        </Field>
        <Field>
          <FieldLabel htmlFor="evidence-type">Type</FieldLabel>
          <NativeSelect
            id="evidence-type"
            name="evidence_type"
            defaultValue={state.values?.evidence_type}
            className="w-full"
          >
            {TYPES.map((type) => (
              <NativeSelectOption key={type} value={type}>
                {label(type)}
              </NativeSelectOption>
            ))}
          </NativeSelect>
        </Field>
        <Field>
          <FieldLabel htmlFor="evidence-description">What it shows (optional)</FieldLabel>
          <Textarea
            id="evidence-description"
            name="description"
            maxLength={4000}
            defaultValue={state.values?.description}
          />
          <FieldDescription>
            Describe photographs here, so they can be compared with the rest of the file.
          </FieldDescription>
        </Field>
        <Field>
          <FieldLabel htmlFor="evidence-dated">Date of the document (optional)</FieldLabel>
          <Input
            id="evidence-dated"
            name="dated"
            type="date"
            defaultValue={state.values?.dated}
          />
        </Field>
        <FormStatus error={state.error} success={state.success} />
        <Button type="submit" variant="outline" disabled={isPending} className="self-start">
          {isPending ? "Adding file" : "Add file"}
        </Button>
      </form>
    </details>
  );
}
