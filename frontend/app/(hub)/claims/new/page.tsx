import type { Metadata } from "next";
import { Suspense } from "react";
import { NewClaimForm } from "@/components/new-claim-form";
import { ContentSkeleton } from "@/components/page-skeleton";
import { getProfile } from "@/lib/api";

export const metadata: Metadata = { title: "New claim" };

export default function NewClaimPage() {
  return (
    <>
      <h1 className="mb-6 text-2xl font-semibold">New claim</h1>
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
