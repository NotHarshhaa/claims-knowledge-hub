import { ClaimTimeline } from "@/components/claim-timeline";
import { SourceList } from "@/components/source-list";
import { EvidenceForm } from "@/components/evidence-form";
import { NoteForm } from "@/components/note-form";
import { label } from "@/lib/format";
import type { AnalysisResult, ClaimAttributes, ClaimDetail } from "@/types/api";

const ATTRIBUTES: [keyof ClaimAttributes, string][] = [
  ["loss_type", "Type of loss"],
  ["incident_context", "Circumstances"],
  ["damage_category", "Damage"],
  ["severity", "Severity"],
  ["coverage_context", "Policy status"],
  ["liability_context", "Liability"],
  ["vehicle_use", "Vehicle use"],
];

/** The claim file: what happened, how it was classified, and its documents. */
export function ClaimFacts({
  claim,
  analysis,
  children,
}: {
  claim: ClaimDetail;
  analysis?: AnalysisResult;
  children?: React.ReactNode;
}) {
  const attributes = analysis?.attributes ?? claim.attributes;
  const exclusions = attributes.policy_exclusions.map(label).join(", ");
  return (
    <div className="flex flex-col divide-y-[0.5px] rounded-lg border-[0.5px] bg-card px-5 *:py-5">
      <section>
        <h2 className="text-base font-semibold">What happened</h2>
        <p className="mt-2">{claim.description}</p>
        <p className="mt-2">{claim.damage_description}</p>
      </section>
      <section>
        <h2 className="mb-3 text-base font-semibold">Timeline</h2>
        <ClaimTimeline claim={claim} />
      </section>
      <section>
        <h2 className="text-base font-semibold">Claim details</h2>
        <dl className="mt-2 grid grid-cols-[7rem_1fr] gap-x-3 gap-y-1.5">
          <Fact name="Claimant" value={claim.claimant_name} />
          <Fact name="Policy" value={claim.policy_number} mono />
          <Fact name="Insured item" value={claim.asset} />
          <Fact name="Location" value={claim.location} />
          {ATTRIBUTES.filter(([key]) => attributes[key] !== "not_applicable").map(([key, name]) => (
            <Fact
              key={key}
              name={name}
              value={label(attributes[key] as string)}
              note={
                analysis?.attribute_origins[key] === "extracted"
                  ? "Read from the description"
                  : undefined
              }
            />
          ))}
          <Fact name="Exclusions" value={exclusions || "None listed"} />
        </dl>
      </section>
      <section>
        <h2 className="text-base font-semibold">Notes and documents</h2>
        <SourceList sources={claim.sources} />
        {claim.kind === "new" && (
          <div className="mt-3 flex flex-col gap-2">
            <NoteForm claimId={claim.claim_id} />
            <EvidenceForm claimId={claim.claim_id} />
          </div>
        )}
      </section>
      {children}
    </div>
  );
}

function Fact({
  name,
  value,
  note,
  mono = false,
}: {
  name: string;
  value: string;
  note?: string;
  mono?: boolean;
}) {
  return (
    <>
      <dt className="text-muted-foreground">{name}</dt>
      <dd className={mono ? "font-mono" : undefined}>
        {value}
        {note && <span className="block text-xs text-muted-foreground">{note}</span>}
      </dd>
    </>
  );
}
