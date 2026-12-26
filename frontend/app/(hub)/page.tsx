import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { ClaimTable } from "@/components/claim-table";
import { ContentSkeleton } from "@/components/page-skeleton";
import { PageTitle } from "@/components/page-title";
import { buttonVariants } from "@/components/ui/button";
import { getClaims } from "@/lib/api";

export const metadata: Metadata = { title: "Open claims" };

export default function OpenClaimsPage() {
  return (
    <>
      <PageTitle
        title="Open claims"
        note="Open a claim to compare it with resolved ones."
        action={
          <Link href="/claims/new" className={buttonVariants({ size: "lg" })}>
            New claim
          </Link>
        }
      />
      <Suspense fallback={<ContentSkeleton />}>
        <OpenClaims />
      </Suspense>
    </>
  );
}

async function OpenClaims() {
  const claims = await getClaims("new");
  if (claims.length === 0) {
    return <p>No open claims in your regions. Create one to get started.</p>;
  }
  return <ClaimTable claims={claims} kind="new" />;
}
