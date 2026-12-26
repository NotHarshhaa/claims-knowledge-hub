import Link from "next/link";
import { Tag } from "@/components/tag";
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

const HALF = "bg-linear-to-t from-emerald from-50% to-transparent to-50%";

/** How far a claim has come. The point fills up as it moves along. */
function Progress({ claim }: { claim: ClaimSummary }) {
  const [text, fill] = !claim.latest_analysis_status
    ? ["Not analyzed", "bg-transparent"]
    : claim.latest_analysis_is_outdated
      ? ["Changed since the analysis", HALF]
      : !claim.latest_review_decision
        ? ["Awaiting review", HALF]
        : [REVIEW_LABELS[claim.latest_review_decision], "bg-emerald"];
  return (
    <span className="inline-flex items-baseline gap-2">
      <span
        aria-hidden="true"
        className={`size-2.5 shrink-0 translate-y-px rounded-full border border-ink ${fill}`}
      />
      {text}
    </span>
  );
}

export function ClaimTable({ claims, kind }: { claims: ClaimSummary[]; kind: "new" | "historical" }) {
  const isOpen = kind === "new";
  return (
    <div className="overflow-hidden rounded-lg border-[0.5px] bg-card">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead className="pl-5">Claim</TableHead>
            <TableHead className="hidden md:table-cell">Type</TableHead>
            <TableHead className="hidden sm:table-cell">Date of loss</TableHead>
            {isOpen && <TableHead className="hidden lg:table-cell">Past claims</TableHead>}
            <TableHead className="pr-5">{isOpen ? "Progress" : "Outcome"}</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {claims.map((claim) => (
            <TableRow key={claim.claim_id}>
              <TableCell className="py-3.5 pl-5 whitespace-normal">
                <Link
                  href={`/claims/${claim.claim_id}`}
                  className="text-base font-medium text-link decoration-dotted underline-offset-4 hover:underline"
                >
                  {claim.title}
                </Link>
                <div className="mt-0.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-muted-foreground">
                  <span className="ref-code">{claim.claim_id}</span>
                  <span>{claim.location}</span>
                  {claim.sensitivity === "restricted" && <Tag tone="caution">Restricted</Tag>}
                </div>
              </TableCell>
              <TableCell className="hidden md:table-cell">
                {label(claim.line_of_business)}
              </TableCell>
              <TableCell className="hidden sm:table-cell">
                {formatDate(claim.incident_date)}
              </TableCell>
              {isOpen && (
                <TableCell className="hidden lg:table-cell">
                  {claim.latest_analysis_status
                    ? STATUS_LABELS[claim.latest_analysis_status]
                    : "Not searched"}
                </TableCell>
              )}
              <TableCell className="pr-5 whitespace-normal">
                {isOpen ? (
                  <Progress claim={claim} />
                ) : (
                  claim.outcome && label(claim.outcome)
                )}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
