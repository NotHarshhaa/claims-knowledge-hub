"use client";

import Link from "next/link";
import { useSourcePanel } from "@/hooks/use-source-panel";

const chip =
  "axis-label inline-flex min-h-6 cursor-pointer items-center rounded-sm px-0.5 text-link before:content-['['/''] after:content-[']'/''] hover:bg-moss/35 focus-visible:outline-2";

/** Links to the evidence behind a statement. Claim IDs open the claim. */
export function Citations({ refs, claimIds }: { refs: string[]; claimIds: string[] }) {
  const openSource = useSourcePanel();
  if (refs.length === 0) return null;
  return (
    <span className="-ml-0.5 inline-flex flex-wrap gap-x-1 align-middle">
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
            className={chip}
            aria-label={`Open source ${ref}`}
          >
            {ref}
          </button>
        ),
      )}
    </span>
  );
}
