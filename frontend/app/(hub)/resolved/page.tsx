import type { Metadata } from "next";
import { Suspense } from "react";
import { ClaimTable } from "@/components/claim-table";
import { ContentSkeleton } from "@/components/page-skeleton";
import { PageTitle } from "@/components/page-title";
import { getClaims } from "@/lib/api";

export const metadata: Metadata = { title: "Resolved claims" };

export default function ResolvedClaimsPage() {
  return (
    <>
      <PageTitle
        title="Resolved claims"
        note="New claims are compared with these. You see the ones in your regions."
      />
      <Suspense fallback={<ContentSkeleton />}>
        <ResolvedClaims />
      </Suspense>
    </>
  );
}

async function ResolvedClaims() {
  const claims = await getClaims("historical");
  if (claims.length === 0) return <p>There are no resolved claims in your regions yet.</p>;
  return <ClaimTable claims={claims} kind="historical" />;
}
