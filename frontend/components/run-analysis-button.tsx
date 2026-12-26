"use client";

import { useActionState } from "react";
import { runAnalysis } from "@/app/actions";
import { FormStatus } from "@/components/form-status";
import { Button } from "@/components/ui/button";

export function RunAnalysisButton({
  claimId,
  hasRun,
  isOutdated,
}: {
  claimId: string;
  hasRun: boolean;
  isOutdated: boolean;
}) {
  const [state, action, isPending] = useActionState(runAnalysis.bind(null, claimId), {
    attempt: 0,
  });
  return (
    <form action={action} className="flex flex-col items-start gap-2">
      <Button
        type="submit"
        size="lg"
        variant={hasRun && !isOutdated ? "outline" : "default"}
        disabled={isPending}
      >
        {isPending ? "Comparing with past claims" : hasRun ? "Run analysis again" : "Run analysis"}
      </Button>
      <FormStatus error={state.error} />
    </form>
  );
}
