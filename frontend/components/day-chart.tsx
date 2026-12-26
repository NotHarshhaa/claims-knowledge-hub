import { formatDate } from "@/lib/format";

/** One column for each day. Every value is also in the table below the chart. */
export function DayChart({ days }: { days: { day: string; analyses: number }[] }) {
  const highest = Math.max(1, ...days.map((item) => item.analyses));
  const busy = days.filter((item) => item.analyses > 0);
  return (
    <figure className="rounded-lg border-[0.5px] bg-card p-5">
      <figcaption className="font-medium">Analyses per day</figcaption>
      <div className="mt-5 flex gap-3">
        <div
          aria-hidden="true"
          className="axis-label flex h-40 flex-col justify-between text-right text-muted-foreground tabular-nums"
        >
          <span className="-translate-y-1/2">{highest}</span>
          <span className="translate-y-1/2">0</span>
        </div>
        <div className="min-w-0 grow">
          <div
            aria-hidden="true"
            className="flex h-40 items-stretch gap-px border-t border-b border-t-lichen border-b-ink sm:gap-0.5"
          >
            {days.map(({ day, analyses }) => (
              <div key={day} className="group relative flex min-w-0 grow basis-0 items-end">
                <span className="absolute inset-0 group-hover:bg-accent" />
                <span
                  className="relative mx-auto block w-full max-w-6 rounded-t-sm bg-pine group-hover:bg-ink"
                  style={{ height: `${(analyses / highest) * 100}%` }}
                />
                <span className="pointer-events-none absolute bottom-full left-1/2 z-10 mb-1 hidden -translate-x-1/2 rounded-sm bg-charcoal px-2 py-1 text-xs whitespace-nowrap text-bone group-first:left-0 group-first:translate-x-0 group-last:right-0 group-last:left-auto group-last:translate-x-0 group-hover:block">
                  {formatDate(day)}: {analyses} {analyses === 1 ? "analysis" : "analyses"}
                </span>
              </div>
            ))}
          </div>
          <div
            aria-hidden="true"
            className="axis-label mt-1.5 flex justify-between text-muted-foreground"
          >
            <span>{formatDate(days[0].day)}</span>
            <span>{formatDate(days[days.length - 1].day)}</span>
          </div>
        </div>
      </div>
      <details className="mt-4">
        <summary className="w-fit cursor-pointer">
          <span className="text-link-bracketed">Show as a table</span>
        </summary>
        {busy.length === 0 ? (
          <p className="mt-2">No analyses in this period.</p>
        ) : (
          <table className="mt-2 text-left">
            <thead>
              <tr className="*:pr-8 *:pb-1 *:font-medium">
                <th scope="col">Day</th>
                <th scope="col">Analyses</th>
              </tr>
            </thead>
            <tbody>
              {busy.map(({ day, analyses }) => (
                <tr key={day} className="*:pr-8">
                  <td>{formatDate(day)}</td>
                  <td className="tabular-nums">{analyses}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </details>
    </figure>
  );
}
