"use client";

import { useActionState } from "react";
import { changePassword } from "@/app/account-actions";
import { TextField } from "@/components/form-fields";
import { FormStatus } from "@/components/form-status";
import { Button } from "@/components/ui/button";

export function PasswordForm({ email }: { email: string }) {
  const [state, action, isPending] = useActionState(changePassword, { attempt: 0 });
  return (
    <form key={state.attempt} action={action} className="flex max-w-md flex-col gap-5">
      {/* Lets a password manager know which account this is. */}
      <input type="email" name="username" autoComplete="username" value={email} readOnly hidden />
      <TextField
        name="current_password"
        label="Current password"
        type="password"
        autoComplete="current-password"
        required
      />
      <TextField
        name="new_password"
        label="New password"
        type="password"
        autoComplete="new-password"
        minLength={12}
        maxLength={128}
        required
        help="At least 12 characters. A few unrelated words work well."
      />
      <TextField
        name="repeated"
        label="New password again"
        type="password"
        autoComplete="new-password"
        maxLength={128}
        required
      />
      <FormStatus error={state.error} success={state.success} />
      <Button type="submit" size="lg" disabled={isPending} className="self-start">
        {isPending ? "Changing password" : "Change password"}
      </Button>
    </form>
  );
}
