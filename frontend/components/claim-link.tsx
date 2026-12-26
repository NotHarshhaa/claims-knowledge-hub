import Link from "next/link";

/** The way back to a claim from a page about it. */
export function ClaimLink({ claim }: { claim: { claim_id: string; title: string } }) {
  return (
    <Link
      href={`/claims/${claim.claim_id}`}
      className="text-link decoration-dotted underline-offset-4 hover:underline"
    >
      <span className="ref-code">{claim.claim_id}</span> {claim.title}
    </Link>
  );
}
