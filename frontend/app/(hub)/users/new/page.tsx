import type { Metadata } from "next";
import Link from "next/link";
import { FreshAfterSubmit } from "@/components/fresh-after-submit";
import { PageTitle } from "@/components/page-title";
import { UserForm } from "@/components/user-form";

export const metadata: Metadata = { title: "New account" };

export default function NewUserPage() {
  return (
    <>
      <PageTitle
        title="New account"
        note="You get a temporary password to pass on."
        above={
          <Link href="/users" className="text-link decoration-dotted underline-offset-4 hover:underline">
            Accounts
          </Link>
        }
      />
      <FreshAfterSubmit>
        <UserForm />
      </FreshAfterSubmit>
    </>
  );
}
