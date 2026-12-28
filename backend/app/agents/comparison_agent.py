"""Compares a new claim with a historical one, dimension by dimension.

A difference is "material" when it could change how the claim is investigated or decided.
A relevant claim with a material coverage or liability difference is a near match: the
events look alike, but its outcome does not carry over.
"""

from pydantic import BaseModel

from app.agents.retrieval_agent import Candidate
from app.agents.wording import capitalize, join, label
from app.schemas.analysis import (
    Dimension,
    DimensionComparison,
    HistoricalMatch,
    Relevance,
    Statement,
    Verdict,
)
from app.schemas.claims import (
    ClaimAttributes,
    ClaimRecord,
    CoverageContext,
    EvidenceType,
    LiabilityContext,
    SourceType,
    VehicleUse,
)
from app.services.llm import LLMClient, LLMUsage
from app.services.masking import mask_sensitive
from app.services.untrusted import WITHHELD, as_data, has_instructions, without_instructions

Finding = tuple[DimensionComparison, list[Statement], list[Statement]]

_NOTE = {SourceType.INVESTIGATION_NOTE}
_POLICY = {SourceType.POLICY_DOCUMENT}
_DAMAGE_EVIDENCE = {
    EvidenceType.VEHICLE_PHOTOGRAPHS,
    EvidenceType.PROPERTY_PHOTOGRAPHS,
    EvidenceType.CONTRACTOR_REPORT,
    EvidenceType.FIRE_REPORT,
    EvidenceType.WEATHER_REPORT,
}
_LIABILITY_EVIDENCE = {EvidenceType.WITNESS_STATEMENT, EvidenceType.TRAFFIC_CAMERA_FOOTAGE}
_UNSETTLED_LIABILITY = {LiabilityContext.UNKNOWN, LiabilityContext.UNDER_INVESTIGATION}


def cite(claim: ClaimRecord, *kinds: set) -> list[str]:
    """IDs of the claim's sources of the given kinds, or the claim itself if it has none."""
    wanted = set().union(*kinds)
    refs = [s.ref for s in claim.sources if s.source_type in wanted or s.evidence_type in wanted]
    return refs or [claim.claim_id]


def _compare_incident(
    new: ClaimRecord, attributes: ClaimAttributes, old: ClaimRecord, breakdown: dict[str, float]
) -> Finding:
    mine, theirs = attributes.incident_context, old.attributes.incident_context
    citations = cite(old, _NOTE, {EvidenceType.INCIDENT_REPORT})
    similarities, differences = [], []
    if "unknown" in (mine, theirs):
        verdict = Verdict.UNKNOWN
    elif mine == theirs:
        verdict = Verdict.SIMILAR
        similarities.append(
            Statement(
                dimension=Dimension.INCIDENT,
                text=f"Same circumstances: {label(mine)}.",
                citations=citations,
            )
        )
    else:
        verdict = Verdict.PARTIAL if breakdown["incident_context"] else Verdict.DIFFERENT
        differences.append(
            Statement(
                dimension=Dimension.INCIDENT,
                text=f"Different circumstances: {label(theirs)}, not {label(mine)}.",
                citations=citations,
            )
        )
    row = DimensionComparison(
        dimension=Dimension.INCIDENT,
        verdict=verdict,
        new_value=capitalize(label(mine)),
        historical_value=capitalize(label(theirs)),
        citations=citations,
    )
    return row, similarities, differences


