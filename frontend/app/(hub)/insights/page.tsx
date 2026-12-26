import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { DayChart } from "@/components/day-chart";
import { PageTitle } from "@/components/page-title";
import { Section } from "@/components/section";
import { getInsights, getProfile } from "@/lib/api";
import {
  formatCount,
  formatDuration,
  label,
  REVIEW_LABELS,
  STATUS_LABELS,
} from "@/lib/format";
import { choice } from "@/lib/params";
import { isSupervisor } from "@/lib/roles";
import type { Insights, RetrievalStatus, ReviewDecision } from "@/types/api";

export const metadata: Metadata = { title: "Insights" };

const PERIODS = ["7", "30", "90"];

export default async function InsightsPage({ searchParams }: PageProps<"/insights">) {
  const [params, profile] = await Promise.all([searchParams, getProfile()]);
  if (!isSupervisor(profile)) notFound();
  const period = choice(params, "days", PERIODS) || "30";
  const data = await getInsights(Number(period));
  return (
    <>
      <PageTitle
        title="Insights"
        note="Claims in your regions, and how the analyses are being used."
        action={
          <nav aria-label="Period" className="flex gap-1">
            {PERIODS.map((days) => (
              <Link
                key={days}
                href={days === "30" ? "/insights" : `/insights?days=${days}`}
                aria-current={days === period ? "page" : undefined}
                className="bracketed inline-flex h-10 items-center gap-1 px-1.5 font-medium not-aria-[current=page]:before:invisible not-aria-[current=page]:after:invisible hover:text-link aria-[current=page]:text-link"
              >
                {days} days
              </Link>
            ))}
          </nav>
        }
      />
      <div className="flex flex-col gap-14">
        <ClaimFigures data={data} />
        <Section title={`Analyses in the last ${data.days} days`}>
          <div className="flex flex-col gap-6">
            <DayChart days={data.per_day} />
            <div className="grid gap-6 md:grid-cols-2">
              <Breakdown
                title="What the search found"
                total={data.analyses}
                rows={(Object.keys(STATUS_LABELS) as RetrievalStatus[]).map((status) => [
                  STATUS_LABELS[status],
                  data.by_status[status] ?? 0,
                ])}
              />
              <Breakdown
                title="What reviewers said"
                total={data.analyses}
                rows={[
                  ...(Object.keys(REVIEW_LABELS) as ReviewDecision[]).map(
                    (decision): [string, number] => [
                      REVIEW_LABELS[decision],
                      data.by_review[decision] ?? 0,
                    ],
                  ),
                  ["Not reviewed", data.by_review.not_reviewed ?? 0],
                ]}
              />
            </div>
          </div>
        </Section>
        <Performance data={data} />
      </div>
    </>
  );
}

function ClaimFigures({ data }: { data: Insights }) {
  const figures: [string, number][] = [
    ["Open claims", data.open_claims],
    ["Not analyzed yet", data.not_analyzed],
    ["Awaiting review", data.awaiting_review],
    ["Changed since the analysis", data.out_of_date],
    ["Resolved claims to learn from", data.resolved_claims],
  ];
  return (
    <dl className="grid grid-cols-2 gap-px overflow-hidden rounded-lg border-[0.5px] bg-lichen md:grid-cols-5">
      {figures.map(([name, value]) => (
        <div key={name} className="flex flex-col justify-between gap-3 bg-card p-5 last:max-md:col-span-2">
          <dt className="text-muted-foreground">{name}</dt>
          <dd className="text-3xl font-semibold">{formatCount(value)}</dd>
        </div>
      ))}
    </dl>
  );
}

function Breakdown({
  title,
  total,
  rows,
}: {
  title: string;
  total: number;
  rows: [string, number][];
}) {
  return (
    <figure className="rounded-lg border-[0.5px] bg-card p-5">
      <figcaption className="font-medium">{title}</figcaption>
      <ul className="mt-4 space-y-3">
        {rows.map(([name, value]) => (
          <li key={name}>
            <div className="flex justify-between gap-4">
              <span>{name}</span>
              <span className="tabular-nums">{formatCount(value)}</span>
            </div>
            <div aria-hidden="true" className="mt-1 h-1.5 bg-ash">
              <div
                className="h-full rounded-r-sm bg-pine"
                style={{ width: `${total ? (value / total) * 100 : 0}%` }}
              />
            </div>
          </li>
        ))}
      </ul>
    </figure>
  );
}

function Performance({ data }: { data: Insights }) {
  const time = (ms: number | null) => (ms === null ? "No data" : formatDuration(ms));
  const rows: [string, string][] = [
    ["Usual time", time(data.median_ms)],
    ["Slowest, leaving out the top 5%", time(data.slowest_ms)],
    ["Statements checked", formatCount(data.statements_checked)],
    ["Dropped for lack of a source", formatCount(data.statements_removed)],
    ["AI calls", formatCount(data.llm_calls)],
    ["AI tokens", formatCount(data.input_tokens + data.output_tokens)],
    ["Estimated AI cost", `$${data.estimated_cost_usd.toFixed(2)}`],
  ];
  return (
    <Section title="Speed, checks and cost">
      <div className="grid gap-6 md:grid-cols-2">
        <FactList title="Totals" rows={rows} />
        <FactList
          title="Average time of each step"
          rows={data.steps.map(({ step, average_ms }) => [label(step), formatDuration(average_ms)])}
        />
      </div>
    </Section>
  );
}

function FactList({ title, rows }: { title: string; rows: [string, string][] }) {
  return (
    <div className="rounded-lg border-[0.5px] bg-card p-5">
      <h3 className="font-medium">{title}</h3>
      {rows.length === 0 ? (
        <p className="mt-3 text-muted-foreground">No analyses in this period.</p>
      ) : (
        <dl className="mt-3 divide-y-[0.5px]">
          {rows.map(([name, value]) => (
            <div key={name} className="flex justify-between gap-4 py-1.5">
              <dt className="text-muted-foreground">{name}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>
      )}
    </div>
  );
}
