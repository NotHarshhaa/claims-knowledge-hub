import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { AnalysisHistory } from "@/components/analysis-history";
import { AnalysisView } from "@/components/analysis-view";
import { ClaimFacts } from "@/components/claim-facts";
import { FreshAfterSubmit } from "@/components/fresh-after-submit";
import { PageTitle } from "@/components/page-title";
import { ReopenForm } from "@/components/reopen-form";
import { RunAnalysisButton } from "@/components/run-analysis-button";
import { Tag } from "@/components/tag";
import { getAnalyses, getAnalysis, getClaim, getProfile } from "@/lib/api";
import { formatDate, formatMoney, label } from "@/lib/format";
import { param } from "@/lib/params";
import { isSupervisor } from "@/lib/roles";
import type { Resolution } from "@/types/api";

export async function generateMetadata({ params }: PageProps<"/claims/[id]">): Promise<Metadata> {
  return { title: (await params).id };
}

export default async function ClaimPage({ params, searchParams }: PageProps<"/claims/[id]">) {
  const { id } = await params;
  const chosenRun = param(await searchParams, "run");
  const [claim, profile, runs] = await Promise.all([getClaim(id), getProfile(), getAnalyses(id)]);
  const run = chosenRun || claim.latest_analysis_id;
  const analysis = run ? await getAnalysis(run) : null;
  if (analysis && analysis.claim_id !== claim.claim_id) notFound();
  const isOpen = claim.kind === "new";
  const isEarlier = analysis !== null && analysis.id !== claim.latest_analysis_id;
  return (
    <FreshAfterSubmit>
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
          <div className="flex flex-wrap items-center gap-x-5 gap-y-3">
            {isOpen && (
              <Link href={`/claims/${claim.claim_id}/edit`} className="text-link-bracketed">
                Edit
              </Link>
            )}
            {isOpen && isSupervisor(profile) && (
              <Link href={`/claims/${claim.claim_id}/resolve`} className="text-link-bracketed">
                Record outcome
              </Link>
            )}
            {analysis && (
              <Link
                href={`/claims/${claim.claim_id}/report${isEarlier ? `?run=${analysis.id}` : ""}`}
                className="text-link-bracketed"
              >
                Report
              </Link>
            )}
            {isOpen && (
              <RunAnalysisButton
                claimId={claim.claim_id}
                hasRun={runs.length > 0}
                isOutdated={claim.latest_analysis_is_outdated}
              />
            )}
          </div>
        }
      />
      <div className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_21rem]">
        <div className="min-w-0">
          {analysis && isEarlier && (
            <Notice>
              This is an earlier analysis.{" "}
              <Link
                href={`/claims/${claim.claim_id}`}
                className="font-medium underline decoration-dotted underline-offset-4"
              >
                Show the latest one
              </Link>
            </Notice>
          )}
          {isOpen && analysis?.is_outdated && !isEarlier && (
            <Notice>
              This claim or its documents changed after the analysis. Run it again to include the
              changes.
            </Notice>
          )}
          {claim.resolution && (
            <div className={analysis ? "mb-14" : undefined}>
              <ResolutionView resolution={claim.resolution} />
              {isSupervisor(profile) && <ReopenForm claimId={claim.claim_id} />}
            </div>
          )}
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
        </div>
        <aside
          aria-label="Claim file"
          // On narrow screens the analysis comes first once there is one.
          className={analysis ? undefined : "order-first lg:order-none"}
        >
          <ClaimFacts claim={claim} analysis={analysis?.result}>
            {analysis && runs.length > 1 && (
              <section>
                <h2 className="text-base font-semibold">Analyses</h2>
                <AnalysisHistory claimId={claim.claim_id} runs={runs} currentId={analysis.id} />
              </section>
            )}
          </ClaimFacts>
        </aside>
      </div>
    </FreshAfterSubmit>
  );
}

function Notice({ children }: { children: React.ReactNode }) {
  return (
    <p className="mb-8 max-w-prose rounded-lg border-[0.5px] border-ember bg-caution-soft px-4 py-3 text-caution">
      {children}
    </p>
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
