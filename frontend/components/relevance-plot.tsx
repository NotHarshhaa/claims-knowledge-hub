import Link from "next/link";
import { COMPARABILITY_LABELS } from "@/lib/format";
import type { AnalysisResult, Comparability } from "@/types/api";

type Mark = Comparability | "set_aside";

const MARKS: Record<Mark, { text: string; dot: string }> = {
  comparable: { text: COMPARABILITY_LABELS.comparable, dot: "border-emerald bg-emerald" },
  near_match: { text: COMPARABILITY_LABELS.near_match, dot: "border-ink bg-bone" },
  limited: { text: COMPARABILITY_LABELS.limited, dot: "border-ink bg-sage" },
  set_aside: { text: "Set aside", dot: "border-dashed border-ink bg-sage" },
};

const TICKS = [0, 0.25, 0.5, 0.75, 1];

/** Every past claim that was considered, placed by how alike the events are. */
export function RelevancePlot({ result }: { result: AnalysisResult }) {
  const points = [
    ...result.historical_matches.map((match) => ({ ...match, mark: match.comparability as Mark })),
    ...result.excluded_candidates.map((claim) => ({ ...claim, mark: "set_aside" as Mark })),
  ].sort((a, b) => b.relevance_score - a.relevance_score);
  if (points.length === 0) return null;
  const used = (Object.keys(MARKS) as Mark[]).filter((mark) =>
    points.some((point) => point.mark === mark),
  );

  return (
    <figure>
      <figcaption className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
        <span className="font-medium">How alike the events are</span>
        <span className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
          {used.map((mark) => (
            <span key={mark} className="inline-flex items-center gap-1.5">
              <Dot mark={mark} />
              {MARKS[mark].text}
            </span>
          ))}
        </span>
      </figcaption>
      <div className="relative mt-3">
        <div aria-hidden="true" className="absolute inset-y-0 right-10 left-24">
          {TICKS.map((tick) => (
            <span
              key={tick}
              className="absolute inset-y-0 border-l border-dotted border-slate/50"
              style={{ left: `${tick * 100}%` }}
            />
          ))}
        </div>
        <ul className="relative py-1">
          {points.map(({ claim_id, title, relevance_score, mark }) => (
            <li key={claim_id}>
              <Link
                href={`/claims/${claim_id}`}
                title={title}
                className="group flex h-7 items-center rounded-sm hover:bg-moss/25"
              >
                <span className="ref-code w-24 shrink-0 truncate pr-2 text-link">{claim_id}</span>
                <span aria-hidden="true" className="relative h-px grow">
                  <span
                    className="absolute left-0 h-px bg-ink/50 group-hover:bg-ink"
                    style={{ width: `${relevance_score * 100}%` }}
                  />
                  <span
                    className="absolute -translate-x-1/2 -translate-y-1/2"
                    style={{ left: `${relevance_score * 100}%` }}
                  >
                    <Dot mark={mark} />
                  </span>
                </span>
                <span className="axis-label w-10 shrink-0 text-right tabular-nums">
                  {relevance_score.toFixed(2)}
                </span>
                <span className="sr-only">out of 1. {MARKS[mark].text}.</span>
              </Link>
            </li>
          ))}
        </ul>
      </div>
      <div
        aria-hidden="true"
        className="axis-label mr-10 ml-24 flex justify-between border-t border-ink pt-1"
      >
        <span className="bracketed">Unlike</span>
        <span className="bracketed">Alike</span>
      </div>
    </figure>
  );
}

function Dot({ mark }: { mark: Mark }) {
  return (
    <span
      aria-hidden="true"
      className={`block size-2.5 rounded-full border ring-2 ring-sage ${MARKS[mark].dot}`}
    />
  );
}
