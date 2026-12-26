import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { ClaimList } from "@/components/claim-list";
import { ContentSkeleton } from "@/components/page-skeleton";
import { PageTitle } from "@/components/page-title";
import { getProfile } from "@/lib/api";
import { isAdmin } from "@/lib/roles";

export const metadata: Metadata = { title: "Resolved claims" };

export default function ResolvedClaimsPage({ searchParams }: PageProps<"/resolved">) {
  return (
    <>
      <PageTitle
        title="Resolved claims"
        note="New claims are compared with these. You see the ones in your regions."
        action={
          <Suspense>
            <ImportLink />
          </Suspense>
        }
      />
      <Suspense fallback={<ContentSkeleton />}>
        <ClaimList
          kind="historical"
          path="/resolved"
          searchParams={searchParams}
          empty="There are no resolved claims in your regions yet."
        />
      </Suspense>
    </>
  );
}

async function ImportLink() {
  if (!isAdmin(await getProfile())) return null;
  return (
    <Link href="/import" className="text-link-bracketed">
      Import claims
    </Link>
  );
}
