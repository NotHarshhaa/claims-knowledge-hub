import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { ClaimTable } from "@/components/claim-table";
import { ContentSkeleton } from "@/components/page-skeleton";
import { buttonVariants } from "@/components/ui/button";
import { getClaims } from "@/lib/api";

export const metadata: Metadata = { title: "Open claims" };

export default function OpenClaimsPage() {
  return (
    <>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Open claims</h1>
          <p className="text-muted-foreground">
            Open a claim to compare it with resolved ones.
          </p>
        </div>
        <Link href="/claims/new" className={buttonVariants({ size: "lg" })}>
          New claim
        </Link>
      </div>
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
