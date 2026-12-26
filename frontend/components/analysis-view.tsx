import { TriangleAlertIcon } from "lucide-react";
import Link from "next/link";
import { Citations } from "@/components/citations";
import { ComparisonSheet } from "@/components/comparison-sheet";
import { ReviewForm } from "@/components/review-form";
import { Section } from "@/components/section";
import { Tag } from "@/components/tag";
import { formatTime, label, REVIEW_LABELS } from "@/lib/format";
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
    <div className="flex flex-col gap-10">
      <div>
        <p className="max-w-3xl text-xl leading-snug font-medium text-pretty">{result.summary}</p>
        <p className="mt-2 text-sm text-muted-foreground">
          Analyzed {formatTime(analysis.created_at)} using {metrics.provider}.{" "}
          {analysis.review_decision
            ? `${REVIEW_LABELS[analysis.review_decision]} by ${analysis.reviewed_by}.`
            : "Not reviewed yet."}
        </p>
      </div>

      <Section title="Suggested next steps" note="Suggestions only. You decide what to follow up.">
        {result.recommendations.length === 0 ? (
          <p className="text-sm text-muted-foreground">No further steps to suggest.</p>
        ) : (
          <ol className="divide-y rounded-lg border bg-card">
            {result.recommendations.map((step) => (
              <li key={step.code} className="p-4">
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="font-semibold">{step.action}</h3>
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
        <Section title="Conflicting evidence" note="Open the sources and decide which to rely on.">
          <ul className="flex flex-col gap-2">
            {result.contradictions.map((conflict) => (
              <li
                key={conflict.claim_id + conflict.fact}
                className="flex gap-3 rounded-lg border border-conflict/25 bg-conflict-soft p-3 text-sm"
              >
                <TriangleAlertIcon
                  className="mt-0.5 size-4 shrink-0 text-conflict"
                  aria-hidden="true"
                />
                <div>
                  <p>{conflict.description}</p>
                  <div className="mt-2">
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
          <ul className="list-disc space-y-1 pl-5 text-sm">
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
          <summary className="cursor-pointer font-medium text-primary">
            Claims considered and set aside ({result.excluded_candidates.length})
          </summary>
          <ul className="mt-2 space-y-1">
            {result.excluded_candidates.map((candidate) => (
              <li key={candidate.claim_id}>
                <Link
                  href={`/claims/${candidate.claim_id}`}
                  className="text-primary underline-offset-4 hover:underline"
                >
                  <span className="font-mono text-xs">{candidate.claim_id}</span> {candidate.title}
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
      </Section>
    </div>
  );
}

function MatchDetail({ match, claimIds }: { match: HistoricalMatch; claimIds: string[] }) {
  return (
    <article className="rounded-lg border bg-card p-4">
      <h3 className="font-semibold">
        <span className="font-mono text-sm font-medium">{match.claim_id}</span> {match.title}
      </h3>
      <div className="mt-3 grid gap-5 md:grid-cols-2">
        <Statements title="What is similar" items={match.similarities} claimIds={claimIds} />
        <Statements title="What is different" items={match.differences} claimIds={claimIds} />
      </div>
      <details className="mt-4 text-sm">
        <summary className="cursor-pointer font-medium text-primary">
          Relevance score {match.relevance_score.toFixed(2)} out of 1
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
      <h4 className="text-sm text-muted-foreground">{title}</h4>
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
