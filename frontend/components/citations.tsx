"use client";

import Link from "next/link";
import { useSourcePanel } from "@/hooks/use-source-panel";

const chip =
  "inline-flex min-h-6 items-center rounded-sm border border-input bg-card px-1.5 font-mono text-xs text-primary hover:border-primary hover:bg-accent focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-ring";

/** Links to the evidence behind a statement. Claim IDs open the claim. */
export function Citations({ refs, claimIds }: { refs: string[]; claimIds: string[] }) {
  const openSource = useSourcePanel();
  if (refs.length === 0) return null;
  return (
    <span className="inline-flex flex-wrap gap-1 align-middle">
      {refs.map((ref) =>
        claimIds.includes(ref) ? (
          <Link key={ref} href={`/claims/${ref}`} className={chip} aria-label={`Open claim ${ref}`}>
            {ref}
          </Link>
        ) : (
          <button
            key={ref}
            type="button"
            onClick={() => openSource(ref)}
            className={`${chip} cursor-pointer`}
            aria-label={`Open source ${ref}`}
          >
            {ref}
          </button>
        ),
      )}
    </span>
  );
}