def _compare_damage(
    new: ClaimRecord, attributes: ClaimAttributes, old: ClaimRecord, breakdown: dict[str, float]
) -> Finding:
    mine, theirs = attributes.damage_category, old.attributes.damage_category
    my_severity, their_severity = attributes.severity, old.attributes.severity
    citations = cite(old, _DAMAGE_EVIDENCE)
    severity_differs = my_severity != their_severity and "unknown" not in (
        my_severity,
        their_severity,
    )
    similarities, differences = [], []
    if "unknown" in (mine, theirs):
        verdict = Verdict.UNKNOWN
    elif mine == theirs:
        verdict = Verdict.PARTIAL if severity_differs else Verdict.SIMILAR
        similarities.append(
            Statement(
                dimension=Dimension.DAMAGE,
                text=f"Same type of damage: {label(mine)}.",
                citations=citations,
            )
        )
    else:
        verdict = Verdict.PARTIAL if breakdown["damage_category"] else Verdict.DIFFERENT
        differences.append(
            Statement(
                dimension=Dimension.DAMAGE,
                text=f"Different damage: {label(theirs)}, not {label(mine)}.",
                citations=citations,
            )
        )
    if severity_differs:
        differences.append(
            Statement(
                dimension=Dimension.DAMAGE,
                text=f"Severity was {label(their_severity)}, compared with {label(my_severity)} "
                "here.",
                citations=citations,
            )
        )
    row = DimensionComparison(
        dimension=Dimension.DAMAGE,
        verdict=verdict,
        new_value=f"{capitalize(label(mine))}, severity {label(my_severity)}",
        historical_value=f"{capitalize(label(theirs))}, severity {label(their_severity)}",
        citations=citations,
    )
    return row, similarities, differences


def _describe_coverage(attributes: ClaimAttributes) -> str:
    exclusions = join([label(code) for code in attributes.policy_exclusions]) or "none listed"
    return f"{capitalize(label(attributes.coverage_context))}. Exclusions: {exclusions}"


def _compare_coverage(
    new: ClaimRecord, attributes: ClaimAttributes, old: ClaimRecord, _: dict[str, float]
) -> Finding:
    theirs = old.attributes
    citations = cite(old, _POLICY)
    similarities, differences = [], []

    def difference(text: str, *, material: bool, sources: list[str] | None = None) -> None:
        differences.append(
            Statement(
                dimension=Dimension.COVERAGE,
                text=text,
                citations=sources or citations,
                material=material,
            )
        )

    applied = old.resolution.applied_exclusion if old.resolution else None
    if applied and applied not in attributes.policy_exclusions:
        difference(
            f"{old.claim_id} was decided by a {label(applied)} exclusion. That exclusion is not "
            f"listed for {new.claim_id}.",
            material=True,
        )
    elif applied:
        similarities.append(
            Statement(
                dimension=Dimension.COVERAGE,
                text=f"Both policies contain the {label(applied)} exclusion, which decided "
                f"{old.claim_id}.",
                citations=citations,
                material=True,
            )
        )

    mine_only = sorted(set(attributes.policy_exclusions) - set(theirs.policy_exclusions))
    theirs_only = sorted(set(theirs.policy_exclusions) - set(attributes.policy_exclusions))
    if mine_only:
        difference(
            f"{new.claim_id} has exclusions that {old.claim_id} did not list: "
            f"{join([label(code) for code in mine_only])}.",
            material=True,
        )
    if other := [code for code in theirs_only if code != applied]:
        difference(
            f"{old.claim_id} listed other exclusions that were not applied: "
            f"{join([label(code) for code in other])}.",
            material=False,
        )

    contexts = (attributes.coverage_context, theirs.coverage_context)
    context_known = CoverageContext.UNKNOWN not in contexts
    if context_known and contexts[0] != contexts[1]:
        difference(
            f"Coverage status differs: {label(contexts[1])} in {old.claim_id}, "
            f"{label(contexts[0])} here.",
            material=True,
        )

    uses = (attributes.vehicle_use, theirs.vehicle_use)
    if theirs.vehicle_use is VehicleUse.COMMERCIAL_DELIVERY and uses[0] != uses[1]:
        here = (
            f"Its use in {new.claim_id} has not been confirmed."
            if attributes.vehicle_use is VehicleUse.UNKNOWN
            else f"{new.claim_id} records {label(attributes.vehicle_use)} use."
        )
        difference(
            f"The vehicle in {old.claim_id} was on a paid delivery. {here}",
            material=True,
            sources=cite(old, _NOTE),
        )

    if any(statement.material for statement in differences):
        verdict = Verdict.DIFFERENT
    elif not context_known:
        verdict = Verdict.UNKNOWN
    elif differences:
        verdict = Verdict.PARTIAL
    else:
        verdict = Verdict.SIMILAR
        if not similarities:
            similarities.append(
                Statement(
                    dimension=Dimension.COVERAGE,
                    text=f"Same coverage status ({label(contexts[0])}) and the same listed "
                    "exclusions.",
                    citations=citations,
                )
            )
    row = DimensionComparison(
        dimension=Dimension.COVERAGE,
        verdict=verdict,
        new_value=_describe_coverage(attributes),
        historical_value=_describe_coverage(theirs),
        material=any(statement.material for statement in differences),
        citations=citations,
    )
    return row, similarities, differences


