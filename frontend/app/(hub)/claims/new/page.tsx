import type { Metadata } from "next";
import { Suspense } from "react";
import { createClaim } from "@/app/actions";
import { ClaimForm } from "@/components/claim-form";
import { FreshAfterSubmit } from "@/components/fresh-after-submit";
import { ContentSkeleton } from "@/components/page-skeleton";
import { PageTitle } from "@/components/page-title";
import { getProfile } from "@/lib/api";
import { isSupervisor, regionsOf } from "@/lib/roles";

export const metadata: Metadata = { title: "New claim" };

export default function NewClaimPage() {
  return (
    <>
      <PageTitle title="New claim" />
      <Suspense fallback={<ContentSkeleton />}>
        <FormForProfile />
      </Suspense>
    </>
  );
}

async function FormForProfile() {
  const profile = await getProfile();
  return (
    <FreshAfterSubmit>
      <ClaimForm
        action={createClaim}
        regions={regionsOf(profile)}
        canRestrict={isSupervisor(profile)}
      />
    </FreshAfterSubmit>
  );
}
