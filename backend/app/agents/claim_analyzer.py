"""Turns a claim's free text into structured attributes."""

import re
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel

from app.schemas.claims import (
    ClaimAttributes,
    ClaimRecord,
    DamageCategory,
    EvidenceType,
    IncidentContext,
    LossType,
    Severity,
    SourceType,
    VehicleUse,
)
from app.services.llm import LLMClient, LLMError, LLMUsage
from app.services.masking import mask_sensitive
from app.services.untrusted import as_data, without_instructions

Origin = Literal["provided", "extracted", "unknown"]

# The first matching pattern wins, so specific patterns come before general ones.
# Patterns match whole words, so "hood" does not match "neighborhood".
_RULES: dict[str, list[tuple[str, StrEnum]]] = {
    "loss_type": [
        (r"(sail)?boat|yacht|vessel|marina", LossType.WATERCRAFT_DAMAGE),
        (r"stolen|theft", LossType.VEHICLE_THEFT),
        (r"vandal\w*|graffiti|keyed", LossType.VANDALISM),
        (r"fire|burned|smoke", LossType.FIRE_DAMAGE),
        (r"hail|windstorm|tornado|storm", LossType.WEATHER_DAMAGE),
        (r"pipe\b.*\bburst|(burst|leak\w*|flooded)\b.*\b(pipe|sink|floor)", LossType.WATER_DAMAGE),
        (
            r"collid\w*|collision|rear-ended|struck|side-?swip\w*|ran into",
            LossType.VEHICLE_COLLISION,
        ),
    ],
    "damage_category": [
        (r"hull", DamageCategory.HULL),
        (r"hail", DamageCategory.HAIL),
        (r"smoke|burned|charred", DamageCategory.FIRE_SMOKE),
        (r"water damage|flooded|soaked", DamageCategory.WATER_INTRUSION),
        (r"rear bumper|tailgate|trunk|tail lamps?", DamageCategory.REAR_END),
        (r"front bumper|hood|radiator|head(lamp|light)s?", DamageCategory.FRONT_END),
        (r"doors?|side panel|quarter panel|side mirror", DamageCategory.SIDE_IMPACT),
    ],
    "incident_context": [
        (r"moored|mooring|dock|slip", IncidentContext.MOORING),
        (r"stovetop|stove|cooking|kitchen fire", IncidentContext.KITCHEN_FIRE),
        (r"pipe|plumbing|water heater", IncidentContext.PLUMBING),
        (r"hail|storm", IncidentContext.STORM),
        (r"intersection|crossroads|traffic (light|signal)s?", IncidentContext.INTERSECTION),
        (r"rear-ended|from behind|hit the rear", IncidentContext.REAR_END),
        (r"chang\w+ lanes?|lane change|merg(ed|ing)", IncidentContext.LANE_CHANGE),
        (r"parked", IncidentContext.PARKED),
    ],
    "severity": [
        (r"totaled|total loss|destroyed|breach|holed", Severity.SEVERE),
        (r"towed|not drivable|undrivable", Severity.MODERATE),
        (r"minor|scratch\w*|small dents?", Severity.MINOR),
    ],
    "vehicle_use": [
        (r"delivering|delivery (shift|driver|app)|courier", VehicleUse.COMMERCIAL_DELIVERY),
        (r"personal (trip|use|errand)|commut\w+", VehicleUse.PERSONAL),
    ],
}


class ExtractedAttributes(BaseModel):
    """What the model may read from the text. Coverage and liability are not included."""

    loss_type: LossType
    damage_category: DamageCategory
    incident_context: IncidentContext
    severity: Severity
    vehicle_use: VehicleUse


@dataclass
class ClaimAnalysis:
    attributes: ClaimAttributes
    origins: dict[str, Origin]
    warnings: list[str] = field(default_factory=list)


def extract_with_rules(text: str) -> dict[str, StrEnum]:
    found = {}
    for name, rules in _RULES.items():
        for pattern, value in rules:
            if re.search(rf"\b(?:{pattern})\b", text, flags=re.IGNORECASE):
                found[name] = value
                break
    return found


def _extract_with_llm(claim: ClaimRecord, llm: LLMClient, usage: LLMUsage) -> dict[str, StrEnum]:
    text = mask_sensitive(
        without_instructions(f"{claim.title}\n{claim.description}\n{claim.damage_description}"),
        claim.claimant_name,
    )
    prompt = (
        "Classify this insurance claim. Use 'unknown' for anything the text does not state.\n"
        f"<claim>{as_data(text)}</claim>"
    )
    answer = llm.generate("extract_attributes", prompt, ExtractedAttributes, usage)
    return {name: value for name, value in answer if value != "unknown"}


def analyze_claim(claim: ClaimRecord, llm: LLMClient | None, usage: LLMUsage) -> ClaimAnalysis:
    """Fill in missing attributes. Values the user provided are never overwritten."""
    warnings: list[str] = []
    extracted = extract_with_rules(f"{claim.title}. {claim.description} {claim.damage_description}")
    if llm is not None:
        try:
            extracted |= _extract_with_llm(claim, llm, usage)
        except LLMError as error:
            warnings.append(f"Claim details were read with keyword rules only. {error}")

    attributes = claim.attributes.model_copy(deep=True)
    origins: dict[str, Origin] = {}
    for name in (
        "loss_type",
        "damage_category",
        "incident_context",
        "severity",
        "vehicle_use",
        "coverage_context",
        "liability_context",
    ):
        if getattr(attributes, name) != "unknown":
            origins[name] = "provided"
        elif name in extracted:
            setattr(attributes, name, extracted[name])
            origins[name] = "extracted"
        else:
            origins[name] = "unknown"

    attached = {
        source.evidence_type
        if source.source_type is SourceType.EVIDENCE
        else EvidenceType.POLICY_DOCUMENT
        for source in claim.sources
        if source.source_type is not SourceType.INVESTIGATION_NOTE
    }
    attributes.evidence_available = sorted(
        {*attributes.evidence_available, *(item for item in attached if item)}
    )
    return ClaimAnalysis(attributes, origins, warnings)
