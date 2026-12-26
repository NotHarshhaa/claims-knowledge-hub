import { TriangleAlertIcon } from "lucide-react";
import Link from "next/link";
import { Citations } from "@/components/citations";
import { ComparisonSheet } from "@/components/comparison-sheet";
import { RelevancePlot } from "@/components/relevance-plot";
import { ReviewForm } from "@/components/review-form";
import { Section } from "@/components/section";
import { Tag } from "@/components/tag";
import {
  formatCount,
  formatDuration,
  formatTime,
  label,
  plural,
  REVIEW_LABELS,
} from "@/lib/format";
import type { AnalysisDetail, HistoricalMatch, Recommendation, Statement } from "@/types/api";

const BASIS: Record<Recommendation["basis"], string> = {
  historical_evidence: "From past claims",
  information_gap: "Missing from this file",
  contradiction: "Conflict in this file",
  llm: "AI suggestion",
};

const SCORE_PARTS: Record<string, string> = {
  incident_context: "Circumstances",
  loss_type: "Type of loss",
  damage_category: "Damage",
  severity: "Severity",
  text: "Wording",
  language_model: "AI judgement",
};

export function AnalysisView({ analysis }: { analysis: AnalysisDetail }) {
  const { result, metrics } = analysis;
  const claimIds = [
    result.claim_id,
    ...result.historical_matches.map((match) => match.claim_id),
    ...result.excluded_candidates.map((candidate) => candidate.claim_id),
  ];
  const unknowns = [...result.uncertainties, ...result.warnings];

  return (
    <div className="flex flex-col gap-14">
      <div className="grid gap-x-12 gap-y-8 xl:grid-cols-2">
        <div>
          <p className="text-xl font-medium text-pretty">{result.summary}</p>
          <p className="mt-3 text-muted-foreground">
            Analyzed {formatTime(analysis.created_at)} using {metrics.provider}.{" "}
            {analysis.review_decision
              ? `${REVIEW_LABELS[analysis.review_decision]} by ${analysis.reviewed_by}.`
              : "Not reviewed yet."}
          </p>
        </div>
        <RelevancePlot result={result} />
      </div>

      <Section
        title="Suggested next steps"
        note="Suggestions only. You decide what to follow up."
        mark={plural(result.recommendations.length, "step")}
      >
        {result.recommendations.length === 0 ? (
          <p className="text-sm text-muted-foreground">No further steps to suggest.</p>
        ) : (
          <ol className="divide-y-[0.5px] rounded-lg border-[0.5px] bg-card">
            {result.recommendations.map((step) => (
              <li key={step.code} className="px-5 py-4">
                <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                  <h3 className="text-base font-semibold">{step.action}</h3>
                  {step.priority === "high" && <Tag tone="caution">Do first</Tag>}
                </div>
                <p className="mt-1 max-w-prose text-sm">{step.rationale}</p>
                <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                  {BASIS[step.basis]}
                  <Citations refs={step.citations} claimIds={claimIds} />
                </div>
              </li>
            ))}
          </ol>
        )}
      </Section>

      {result.contradictions.length > 0 && (
        <Section
          title="Conflicting evidence"
          note="Open the sources and decide which to rely on."
          mark={plural(result.contradictions.length, "conflict")}
        >
          <ul className="divide-y-[0.5px] divide-bone/25 rounded-lg bg-charcoal text-bone">
            {result.contradictions.map((conflict) => (
              <li
                key={conflict.claim_id + conflict.fact}
                className="flex gap-3 px-5 py-4"
              >
                <TriangleAlertIcon
                  className="mt-0.5 size-4 shrink-0 stroke-[1.25] text-[#ff9a66]"
                  aria-hidden="true"
                />
                <div>
                  <p>{conflict.description}</p>
                  <div className="mt-1 [--link:var(--color-moss)]">
                    <Citations refs={Object.values(conflict.values).flat()} claimIds={claimIds} />
                  </div>
                </div>
              </li>
            ))}
          </ul>
        </Section>
      )}

      {result.historical_matches.length > 0 && (
        <>
          <Section
            title="Side by side"
            note="Outcomes are shown as history. They do not predict this claim."
            mark={plural(result.historical_matches.length, "past claim")}
          >
            <ComparisonSheet result={result} claimIds={claimIds} />
          </Section>
          <Section title="Why these claims were chosen">
            <div className="flex flex-col gap-3">
              {result.historical_matches.map((match) => (
                <MatchDetail key={match.claim_id} match={match} claimIds={claimIds} />
              ))}
            </div>
          </Section>
        </>
      )}

      {unknowns.length > 0 && (
        <Section title="What is still uncertain">
          <ul className="list-disc space-y-1 pl-5 marker:text-pine">
            {unknowns.map((text) => (
              <li key={text} className="max-w-prose">
                {text}
              </li>
            ))}
          </ul>
        </Section>
      )}

      {result.excluded_candidates.length > 0 && (
        <details className="text-sm">
          <summary className="w-fit cursor-pointer">
            <span className="text-link-bracketed">
              Claims considered and set aside ({result.excluded_candidates.length})
            </span>
          </summary>
          <ul className="mt-2 space-y-1">
            {result.excluded_candidates.map((candidate) => (
              <li key={candidate.claim_id}>
                <Link
                  href={`/claims/${candidate.claim_id}`}
                  className="text-link decoration-dotted underline-offset-4 hover:underline"
                >
                  <span className="ref-code">{candidate.claim_id}</span> {candidate.title}
                </Link>
                <span className="text-muted-foreground">
                  {" "}
                  {candidate.reason} ({candidate.relevance_score.toFixed(2)})
                </span>
              </li>
            ))}
          </ul>
        </details>
      )}

      <Section
        title="Your review"
        note="This records your view of the analysis. It does not decide the claim."
      >
        <ReviewForm
          key={analysis.id}
          analysisId={analysis.id}
          decision={analysis.review_decision}
          notes={analysis.review_notes}
        />
        <p className="mt-6 text-xs text-muted-foreground">
          Took {formatDuration(metrics.latency_ms)}. {plural(metrics.statements_checked, "statement")}{" "}
          checked against their sources, {formatCount(metrics.statements_removed)} dropped.
          {metrics.llm_calls > 0 &&
            ` ${plural(metrics.llm_calls, "AI call")}, ${plural(metrics.input_tokens + metrics.output_tokens, "token")}.`}
        </p>
      </Section>
    </div>
  );
}

