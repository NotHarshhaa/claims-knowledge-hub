import type { Metadata } from "next";
import { Suspense } from "react";
import { FreshAfterSubmit } from "@/components/fresh-after-submit";
import { ContentSkeleton } from "@/components/page-skeleton";
import { PageTitle } from "@/components/page-title";
import { PasswordForm } from "@/components/password-form";
import { Section } from "@/components/section";
import { Button } from "@/components/ui/button";
import { getProfile } from "@/lib/api";
import { label } from "@/lib/format";
import { isAdmin } from "@/lib/roles";

export const metadata: Metadata = { title: "Your account" };

export default function AccountPage() {
  return (
    <>
      <PageTitle title="Your account" />
      <Suspense fallback={<ContentSkeleton />}>
        <Account />
      </Suspense>
    </>
  );
}

async function Account() {
  const profile = await getProfile();
  const rows = [
    ["Name", profile.full_name],
    ["Email", profile.email],
    ["Role", label(profile.role)],
    ["Regions", isAdmin(profile) ? "All regions" : profile.regions.map(label).join(", ")],
  ];
  return (
    <div className="flex max-w-3xl flex-col gap-14">
      {profile.must_change_password && (
        <p className="rounded-lg border-[0.5px] border-ember bg-caution-soft px-4 py-3 text-base text-caution">
          You signed in with a temporary password. Choose your own to continue.
        </p>
      )}
      {!profile.must_change_password && (
        <dl className="grid grid-cols-[6rem_1fr] gap-x-4 gap-y-2 text-base">
          {rows.map(([name, value]) => (
            <div key={name} className="contents">
              <dt className="text-muted-foreground">{name}</dt>
              <dd className="wrap-anywhere">{value}</dd>
            </div>
          ))}
        </dl>
      )}
      <Section title="Change your password">
        <FreshAfterSubmit>
          <PasswordForm email={profile.email} />
        </FreshAfterSubmit>
      </Section>
      {!profile.must_change_password && (
        <Section
          title="Sign out everywhere"
          note="Ends every session, including this one. Use it if you left a computer signed in."
        >
          <form action="/api/sign-out?everywhere=1" method="post">
            <Button type="submit" variant="outline" size="lg">
              Sign out everywhere
            </Button>
          </form>
        </Section>
      )}
    </div>
  );
}
