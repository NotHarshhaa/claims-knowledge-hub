import type { Metadata } from "next";
import { notFound, redirect } from "next/navigation";
import { ClaimLink } from "@/components/claim-link";
import { PageTitle } from "@/components/page-title";
import { ResolveForm } from "@/components/resolve-form";
import { getClaim, getProfile } from "@/lib/api";
import { isSupervisor } from "@/lib/roles";

export const metadata: Metadata = { title: "Record outcome" };

export default async function ResolvePage({ params }: PageProps<"/claims/[id]/resolve">) {
  const [claim, profile] = await Promise.all([getClaim((await params).id), getProfile()]);
  if (!isSupervisor(profile)) notFound();
  if (claim.kind !== "new") redirect(`/claims/${claim.claim_id}`);
  return (
    <>
      <PageTitle
        title="Record the outcome"
        note="Record a decision that authorized staff have already made. The claim then moves to resolved claims, and new claims are compared with it."
        above={<ClaimLink claim={claim} />}
      />
      <ResolveForm
        key={claim.version}
        claim={claim}
        today={new Date().toISOString().slice(0, 10)}
      />
    </>
  );
}
