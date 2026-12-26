"use client";

import { startTransition, useActionState } from "react";
import { importClaims, type ImportState } from "@/app/account-actions";
import { SelectField, TextField } from "@/components/form-fields";
import { FormStatus } from "@/components/form-status";
import { Button } from "@/components/ui/button";
import { plural } from "@/lib/format";
import type { ImportReport } from "@/types/api";

export function ImportForm() {
  const [state, action, isPending] = useActionState<ImportState, FormData>(importClaims, {
    attempt: 0,
  });

  // Sent by hand, because React clears a form after its action and the file would be lost
  // between checking it and importing it.
  function submit(event: React.SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const { submitter } = event.nativeEvent as SubmitEvent;
    const form = new FormData(event.currentTarget, submitter);
    startTransition(() => action(form));
  }

  return (
    <div className="flex max-w-3xl flex-col gap-8">
      <form
        onSubmit={submit}
        className="flex flex-col gap-5 rounded-lg border-[0.5px] bg-card p-5 sm:p-6"
      >
        <TextField
          name="file"
          label="File"
          type="file"
          accept="application/json,.json"
          required
          help="JSON in the same shape as data/synthetic/historical_claims.json."
        />
        <SelectField
          name="kind"
          label="What the claims are"
          options={["historical", "new"]}
          names={{ historical: "Resolved claims", new: "Open claims" }}
        />
        <div className="flex flex-wrap gap-3">
          <Button type="submit" name="intent" value="check" variant="outline" size="lg" disabled={isPending}>
            Check the file
          </Button>
          <Button type="submit" name="intent" value="import" size="lg" disabled={isPending}>
            {isPending ? "Working" : "Import"}
          </Button>
        </div>
        <FormStatus error={state.error} />
      </form>
      <div aria-live="polite">{state.report && <Report report={state.report} />}</div>
    </div>
  );
}

function Report({ report }: { report: ImportReport }) {
  const { saved, added, skipped, problems } = report;
  const summary = problems.length
    ? "Nothing was imported. Fix these problems and try again."
    : saved
      ? `Imported ${plural(added.length, "claim")}.`
      : added.length
        ? `The file is fine. ${plural(added.length, "claim")} would be imported.`
        : "There is nothing new to import.";
  return (
    <section>
      <p className="text-xl font-medium">{summary}</p>
      {skipped.length > 0 && (
        <p className="mt-2 text-muted-foreground">
          Already here and left as they are: {skipped.join(", ")}.
        </p>
      )}
      {problems.length > 0 && (
        <ul className="mt-4 divide-y-[0.5px] rounded-lg border-[0.5px] bg-card">
          {problems.map(({ claim, message }, index) => (
            <li key={index} className="px-5 py-3">
              <span className="ref-code">{claim}</span>
              <span className="block">{message}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
