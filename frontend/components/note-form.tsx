"use client";

import { useActionState } from "react";
import { addNote } from "@/app/actions";
import { TextAreaField, TextField } from "@/components/form-fields";
import { FormStatus } from "@/components/form-status";
import { Button } from "@/components/ui/button";

export function NoteForm({ claimId }: { claimId: string }) {
  const [state, action, isPending] = useActionState(addNote.bind(null, claimId), { attempt: 0 });
  return (
    <details open={state.attempt > 0 || undefined}>
      <summary className="w-fit cursor-pointer">
        <span className="text-link-bracketed">Add a note</span>
      </summary>
      <form key={state.attempt} action={action} className="mt-3 flex flex-col gap-3">
        <TextField
          id="note-title"
          name="title"
          label="Title"
          required
          defaultValue={state.values?.title}
        />
        <TextAreaField
          id="note-content"
          name="content"
          label="Note"
          required
          rows={4}
          defaultValue={state.values?.content}
          help='A line like "Date of loss: 2026-01-31" is compared with the other documents.'
        />
        <TextField
          id="note-dated"
          name="dated"
          label="Date (today if empty)"
          type="date"
          defaultValue={state.values?.dated}
        />
        <FormStatus error={state.error} success={state.success} />
        <Button type="submit" variant="outline" disabled={isPending} className="self-start">
          {isPending ? "Adding note" : "Add note"}
        </Button>
      </form>
    </details>
  );
}
