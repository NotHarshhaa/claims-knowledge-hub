import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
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
      <h1 className="text-2xl font-semibold">Audit log</h1>
      <p className="mb-6 text-muted-foreground">
        The latest 200 events.{" "}
        <Link
          href={refusedOnly ? "/audit" : "/audit?show=refused"}
          className="text-primary underline underline-offset-4"
        >
          {refusedOnly ? "Show all events" : "Show refused requests only"}
        </Link>
      </p>
      {events.length === 0 ? (
        <p>No events to show.</p>
      ) : (
        <div className="overflow-hidden rounded-lg border bg-card">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="pl-4">Time</TableHead>
                <TableHead>Person</TableHead>
                <TableHead>Action</TableHead>
                <TableHead>Record</TableHead>
                <TableHead className="pr-4">Result</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {events.map((event) => (
                <TableRow key={event.id}>
                  <TableCell className="pl-4 tabular-nums">{formatTime(event.at)}</TableCell>
                  <TableCell>{event.actor}</TableCell>
                  <TableCell>{ACTIONS[event.action] ?? event.action}</TableCell>
                  <TableCell className="font-mono text-xs">{event.resource}</TableCell>
                  <TableCell className="pr-4">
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
