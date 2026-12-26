"use client";

import { useActionState, useState } from "react";
import { createUser, editUser, type PasswordState, resetPassword } from "@/app/account-actions";
import { SelectField, TextField } from "@/components/form-fields";
import { FormStatus } from "@/components/form-status";
import { Button } from "@/components/ui/button";
import { label, OPTIONS } from "@/lib/format";
import type { UserDetail } from "@/types/api";

const ROLES = ["adjuster", "supervisor", "admin"];
const ROLE_HELP: Record<string, string> = {
  adjuster: "Works on claims in the chosen regions.",
  supervisor: "Also sees restricted claims, records outcomes, and reads insights and the audit log.",
  admin: "Sees every region, manages accounts and imports claims.",
};

/** Creates an account, or edits one when `user` is given. */
export function UserForm({ user, isSelf = false }: { user?: UserDetail; isSelf?: boolean }) {
  const [state, action, isPending] = useActionState<PasswordState, FormData>(
    user ? editUser.bind(null, user.email) : createUser,
    { attempt: 0 },
  );
  const values = state.values ?? {
    full_name: user?.full_name ?? "",
    role: user?.role ?? "adjuster",
    regions: user?.regions.join(",") ?? "",
    is_active: user?.is_active === false ? "off" : "on",
  };
  if (state.password) {
    return <TemporaryPassword message={state.success} password={state.password} />;
  }
  return (
    <form
      key={state.attempt}
      action={action}
      className="flex max-w-xl flex-col gap-5 rounded-lg border-[0.5px] bg-card p-5 sm:p-6"
    >
      {!user && (
        <TextField name="email" label="Email" type="email" required defaultValue={values.email} />
      )}
      <TextField name="full_name" label="Full name" required defaultValue={values.full_name} />
      <RoleFields values={values} isSelf={isSelf} />
      {user && !isSelf && (
        <SelectField
          name="is_active"
          label="Access"
          options={["on", "off"]}
          names={{ on: "Can sign in", off: "Turned off" }}
          defaultValue={values.is_active}
          help="Turning it off signs the person out at once. Their work stays."
        />
      )}
      <FormStatus error={state.error} success={state.success} />
      <Button type="submit" size="lg" disabled={isPending} className="self-start">
        {user
          ? isPending
            ? "Saving account"
            : "Save account"
          : isPending
            ? "Creating account"
            : "Create account"}
      </Button>
    </form>
  );
}

function RoleFields({ values, isSelf }: { values: Record<string, string>; isSelf: boolean }) {
  const [role, setRole] = useState(values.role);
  const chosen = values.regions.split(",");
  return (
    <>
      {isSelf ? (
        <input type="hidden" name="role" value={role} />
      ) : (
        <SelectField
          name="role"
          label="Role"
          options={ROLES}
          value={role}
          onChange={(event) => setRole(event.target.value)}
          help={ROLE_HELP[role]}
        />
      )}
      {role !== "admin" && (
        <fieldset>
          <legend className="mb-2 font-medium">Regions</legend>
          <div className="flex flex-wrap gap-x-6 gap-y-2">
            {OPTIONS.region.map((region) => (
              <label key={region} className="flex min-h-6 cursor-pointer items-center gap-2">
                <input
                  type="checkbox"
                  name="regions"
                  value={region}
                  defaultChecked={chosen.includes(region)}
                  className="size-4 accent-fern"
                />
                {label(region)}
              </label>
            ))}
          </div>
        </fieldset>
      )}
    </>
  );
}

export function ResetPasswordForm({ email }: { email: string }) {
  const [state, action, isPending] = useActionState(resetPassword.bind(null, email), {
    attempt: 0,
  });
  if (state.password) {
    return <TemporaryPassword message={state.success} password={state.password} />;
  }
  return (
    <form action={action} className="flex flex-col items-start gap-3">
      <FormStatus error={state.error} />
      <Button type="submit" variant="outline" size="lg" disabled={isPending}>
        {isPending ? "Resetting password" : "Reset password"}
      </Button>
    </form>
  );
}

function TemporaryPassword({ message, password }: { message?: string; password: string }) {
  return (
    <div
      role="status"
      className="max-w-xl rounded-lg border-[0.5px] border-agree bg-agree-soft p-5 text-base"
    >
      <p>{message}</p>
      <p className="mt-4 text-sm">Temporary password</p>
      <p className="font-mono text-lg select-all">{password}</p>
      <p className="mt-4 text-sm">
        Copy it now, because it is not shown again. Give it to the person in a safe way. They have
        to replace it when they first sign in.
      </p>
    </div>
  );
}
