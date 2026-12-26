"use client";

import { useSourcePanel } from "@/hooks/use-source-panel";
import { label } from "@/lib/format";
import type { SourceSummary } from "@/types/api";

export function SourceList({ sources }: { sources: SourceSummary[] }) {
  const openSource = useSourcePanel();
  if (sources.length === 0) {
    return <p className="mt-1.5 text-muted-foreground">No documents yet.</p>;
  }
  return (
    <ul className="-mx-2 mt-1 divide-y-[0.5px]">
      {sources.map((source) => (
        <li key={source.ref}>
          <button
            type="button"
            onClick={() => openSource(source.ref)}
            className="w-full cursor-pointer rounded-sm px-2 py-2.5 text-left hover:bg-accent focus-visible:outline-2 focus-visible:-outline-offset-2"
          >
            <span className="block font-medium text-link">{source.title}</span>
            <span className="text-muted-foreground">
              <span className="font-mono text-xs">{source.ref}</span>{" "}
              {label(source.evidence_type ?? source.source_type)}
            </span>
          </button>
        </li>
      ))}
    </ul>
  );
}
