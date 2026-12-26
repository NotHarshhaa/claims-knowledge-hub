"use client";

import { useActionState } from "react";
import { reviewAnalysis } from "@/app/actions";
import { FormStatus } from "@/components/form-status";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import type { ReviewDecision } from "@/types/api";

const OPTIONS: { value: ReviewDecision; title: string; help: string }[] = [
  { value: "accepted", title: "Accept", help: "The comparisons and evidence hold up." },
  {
    value: "needs_more_information",
    title: "Needs more information",
    help: "Something is missing before I can rely on it.",
  },
  { value: "rejected", title: "Reject", help: "It is wrong or misleading." },
];

export function ReviewForm({
  analysisId,
  decision,
  notes,
}: {
  analysisId: string;
  decision: ReviewDecision | null;
  notes: string | null;
}) {
  const [state, action, isPending] = useActionState(reviewAnalysis.bind(null, analysisId), {
    attempt: 0,
  });
  const chosen = state.values?.decision ?? decision;
  return (
    <form key={state.attempt} action={action} className="flex max-w-3xl flex-col gap-4">
      <fieldset className="grid gap-2 sm:grid-cols-3">
        <legend className="sr-only">Your view of this analysis</legend>
        {OPTIONS.map((option) => (
          <label
            key={option.value}
            className="flex cursor-pointer gap-2.5 rounded-lg border bg-card p-3 text-sm has-checked:border-primary has-checked:bg-accent has-focus-visible:outline-2 has-focus-visible:outline-ring"
          >
            <input
              type="radio"
              name="decision"
              value={option.value}
              defaultChecked={chosen === option.value}
              className="mt-0.5 size-4 shrink-0 accent-primary"
            />
            <span>
              <span className="block font-medium">{option.title}</span>
              <span className="text-muted-foreground">{option.help}</span>
            </span>
          </label>
        ))}
      </fieldset>
      <div className="flex flex-col gap-1.5">
        <Label htmlFor="review-notes">Notes (optional)</Label>
        <Textarea
          id="review-notes"
          name="notes"
          maxLength={4000}
          defaultValue={state.values?.notes ?? notes ?? ""}
          className="bg-card"
        />
      </div>
      <FormStatus error={state.error} success={state.success} />
      <Button type="submit" size="lg" disabled={isPending} className="self-start">
        {isPending ? "Saving review" : "Save review"}
      </Button>
    </form>
  );
}
