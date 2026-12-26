import { formatDate } from "@/lib/format";
import type { ClaimDetail } from "@/types/api";

/** The dates on file, in order, as plotted points on one line. */
export function ClaimTimeline({ claim }: { claim: ClaimDetail }) {
  const events = [
    { date: claim.incident_date, text: "Date of loss", isKey: true },
    { date: claim.reported_date, text: "Reported", isKey: true },
    ...claim.sources
      .filter((source) => source.dated !== null)
      .map((source) => ({ date: source.dated as string, text: source.title, isKey: false })),
    ...(claim.resolution
      ? [{ date: claim.resolution.resolved_date, text: "Resolved", isKey: true }]
      : []),
  ].sort((a, b) => a.date.localeCompare(b.date));

  return (
    <ol>
      {events.map((event, index) => (
        <li key={event.date + event.text} className="relative flex gap-3 pb-3 last:pb-0">
          <time dateTime={event.date} className="axis-label w-22 shrink-0 pt-0.5 whitespace-nowrap">
            {formatDate(event.date)}
          </time>
          {index < events.length - 1 && (
            <span
              aria-hidden="true"
              className="absolute top-3 -bottom-1.5 left-26 border-l border-ink"
            />
          )}
          <span
            aria-hidden="true"
            className={`relative mt-1.5 size-2.5 shrink-0 rounded-full border border-ink ${event.isKey ? "bg-ink" : "bg-bone"}`}
          />
          <span className={event.isKey ? "font-medium" : "text-muted-foreground"}>{event.text}</span>
        </li>
      ))}
    </ol>
  );
}
