"use client";

import { useActionState, useEffect } from "react";
import { signIn } from "@/app/account-actions";
import { FormStatus } from "@/components/form-status";
import { Button } from "@/components/ui/button";
import { Field, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";

export function SignInForm() {
  const [state, action, isPending] = useActionState(signIn, { attempt: 0 });
  const isBusy = isPending || state.success !== undefined;
  useEffect(() => {
    if (state.success) window.location.replace("/");
  }, [state.success]);
  return (
    <form key={state.attempt} action={action} className="flex flex-col gap-4">
      <Field>
        <FieldLabel htmlFor="email">Email</FieldLabel>
        <Input
          id="email"
          name="email"
          type="email"
          autoComplete="username"
          required
          defaultValue={state.values?.email}
        />
      </Field>
      <Field>
        <FieldLabel htmlFor="password">Password</FieldLabel>
        <Input
          id="password"
          name="password"
          type="password"
          autoComplete="current-password"
          required
        />
      </Field>
      <FormStatus error={state.error} />
      <Button type="submit" size="lg" disabled={isBusy}>
        {isBusy ? "Signing in" : "Sign in"}
      </Button>
    </form>
  );
}
