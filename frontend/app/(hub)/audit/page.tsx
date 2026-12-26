import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { FilterBar } from "@/components/filter-bar";
import { SelectField, TextField } from "@/components/form-fields";
import { PageTitle } from "@/components/page-title";
import { Pagination } from "@/components/pagination";
import { Tag } from "@/components/tag";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { AUDIT_PAGE_SIZE, auditQuery, getAuditEvents, getProfile } from "@/lib/api";
import { formatTime } from "@/lib/format";
import { choice, dateParam, pageNumber, param } from "@/lib/params";
import { isSupervisor } from "@/lib/roles";

export const metadata: Metadata = { title: "Audit log" };

const ACTIONS: Record<string, string> = {
  "auth.login": "Signed in",
  "auth.password": "Changed own password",
  "auth.sign_out_everywhere": "Signed out everywhere",
  "claim.view": "Viewed claim",
  "claim.create": "Created claim",
  "claim.edit": "Edited claim",
  "claim.resolve": "Recorded outcome",
  "claim.reopen": "Reopened claim",
  "claim.import": "Imported claims",
  "note.add": "Added note",
  "evidence.upload": "Added evidence",
  "source.view": "Viewed source",
  "source.download": "Downloaded source",
  "source.withdraw": "Withdrew source",
  "analysis.run": "Ran analysis",
  "analysis.view": "Viewed analysis",
  "analysis.review": "Reviewed analysis",
  "audit.view": "Opened audit log",
  "audit.export": "Downloaded audit log",
  "insights.view": "Opened insights",
  "user.list": "Opened accounts",
  "user.create": "Created account",
  "user.edit": "Edited account",
  "user.reset_password": "Reset a password",
  "data.purge": "Deleted old data",
};

export default async function AuditPage({ searchParams }: PageProps<"/audit">) {
  const [params, profile] = await Promise.all([searchParams, getProfile()]);
  if (!isSupervisor(profile)) notFound();
  const page = pageNumber(params);
  const filters = {
    actor: param(params, "actor").slice(0, 255),
    resource: param(params, "resource").slice(0, 255),
    action: choice(params, "action", Object.keys(ACTIONS)),
    since: dateParam(params, "since"),
    until: dateParam(params, "until"),
    show: choice(params, "show", ["refused"]),
  };
  const { show, ...rest } = filters;
  const query = { ...rest, denied_only: show === "refused" };
  const { items, total } = await getAuditEvents(query, page);
  return (
    <>
      <PageTitle
        title="Audit log"
        note="Who opened or changed what, and which requests were refused."
        action={
          // A plain link, because this is a download and not a page.
          <a href={`/api/audit/export?${auditQuery(query)}`} className="text-link-bracketed" download>
            Download as CSV
          </a>
        }
      />
      <FilterBar action="/audit" values={filters}>
        <div className="w-full sm:w-52">
          <TextField label="Person" name="actor" defaultValue={filters.actor} />
        </div>
        <div className="w-full sm:w-40">
          <TextField label="Record" name="resource" defaultValue={filters.resource} />
        </div>
        <div className="w-full sm:w-52">
          <SelectField
            label="Action"
            name="action"
            options={["", ...Object.keys(ACTIONS)]}
            names={{ "": "Any action", ...ACTIONS }}
            defaultValue={filters.action}
          />
        </div>
        <div className="w-36">
          <SelectField
            label="Result"
            name="show"
            options={["", "refused"]}
            names={{ "": "All", refused: "Refused only" }}
            defaultValue={filters.show}
          />
        </div>
        <div className="w-40">
          <TextField label="From" name="since" type="date" defaultValue={filters.since} />
        </div>
        <div className="w-40">
          <TextField label="To" name="until" type="date" defaultValue={filters.until} />
        </div>
      </FilterBar>
      {items.length > 0 && (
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
              {items.map((event) => (
                <TableRow key={event.id}>
                  <TableCell className="pl-5">{formatTime(event.at)}</TableCell>
                  <TableCell>{event.actor}</TableCell>
                  <TableCell>{ACTIONS[event.action] ?? event.action}</TableCell>
                  <TableCell className="ref-code">{event.resource}</TableCell>
                  <TableCell className="pr-5">
                    {event.allowed ? "Allowed" : <Tag tone="conflict">Refused</Tag>}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
      {total === 0 ? (
        <p>No events match.</p>
      ) : (
        <Pagination
          page={page}
          pageSize={AUDIT_PAGE_SIZE}
          total={total}
          path="/audit"
          filters={filters}
        />
      )}
    </>
  );
}