function MatchDetail({ match, claimIds }: { match: HistoricalMatch; claimIds: string[] }) {
  return (
    <article className="rounded-lg border-[0.5px] bg-card p-5">
      <h3 className="text-base font-semibold">
        <span className="font-mono text-sm">{match.claim_id}</span> {match.title}
      </h3>
      <div className="mt-4 grid gap-x-8 gap-y-5 md:grid-cols-2">
        <Statements title="What is similar" items={match.similarities} claimIds={claimIds} />
        <Statements title="What is different" items={match.differences} claimIds={claimIds} />
      </div>
      <details className="mt-4 text-sm">
        <summary className="w-fit cursor-pointer">
          <span className="text-link-bracketed">
            Relevance score {match.relevance_score.toFixed(2)} out of 1
          </span>
        </summary>
        <dl className="mt-2 flex flex-wrap gap-x-6 gap-y-1 text-muted-foreground">
          {Object.entries(match.score_breakdown).map(([part, value]) => (
            <div key={part} className="flex gap-1.5">
              <dt>{SCORE_PARTS[part] ?? label(part)}</dt>
              <dd className="text-foreground tabular-nums">{value.toFixed(2)}</dd>
            </div>
          ))}
        </dl>
        <p className="mt-2 max-w-prose text-muted-foreground">
          The score only measures how alike the events are. Coverage, liability and outcome do not
          count towards it.
        </p>
      </details>
    </article>
  );
}

function Statements({
  title,
  items,
  claimIds,
}: {
  title: string;
  items: Statement[];
  claimIds: string[];
}) {
  return (
    <div>
      <h4 className="axis-label border-b border-dotted border-slate/60 pb-1.5">{title}</h4>
      {items.length === 0 ? (
        <p className="mt-2 text-sm">Nothing found.</p>
      ) : (
        <ul className="mt-2 space-y-3 text-sm">
          {items.map((item) => (
            <li key={item.text}>
              <p>
                {item.text}
                {item.origin === "llm" && (
                  <span className="text-muted-foreground"> (written by AI)</span>
                )}
              </p>
              <div className="mt-1 flex flex-wrap items-center gap-1">
                {item.material && <Tag tone="caution">Matters</Tag>}
                <Citations refs={item.citations} claimIds={claimIds} />
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
