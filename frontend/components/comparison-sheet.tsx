import {
  CheckIcon,
  CircleHelpIcon,
  EqualApproximatelyIcon,
  HistoryIcon,
  type LucideIcon,
  XIcon,
} from "lucide-react";
import Link from "next/link";
import { Citations } from "@/components/citations";
import { Tag, type Tone } from "@/components/tag";
import { COMPARABILITY_LABELS, label, VERDICT_LABELS } from "@/lib/format";
import type { AnalysisResult, Comparability, DimensionComparison, Verdict } from "@/types/api";

const COMPARABILITY_TONES: Record<Comparability, Tone> = {
  comparable: "agree",
  near_match: "caution",
  limited: "neutral",
};

const VERDICT_ICONS: Record<Verdict, LucideIcon> = {
  similar: CheckIcon,
  partial: EqualApproximatelyIcon,
  different: XIcon,
  unknown: CircleHelpIcon,
  context: HistoryIcon,
};

function verdictColor({ verdict, material }: DimensionComparison): string {
  if (material) return "text-caution";
  if (verdict === "similar") return "text-agree";
  return "text-muted-foreground";
}

/** The new claim beside each past claim, one row for each aspect. */
export function ComparisonSheet({
  result,
  claimIds,
}: {
  result: AnalysisResult;
  claimIds: string[];
}) {
  const matches = result.historical_matches;
  const dimensions = matches[0].dimensions.map((row) => row.dimension);
  return (
    <div
      className="overflow-x-auto rounded-lg border-[0.5px] bg-card focus-visible:outline-2"
      tabIndex={0}
      role="region"
      aria-label="Comparison with past claims"
    >
      <table className="w-full border-collapse text-left text-sm">
        <thead>
          <tr className="border-b-[0.5px] align-bottom">
            <th scope="col" className="min-w-44 border-r-[0.5px] bg-muted px-4 py-3 sm:sticky sm:left-0 sm:z-10">
              <span className="axis-label block">{result.claim_id}</span>
              <span className="mt-1.5 block font-medium">This claim</span>
            </th>
            {matches.map((match) => (
              <th key={match.claim_id} scope="col" className="min-w-48 px-4 py-3 font-normal">
                <span className="flex flex-wrap items-center gap-2">
                  <span className="axis-label">{match.claim_id}</span>
                  <Tag tone={COMPARABILITY_TONES[match.comparability]}>
                    {COMPARABILITY_LABELS[match.comparability]}
                  </Tag>
                </span>
                <Link
                  href={`/claims/${match.claim_id}`}
                  className="mt-1.5 block font-medium text-link decoration-dotted underline-offset-4 hover:underline"
                >
                  {match.title}
                </Link>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {dimensions.map((dimension, index) => {
            const isOutcome = dimension === "outcome";
            return (
              <tr
                key={dimension}
                className={isOutcome ? "border-t border-dotted border-pine align-top" : "border-b-[0.5px] align-top"}
              >
                <th
                  scope="row"
                  className="border-r-[0.5px] bg-muted px-4 py-3 font-normal sm:sticky sm:left-0 sm:z-10"
                >
                  <span className="axis-label block text-muted-foreground">{label(dimension)}</span>
                  <span className="mt-0.5 block">{matches[0].dimensions[index].new_value}</span>
                </th>
                {matches.map((match) => {
                  const cell = match.dimensions[index];
                  const Icon = VERDICT_ICONS[cell.verdict];
                  return (
                    <td
                      key={match.claim_id}
                      className={cell.material ? "bg-caution-soft px-4 py-3" : "px-4 py-3"}
                    >
                      <span
                        className={`flex items-center gap-1.5 text-xs font-medium ${verdictColor(cell)}`}
                      >
                        <Icon className="size-3.5 shrink-0 stroke-[1.5]" aria-hidden="true" />
                        {cell.material ? "Different, and it matters" : VERDICT_LABELS[cell.verdict]}
                      </span>
                      <span className="mt-0.5 mb-1 block">{cell.historical_value}</span>
                      {!isOutcome && <Citations refs={cell.citations} claimIds={claimIds} />}
                    </td>
                  );
                })}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
