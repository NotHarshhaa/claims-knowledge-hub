"use client";

import { useActionState } from "react";
import { reopenClaim } from "@/app/actions";
import { TextAreaField } from "@/components/form-fields";
import { FormStatus } from "@/components/form-status";
import { Button } from "@/components/ui/button";

export function ReopenForm({ claimId }: { claimId: string }) {
  const [state, action, isPending] = useActionState(reopenClaim.bind(null, claimId), {
    attempt: 0,
  });
  return (
    <details open={state.attempt > 0 || undefined} className="mt-6 max-w-prose">
      <summary className="w-fit cursor-pointer">
        <span className="text-link-bracketed">Reopen this claim</span>
      </summary>
      <form key={state.attempt} action={action} className="mt-3 flex flex-col gap-3">
        <TextAreaField
          name="reason"
          label="Why it is being reopened"
          required
          rows={3}
          defaultValue={state.values?.reason}
          help="New claims will no longer be compared with it. The outcome above is kept as a note."
        />
        <FormStatus error={state.error} />
        <Button type="submit" variant="outline" disabled={isPending} className="self-start">
          {isPending ? "Reopening claim" : "Reopen claim"}
        </Button>
      </form>
    </details>
  );
}
