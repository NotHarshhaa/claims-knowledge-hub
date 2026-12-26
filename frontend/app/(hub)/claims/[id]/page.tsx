import type { Metadata } from "next";
import { AnalysisView } from "@/components/analysis-view";
import { ClaimFacts } from "@/components/claim-facts";
import { PageTitle } from "@/components/page-title";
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
      <PageTitle
        title={claim.title}
        above={
          <>
            <span className="ref-code bracketed mr-1">{claim.claim_id}</span>
            <Tag tone={isOpen ? "agree" : "neutral"}>{isOpen ? "Open" : "Resolved"}</Tag>
            {claim.sensitivity === "restricted" && <Tag tone="caution">Restricted</Tag>}
            {claim.is_synthetic && <Tag>Fictional data</Tag>}
          </>
        }
        action={
          isOpen && <RunAnalysisButton claimId={claim.claim_id} hasRun={analysis !== null} />
        }
      />
      <div className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_21rem]">
        <div className="min-w-0">
          {analysis && <AnalysisView analysis={analysis} />}
          {!analysis && isOpen && (
            <div className="max-w-prose rounded-lg border border-dashed border-pine p-6">
              <h2 className="text-xl font-semibold">Not analyzed yet</h2>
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
    <section className="rounded-lg border-[0.5px] bg-card p-5">
      <h2 className="axis-label">How it was resolved</h2>
      <p className="mt-2 text-xl font-medium">{label(resolution.outcome)}</p>
      <p className="mt-2 max-w-prose text-base">{resolution.summary}</p>
      <dl className="mt-5 grid grid-cols-[9rem_1fr] gap-y-2 border-t border-dotted border-pine pt-5">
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
