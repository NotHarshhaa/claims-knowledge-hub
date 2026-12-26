"use client";

import { useActionState } from "react";
import { withdrawSource } from "@/app/actions";
import { FormStatus } from "@/components/form-status";
import { Button } from "@/components/ui/button";

export function WithdrawForm({ sourceRef }: { sourceRef: string }) {
  const [state, action, isPending] = useActionState(withdrawSource.bind(null, sourceRef), {
    attempt: 0,
  });
  if (state.success) return <FormStatus success={state.success} />;
  return (
    <details className="border-t border-dotted border-pine pt-5">
      <summary className="w-fit cursor-pointer">
        <span className="text-link-bracketed">Withdraw from this claim</span>
      </summary>
      <form action={action} className="mt-3 flex flex-col gap-3">
        <p className="text-muted-foreground">
          Use this for something added by mistake. New analyses leave it out. Earlier analyses that
          cite it can still open it.
        </p>
        <FormStatus error={state.error} />
        <Button type="submit" variant="outline" disabled={isPending} className="self-start">
          {isPending ? "Withdrawing" : "Withdraw"}
        </Button>
      </form>
    </details>
  );
}
