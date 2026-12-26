import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { ClaimLink } from "@/components/claim-link";
import { LogoMark } from "@/components/logo";
import { PageTitle } from "@/components/page-title";
import { PrintButton } from "@/components/print-button";
import { getAnalysis, getClaim } from "@/lib/api";
import {
  COMPARABILITY_LABELS,
  formatDate,
  formatTime,
  label,
  REVIEW_LABELS,
  VERDICT_LABELS,
} from "@/lib/format";
import { param } from "@/lib/params";
import type { AnalysisDetail, ClaimDetail, HistoricalMatch } from "@/types/api";

export async function generateMetadata({
  params,
}: PageProps<"/claims/[id]/report">): Promise<Metadata> {
  // Browsers suggest this as the name of the PDF.
  return { title: `Report ${(await params).id}` };
}

export default async function ReportPage({
  params,
  searchParams,
}: PageProps<"/claims/[id]/report">) {
  const claim = await getClaim((await params).id);
  const run = param(await searchParams, "run") || claim.latest_analysis_id;
  const analysis = run ? await getAnalysis(run) : null;
  if (!analysis || analysis.claim_id !== claim.claim_id) notFound();
  return (
    <>
      {/* The site header is not printed, so paper gets its own. */}
      <p className="mb-6 hidden items-center gap-2 font-medium tracking-[0.05em] uppercase print:flex">
        <LogoMark />
        Claims Knowledge Hub
      </p>
      <PageTitle
        title="Analysis report"
        above={<ClaimLink claim={claim} />}
        action={<PrintButton />}
      />
      <article className="flex max-w-4xl flex-col gap-10 rounded-lg border-[0.5px] bg-card p-6 text-sm sm:p-10 print:max-w-none print:rounded-none print:border-0 print:p-0">
        <ReportBody claim={claim} analysis={analysis} />
      </article>
    </>
  );
}

function ReportBody({ claim, analysis }: { claim: ClaimDetail; analysis: AnalysisDetail }) {
  const { result, metrics } = analysis;
  const unknowns = [
    ...result.uncertainties,
    ...result.warnings,
    ...result.information_gaps.map((gap) => gap.description),
  ];
  return (
    <>
      <Part title="Claim">
        <Facts
          rows={[
            ["Reference", claim.claim_id],
            ["Claimant", claim.claimant_name],
            ["Policy", claim.policy_number],
            ["Insured item", claim.asset],
            ["Location", claim.location],
            ["Date of loss", formatDate(claim.incident_date)],
            ["Reported", formatDate(claim.reported_date)],
          ]}
        />
        <p className="mt-4">{claim.description}</p>
        <p className="mt-2">{claim.damage_description}</p>
      </Part>

      <Part title="Result">
        <p className="text-base font-medium">{result.summary}</p>
        <p className="mt-2 text-muted-foreground">
          Analyzed {formatTime(analysis.created_at)} by {analysis.created_by} using{" "}
          {metrics.provider}.
          {analysis.is_outdated && " The claim or its documents changed after this."}
        </p>
      </Part>

      {result.contradictions.length > 0 && (
        <Part title="Conflicting evidence">
          <List items={result.contradictions.map((conflict) => conflict.description)} />
        </Part>
      )}

      {result.recommendations.length > 0 && (
        <Part title="Suggested next steps">
          <ol className="list-decimal space-y-2 pl-5">
            {result.recommendations.map((step) => (
              <li key={step.code} className="break-inside-avoid">
                <span className="font-medium">{step.action}.</span> {step.rationale}
                <Refs refs={step.citations} />
              </li>
            ))}
          </ol>
        </Part>
      )}

      {result.historical_matches.map((match) => (
        <MatchPart key={match.claim_id} match={match} />
      ))}

      {unknowns.length > 0 && (
        <Part title="Missing or uncertain">
          <List items={[...new Set(unknowns)]} />
        </Part>
      )}

      <Part title="Notes and documents">
        {claim.sources.length === 0 ? (
          <p>None on file.</p>
        ) : (
          <ul className="space-y-1">
            {claim.sources.map((source) => (
              <li key={source.ref}>
                <span className="ref-code">{source.ref}</span> {source.title}
                {source.dated && `, ${formatDate(source.dated)}`}
              </li>
            ))}
          </ul>
        )}
      </Part>

      <Part title="Review">
        <p>
          {analysis.review_decision
            ? `${REVIEW_LABELS[analysis.review_decision]} by ${analysis.reviewed_by}${analysis.reviewed_at ? `, ${formatTime(analysis.reviewed_at)}` : ""}.`
            : "Not reviewed yet."}
        </p>
        {analysis.review_notes && <p className="mt-2 whitespace-pre-wrap">{analysis.review_notes}</p>}
      </Part>

      <p className="border-t border-dotted border-pine pt-5 text-xs text-muted-foreground">
        This report supports an investigation. It does not decide coverage, liability or settlement.
        Past outcomes are shown as history and do not predict this claim.
      </p>
    </>
  );
}

function MatchPart({ match }: { match: HistoricalMatch }) {
  return (
    <Part title={`Compared with ${match.claim_id}`}>
      <p className="break-after-avoid">
        {match.title}. {COMPARABILITY_LABELS[match.comparability]}, relevance{" "}
        {match.relevance_score.toFixed(2)} out of 1.
      </p>
      <div className="mt-3 overflow-x-auto">
        <table className="w-full min-w-136 text-left">
          <thead className="border-b border-ink">
            <tr className="*:py-1.5 *:pr-4 *:font-medium">
              <th scope="col">Point</th>
              <th scope="col">This claim</th>
              <th scope="col">{match.claim_id}</th>
              <th scope="col">Comparison</th>
            </tr>
          </thead>
          <tbody className="divide-y-[0.5px]">
            {match.dimensions.map((row) => (
              <tr key={row.dimension} className="break-inside-avoid align-top *:py-2 *:pr-4">
                <th scope="row" className="font-medium">
                  {label(row.dimension)}
                </th>
                <td>{row.new_value}</td>
                <td>
                  {row.historical_value}
                  <Refs refs={row.citations} />
                </td>
                <td>{VERDICT_LABELS[row.verdict]}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {match.differences.length > 0 && (
        <div className="mt-4">
          <h3 className="mb-1.5 font-medium">What is different</h3>
          <List items={match.differences.map((item) => item.text)} />
        </div>
      )}
    </Part>
  );
}

function Part({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section>
      <h2 className="mb-3 break-after-avoid text-xl font-semibold">{title}</h2>
      {children}
    </section>
  );
}

function Facts({ rows }: { rows: [string, string][] }) {
  return (
    <dl className="grid grid-cols-[8rem_1fr] gap-x-4 gap-y-1">
      {rows.map(([name, value]) => (
        <div key={name} className="contents">
          <dt className="text-muted-foreground">{name}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  );
}

function List({ items }: { items: string[] }) {
  return (
    <ul className="list-disc space-y-1 pl-5 marker:text-pine">
      {items.map((item) => (
        <li key={item}>{item}</li>
      ))}
    </ul>
  );
}

function Refs({ refs }: { refs: string[] }) {
  return refs.length > 0 && <span className="ref-code block">{refs.join(", ")}</span>;
}
