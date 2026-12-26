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
    <ul className="mt-1.5 divide-y rounded-lg border bg-card">
      {sources.map((source) => (
        <li key={source.ref}>
          <button
            type="button"
            onClick={() => openSource(source.ref)}
            className="w-full cursor-pointer px-3 py-2 text-left hover:bg-accent focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-ring"
          >
            <span className="block font-medium text-primary">{source.title}</span>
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
