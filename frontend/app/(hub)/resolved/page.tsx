import type { Metadata } from "next";
import { Suspense } from "react";
import { ClaimTable } from "@/components/claim-table";
import { ContentSkeleton } from "@/components/page-skeleton";
import { getClaims } from "@/lib/api";

export const metadata: Metadata = { title: "Resolved claims" };

export default function ResolvedClaimsPage() {
  return (
    <>
      <h1 className="text-2xl font-semibold">Resolved claims</h1>
      <p className="mb-6 text-muted-foreground">
        New claims are compared with these. You see the ones in your regions.
      </p>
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