def _compare_liability(
    new: ClaimRecord, attributes: ClaimAttributes, old: ClaimRecord, _: dict[str, float]
) -> Finding:
    mine, theirs = attributes.liability_context, old.attributes.liability_context
    citations = cite(old, _NOTE, _LIABILITY_EVIDENCE)
    similarities, differences = [], []
    material = False
    if mine in _UNSETTLED_LIABILITY or theirs in _UNSETTLED_LIABILITY:
        verdict = Verdict.UNKNOWN
    elif mine == theirs:
        verdict = Verdict.SIMILAR
        if mine is not LiabilityContext.NOT_APPLICABLE:
            similarities.append(
                Statement(
                    dimension=Dimension.LIABILITY,
                    text=f"Same liability position: {label(mine)}.",
                    citations=citations,
                )
            )
    else:
        verdict, material = Verdict.DIFFERENT, True
        differences.append(
            Statement(
                dimension=Dimension.LIABILITY,
                text=f"Liability differs: {label(theirs)} in {old.claim_id}, {label(mine)} here.",
                citations=citations,
                material=True,
            )
        )
    finding = old.resolution.liability_finding if old.resolution else label(theirs)
    row = DimensionComparison(
        dimension=Dimension.LIABILITY,
        verdict=verdict,
        new_value=capitalize(label(mine)),
        historical_value=finding,
        material=material,
        citations=citations,
    )
    return row, similarities, differences


def _compare_evidence(
    new: ClaimRecord, attributes: ClaimAttributes, old: ClaimRecord, _: dict[str, float]
) -> Finding:
    mine, theirs = set(attributes.evidence_available), set(old.attributes.evidence_available)
    extra = sorted(theirs - mine)
    differences = []
    if not mine or not theirs:
        verdict = Verdict.UNKNOWN
    elif not extra:
        verdict = Verdict.SIMILAR
    else:
        verdict = Verdict.PARTIAL if mine & theirs else Verdict.DIFFERENT
        differences.append(
            Statement(
                dimension=Dimension.EVIDENCE,
                text=f"{old.claim_id} also had this evidence: "
                f"{join([label(item) for item in extra])}.",
                citations=cite(old, set(extra)),
            )
        )
    row = DimensionComparison(
        dimension=Dimension.EVIDENCE,
        verdict=verdict,
        new_value=capitalize(join([label(item) for item in sorted(mine)])) or "None recorded",
        historical_value=capitalize(join([label(item) for item in sorted(theirs)]))
        or "None recorded",
        citations=cite(old, {SourceType.EVIDENCE}),
    )
    return row, [], differences


def _reporting_delay(claim: ClaimRecord) -> int:
    return (claim.reported_date - claim.incident_date).days


def _describe_delay(days: int) -> str:
    if days == 0:
        return "Reported the same day"
    return f"Reported {days} day{'' if days == 1 else 's'} after the loss"


def _compare_chronology(
    new: ClaimRecord, attributes: ClaimAttributes, old: ClaimRecord, _: dict[str, float]
) -> Finding:
    mine, theirs = _reporting_delay(new), _reporting_delay(old)
    gap = abs(mine - theirs)
    differences = []
    if gap > 14:
        verdict = Verdict.DIFFERENT
        differences.append(
            Statement(
                dimension=Dimension.CHRONOLOGY,
                text=f"{old.claim_id} was reported {theirs} days after the loss, compared with "
                f"{mine} here.",
                citations=[old.claim_id],
            )
        )
    else:
        verdict = Verdict.PARTIAL if gap > 3 else Verdict.SIMILAR
    row = DimensionComparison(
        dimension=Dimension.CHRONOLOGY,
        verdict=verdict,
        new_value=_describe_delay(mine),
        historical_value=_describe_delay(theirs),
        citations=[old.claim_id],
    )
    return row, [], differences


