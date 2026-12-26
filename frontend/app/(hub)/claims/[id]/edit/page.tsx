import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { editClaim } from "@/app/actions";
import { ClaimForm } from "@/components/claim-form";
import { ClaimLink } from "@/components/claim-link";
import { PageTitle } from "@/components/page-title";
import { getClaim, getProfile } from "@/lib/api";
import { isSupervisor, regionsOf } from "@/lib/roles";
import type { ClaimDetail } from "@/types/api";

export const metadata: Metadata = { title: "Edit claim" };

function toValues(claim: ClaimDetail): Record<string, string> {
  const { attributes: a } = claim;
  return {
    title: claim.title,
    description: claim.description,
    damage_description: claim.damage_description,
    incident_date: claim.incident_date,
    reported_date: claim.reported_date,
    location: claim.location,
    claimant_name: claim.claimant_name,
    policy_number: claim.policy_number,
    line_of_business: claim.line_of_business,
    region: claim.region,
    asset: claim.asset,
    sensitivity: claim.sensitivity,
    coverage_context: a.coverage_context,
    liability_context: a.liability_context,
    vehicle_use: a.vehicle_use,
    loss_type: a.loss_type,
    incident_context: a.incident_context,
    damage_category: a.damage_category,
    severity: a.severity,
    policy_exclusions: a.policy_exclusions.map((code) => code.replaceAll("_", " ")).join(", "),
  };
}

export default async function EditClaimPage({ params }: PageProps<"/claims/[id]/edit">) {
  const [claim, profile] = await Promise.all([getClaim((await params).id), getProfile()]);
  if (claim.kind !== "new") redirect(`/claims/${claim.claim_id}`);
  return (
    <>
      <PageTitle title="Edit claim" above={<ClaimLink claim={claim} />} />
      <ClaimForm
        // Next.js keeps the form for the next visit. Start it afresh once the claim has changed,
        // or saving it again would undo that change.
        key={claim.version}
        action={editClaim.bind(null, claim.claim_id, claim.version)}
        regions={regionsOf(profile)}
        canRestrict={isSupervisor(profile)}
        initial={toValues(claim)}
      />
    </>
  );
}
