import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { FreshAfterSubmit } from "@/components/fresh-after-submit";
import { PageTitle } from "@/components/page-title";
import { Section } from "@/components/section";
import { ResetPasswordForm, UserForm } from "@/components/user-form";
import { getProfile, getUsers } from "@/lib/api";
import { isAdmin } from "@/lib/roles";

export const metadata: Metadata = { title: "Account" };

export default async function UserPage({ params }: PageProps<"/users/[email]">) {
  const email = decodeURIComponent((await params).email);
  const profile = await getProfile();
  if (!isAdmin(profile)) notFound();
  const user = (await getUsers()).find((item) => item.email === email);
  if (!user) notFound();
  const isSelf = user.email === profile.email;
  return (
    <>
      <PageTitle
        title={user.full_name}
        note={user.email}
        above={
          <Link href="/users" className="text-link decoration-dotted underline-offset-4 hover:underline">
            Accounts
          </Link>
        }
      />
      <FreshAfterSubmit>
        <div className="flex max-w-3xl flex-col gap-14">
          <UserForm user={user} isSelf={isSelf} />
          {isSelf ? (
            <p>
              This is you. To change your password, go to{" "}
              <Link href="/account" className="text-link underline decoration-dotted underline-offset-4">
                your account
              </Link>
              . Another admin has to change your role or turn off your access.
            </p>
          ) : (
            <Section
              title="Password"
              note="Replaces it with a temporary one and signs the person out."
            >
              <ResetPasswordForm email={user.email} />
            </Section>
          )}
        </div>
      </FreshAfterSubmit>
    </>
  );
}
