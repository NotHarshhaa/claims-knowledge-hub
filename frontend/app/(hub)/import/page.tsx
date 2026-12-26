import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { FreshAfterSubmit } from "@/components/fresh-after-submit";
import { ImportForm } from "@/components/import-form";
import { ContentSkeleton } from "@/components/page-skeleton";
import { PageTitle } from "@/components/page-title";
import { getProfile } from "@/lib/api";
import { isAdmin } from "@/lib/roles";

export const metadata: Metadata = { title: "Import claims" };

export default function ImportPage() {
  return (
    <>
      <PageTitle
        title="Import claims"
        note="Add claims from another system. If one has a problem, none of them is saved."
      />
      <Suspense fallback={<ContentSkeleton />}>
        <FormForAdmins />
      </Suspense>
    </>
  );
}

async function FormForAdmins() {
  if (!isAdmin(await getProfile())) notFound();
  return (
    <FreshAfterSubmit>
      <ImportForm />
    </FreshAfterSubmit>
  );
}