def _describe_outcome(
    new: ClaimRecord, attributes: ClaimAttributes, old: ClaimRecord, _: dict[str, float]
) -> Finding:
    row = DimensionComparison(
        dimension=Dimension.OUTCOME,
        verdict=Verdict.CONTEXT,
        new_value="Not decided",
        historical_value=capitalize(label(old.resolution.outcome)) if old.resolution else "Unknown",
        citations=[old.claim_id],
    )
    return row, [], []


_DIMENSIONS = (
    _compare_incident,
    _compare_damage,
    _compare_coverage,
    _compare_liability,
    _compare_evidence,
    _compare_chronology,
    _describe_outcome,
)


def compare_claims(
    new: ClaimRecord, attributes: ClaimAttributes, candidate: Candidate, relevance: Relevance
) -> HistoricalMatch:
    rows, similarities, differences = [], [], []
    for compare in _DIMENSIONS:
        row, same, different = compare(new, attributes, candidate.claim, candidate.breakdown)
        rows.append(row)
        similarities += same
        differences += different
    match = HistoricalMatch(
        claim_id=candidate.claim.claim_id,
        title=candidate.claim.title,
        relevance=relevance,
        relevance_score=round(candidate.score, 3),
        score_breakdown={name: round(value, 3) for name, value in candidate.breakdown.items()},
        comparability="limited",
        dimensions=rows,
        similarities=similarities,
        differences=differences,
        evidence_references=[],
        historical_outcome=candidate.claim.resolution,
    )
    return finalize_match(match)


def finalize_match(match: HistoricalMatch) -> HistoricalMatch:
    """Set the fields that depend on the final list of statements."""
    if match.relevance is Relevance.HIGH:
        # Only rules decide the label. A document could talk the model into a difference.
        blocking = any(
            item.origin == "rule"
            and item.material
            and item.dimension in (Dimension.COVERAGE, Dimension.LIABILITY)
            for item in match.differences
        )
        match.comparability = "near_match" if blocking else "comparable"
    cited = {ref for item in match.similarities + match.differences for ref in item.citations}
    cited |= {ref for row in match.dimensions for ref in row.citations}
    match.evidence_references = sorted(cited - {match.claim_id})
    return match


class ExtraStatement(BaseModel):
    dimension: Dimension
    text: str
    citations: list[str]
    material: bool


class ExtraFindings(BaseModel):
    similarities: list[ExtraStatement]
    differences: list[ExtraStatement]


def render_for_prompt(claim: ClaimRecord) -> str:
    def safe(text: str) -> str:
        return as_data(mask_sensitive(text, claim.claimant_name))

    parts = [
        f'<claim id="{claim.claim_id}">',
        safe(without_instructions(f"{claim.description}\n{claim.damage_description}")),
    ]
    for source in claim.sources:
        if has_instructions(f"{source.title}\n{source.content}"):
            parts.append(f'<source id="{source.ref}">{WITHHELD}</source>')
        else:
            title = safe(source.title).replace('"', "'")
            parts.append(
                f'<source id="{source.ref}" title="{title}">{safe(source.content)}</source>'
            )
    parts.append("</claim>")
    return "\n".join(parts)


def add_llm_findings(
    new: ClaimRecord, old: ClaimRecord, match: HistoricalMatch, llm: LLMClient, usage: LLMUsage
) -> None:
    """Add details the rules missed. The evidence validator checks them afterwards."""
    known = [item.text for item in match.similarities + match.differences]
    prompt = "\n".join(
        [
            f"Compare new claim {new.claim_id} with historical claim {old.claim_id}.",
            "List at most three further similarities and three further differences.",
            "Every item must cite at least one source ID that states it.",
            "Mark a difference as material only if it could change the investigation.",
            "Do not repeat these points:",
            *(f"- {text}" for text in known),
            "New claim:",
            render_for_prompt(new),
            "Historical claim:",
            render_for_prompt(old),
        ]
    )
    found = llm.generate("compare_claims", prompt, ExtraFindings, usage)
    for target, extras in (
        (match.similarities, found.similarities),
        (match.differences, found.differences),
    ):
        target += [Statement(**item.model_dump(), origin="llm") for item in extras[:3]]
