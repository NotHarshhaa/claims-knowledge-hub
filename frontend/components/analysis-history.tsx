import Link from "next/link";
import { formatTime, REVIEW_LABELS, STATUS_LABELS } from "@/lib/format";
import type { AnalysisSummary } from "@/types/api";

/** Every analysis of a claim. Earlier ones stay as they were when they were run. */
export function AnalysisHistory({
  claimId,
  runs,
  currentId,
}: {
  claimId: string;
  runs: AnalysisSummary[];
  currentId: string;
}) {
  return (
    <ol className="-mx-2 mt-1 divide-y-[0.5px]">
      {runs.map((run, index) => (
        <li key={run.id}>
          <Link
            href={index === 0 ? `/claims/${claimId}` : `/claims/${claimId}?run=${run.id}`}
            aria-current={run.id === currentId ? "true" : undefined}
            className="block rounded-sm px-2 py-2.5 hover:bg-accent aria-[current=true]:bg-accent"
          >
            <span className="block font-medium text-link">{formatTime(run.created_at)}</span>
            <span className="text-muted-foreground">
              {STATUS_LABELS[run.retrieval_status]}.{" "}
              {run.review_decision ? `${REVIEW_LABELS[run.review_decision]}.` : "Not reviewed."}
            </span>
          </Link>
        </li>
      ))}
    </ol>
  );
}
