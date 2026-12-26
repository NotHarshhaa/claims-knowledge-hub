import Link from "next/link";
import { Tag, type Tone } from "@/components/tag";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { formatDate, label, REVIEW_LABELS, STATUS_LABELS } from "@/lib/format";
import type { ClaimSummary } from "@/types/api";

function progress(claim: ClaimSummary): { text: string; tone: Tone } {
  if (!claim.latest_analysis_status) return { text: "Not analyzed", tone: "neutral" };
  if (!claim.latest_review_decision) return { text: "Awaiting your review", tone: "caution" };
  return {
    text: REVIEW_LABELS[claim.latest_review_decision],
    tone: claim.latest_review_decision === "accepted" ? "agree" : "neutral",
  };
}

export function ClaimTable({ claims, kind }: { claims: ClaimSummary[]; kind: "new" | "historical" }) {
  const isOpen = kind === "new";
  return (
    <div className="overflow-hidden rounded-lg border bg-card">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead className="pl-4">Claim</TableHead>
            <TableHead className="hidden md:table-cell">Type</TableHead>
            <TableHead className="hidden sm:table-cell">Date of loss</TableHead>
            {isOpen && <TableHead className="hidden lg:table-cell">Past claims</TableHead>}
            <TableHead className="pr-4">{isOpen ? "Progress" : "Outcome"}</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {claims.map((claim) => {
            const state = progress(claim);
            return (
              <TableRow key={claim.claim_id}>
                <TableCell className="py-3 pl-4 whitespace-normal">
                  <Link
                    href={`/claims/${claim.claim_id}`}
                    className="font-medium text-primary underline-offset-4 hover:underline"
                  >
                    {claim.title}
                  </Link>
                  <div className="mt-0.5 flex flex-wrap items-center gap-x-2 text-muted-foreground">
                    <span className="font-mono text-xs">{claim.claim_id}</span>
                    <span>{claim.location}</span>
                    {claim.sensitivity === "restricted" && <Tag tone="caution">Restricted</Tag>}
                  </div>
                </TableCell>
                <TableCell className="hidden md:table-cell">
                  {label(claim.line_of_business)}
                </TableCell>
                <TableCell className="hidden tabular-nums sm:table-cell">
                  {formatDate(claim.incident_date)}
                </TableCell>
                {isOpen && (
                  <TableCell className="hidden lg:table-cell">
                    {claim.latest_analysis_status
                      ? STATUS_LABELS[claim.latest_analysis_status]
                      : "Not searched"}
                  </TableCell>
                )}
                <TableCell className="pr-4 whitespace-normal">
                  {isOpen ? (
                    <Tag tone={state.tone}>{state.text}</Tag>
                  ) : (
                    claim.outcome && label(claim.outcome)
                  )}
                </TableCell>
              </TableRow>
            );
          })}
        </TableBody>
      </Table>
    </div>
  );
}
