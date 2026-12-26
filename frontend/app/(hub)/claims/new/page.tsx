import type { Metadata } from "next";
import { Suspense } from "react";
import { NewClaimForm } from "@/components/new-claim-form";
import { ContentSkeleton } from "@/components/page-skeleton";
import { PageTitle } from "@/components/page-title";
import { getProfile } from "@/lib/api";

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
  const regions = profile.role === "admin" ? ["west", "central", "east"] : profile.regions;
  return <NewClaimForm regions={regions} canRestrict={profile.role !== "adjuster"} />;
}
