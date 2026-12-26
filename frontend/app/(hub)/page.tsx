import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { ClaimList } from "@/components/claim-list";
import { ContentSkeleton } from "@/components/page-skeleton";
import { PageTitle } from "@/components/page-title";
import { buttonVariants } from "@/components/ui/button";

export const metadata: Metadata = { title: "Open claims" };

export default function OpenClaimsPage({ searchParams }: PageProps<"/">) {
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
        <ClaimList
          kind="new"
          path="/"
          searchParams={searchParams}
          empty="No open claims in your regions. Create one to get started."
        />
      </Suspense>
    </>
  );
}
