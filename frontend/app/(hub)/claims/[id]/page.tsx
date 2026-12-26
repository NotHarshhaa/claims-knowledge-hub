import type { Metadata } from "next";
import { AnalysisView } from "@/components/analysis-view";
import { ClaimFacts } from "@/components/claim-facts";
import { RunAnalysisButton } from "@/components/run-analysis-button";
import { Tag } from "@/components/tag";
import { getAnalysis, getClaim } from "@/lib/api";
import { formatDate, formatMoney, label } from "@/lib/format";
import type { Resolution } from "@/types/api";

export async function generateMetadata({ params }: PageProps<"/claims/[id]">): Promise<Metadata> {
  return { title: (await params).id };
}

export default async function ClaimPage({ params }: PageProps<"/claims/[id]">) {
  const claim = await getClaim((await params).id);
  const analysis = claim.latest_analysis_id ? await getAnalysis(claim.latest_analysis_id) : null;
  const isOpen = claim.kind === "new";
  return (
    <>
      <div className="mb-8 flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-mono text-sm">{claim.claim_id}</span>
            <Tag>{isOpen ? "Open" : "Resolved"}</Tag>
            {claim.sensitivity === "restricted" && <Tag tone="caution">Restricted</Tag>}
            {claim.is_synthetic && <Tag>Fictional demo data</Tag>}
          </div>
          <h1 className="mt-1 text-2xl font-semibold">{claim.title}</h1>
        </div>
        {isOpen && <RunAnalysisButton claimId={claim.claim_id} hasRun={analysis !== null} />}
      </div>
      <div className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <div className="min-w-0">
          {analysis && <AnalysisView analysis={analysis} />}
          {!analysis && isOpen && (
            <div className="max-w-prose rounded-lg border border-dashed border-input p-6">
              <h2 className="text-lg font-semibold">Not analyzed yet</h2>
              <p className="mt-1">
                Run the analysis to find similar resolved claims, see where they differ from this
                one, and get suggested next steps with sources.
              </p>
            </div>
          )}
          {claim.resolution && <ResolutionView resolution={claim.resolution} />}
        </div>
        <aside
          aria-label="Claim file"
          // On narrow screens the analysis comes first once there is one.
          className={analysis ? undefined : "order-first lg:order-none"}
        >
          <ClaimFacts claim={claim} analysis={analysis?.result} />
        </aside>
      </div>
    </>
  );
}

function ResolutionView({ resolution }: { resolution: Resolution }) {
  const rows = [
    ["Resolved", formatDate(resolution.resolved_date)],
    ["Liability", resolution.liability_finding],
    [
      "Exclusion applied",
      resolution.applied_exclusion ? label(resolution.applied_exclusion) : "None",
    ],
    [
      "Settlement",
      resolution.settlement_amount === null
        ? "Not recorded"
        : formatMoney(resolution.settlement_amount),
    ],
  ];
  return (
    <section>
      <h2 className="text-lg font-semibold">How it was resolved</h2>
      <p className="mt-2 max-w-prose text-xl leading-snug font-medium">
        {label(resolution.outcome)}
      </p>
      <p className="mt-2 max-w-prose">{resolution.summary}</p>
      <dl className="mt-4 grid max-w-prose grid-cols-[9rem_1fr] gap-y-2 text-sm">
        {rows.map(([name, value]) => (
          <div key={name} className="contents">
            <dt className="text-muted-foreground">{name}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
