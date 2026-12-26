import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { PageTitle } from "@/components/page-title";
import { Tag } from "@/components/tag";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { getAuditEvents, getProfile } from "@/lib/api";
import { formatTime } from "@/lib/format";

export const metadata: Metadata = { title: "Audit log" };

const ACTIONS: Record<string, string> = {
  "auth.login": "Signed in",
  "claim.view": "Viewed claim",
  "claim.create": "Created claim",
  "evidence.upload": "Added evidence",
  "source.view": "Viewed source",
  "source.download": "Downloaded source",
  "analysis.run": "Ran analysis",
  "analysis.view": "Viewed analysis",
  "analysis.review": "Reviewed analysis",
  "audit.view": "Opened audit log",
};

export default async function AuditPage({ searchParams }: PageProps<"/audit">) {
  const profile = await getProfile();
  if (profile.role === "adjuster") notFound();
  const refusedOnly = (await searchParams).show === "refused";
  const events = await getAuditEvents(refusedOnly);
  return (
    <>
      <PageTitle
        title="Audit log"
        note="The latest 200 events."
        action={
          <Link
            href={refusedOnly ? "/audit" : "/audit?show=refused"}
            className="text-link-bracketed"
          >
            {refusedOnly ? "Show all events" : "Show refused requests only"}
          </Link>
        }
      />
      {events.length === 0 ? (
        <p>No events to show.</p>
      ) : (
        <div className="overflow-hidden rounded-lg border-[0.5px] bg-card">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="pl-5">Time</TableHead>
                <TableHead>Person</TableHead>
                <TableHead>Action</TableHead>
                <TableHead>Record</TableHead>
                <TableHead className="pr-5">Result</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {events.map((event) => (
                <TableRow key={event.id}>
                  <TableCell className="axis-label pl-5">{formatTime(event.at)}</TableCell>
                  <TableCell>{event.actor}</TableCell>
                  <TableCell>{ACTIONS[event.action] ?? event.action}</TableCell>
                  <TableCell className="axis-label">{event.resource}</TableCell>
                  <TableCell className="pr-5">
                    {event.allowed ? "Allowed" : <Tag tone="conflict">Refused</Tag>}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </>
  );
}
