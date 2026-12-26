"""Claim vocabulary and data shapes shared by the API and the workflow."""

import re
from datetime import date, datetime, timedelta
from enum import StrEnum
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)


class LineOfBusiness(StrEnum):
    AUTO = "auto"
    PROPERTY = "property"
    MARINE = "marine"


class Region(StrEnum):
    WEST = "west"
    CENTRAL = "central"
    EAST = "east"


class Sensitivity(StrEnum):
    STANDARD = "standard"
    RESTRICTED = "restricted"


class LossType(StrEnum):
    VEHICLE_COLLISION = "vehicle_collision"
    VEHICLE_THEFT = "vehicle_theft"
    VANDALISM = "vandalism"
    WEATHER_DAMAGE = "weather_damage"
    WATER_DAMAGE = "water_damage"
    FIRE_DAMAGE = "fire_damage"
    WATERCRAFT_DAMAGE = "watercraft_damage"
    OTHER = "other"
    UNKNOWN = "unknown"


class DamageCategory(StrEnum):
    FRONT_END = "front_end_damage"
    REAR_END = "rear_end_damage"
    SIDE_IMPACT = "side_impact_damage"
    HAIL = "hail_damage"
    WATER_INTRUSION = "water_intrusion"
    FIRE_SMOKE = "fire_smoke_damage"
    HULL = "hull_damage"
    OTHER = "other"
    UNKNOWN = "unknown"


class IncidentContext(StrEnum):
    INTERSECTION = "intersection_collision"
    REAR_END = "rear_end_collision"
    LANE_CHANGE = "lane_change_collision"
    PARKED = "parked_vehicle"
    STORM = "storm_event"
    PLUMBING = "plumbing_failure"
    KITCHEN_FIRE = "kitchen_fire"
    MOORING = "mooring_failure"
    OTHER = "other"
    UNKNOWN = "unknown"


class Severity(StrEnum):
    MINOR = "minor"
    MODERATE = "moderate"
    SEVERE = "severe"
    UNKNOWN = "unknown"


class CoverageContext(StrEnum):
    ACTIVE = "active_policy"
    LAPSED = "lapsed_policy"
    IN_QUESTION = "coverage_in_question"
    UNKNOWN = "unknown"


class LiabilityContext(StrEnum):
    UNDER_INVESTIGATION = "under_investigation"
    INSURED = "insured_at_fault"
    THIRD_PARTY = "third_party_at_fault"
    SHARED = "shared_fault"
    NOT_APPLICABLE = "not_applicable"
    UNKNOWN = "unknown"


class VehicleUse(StrEnum):
    PERSONAL = "personal"
    COMMERCIAL_DELIVERY = "commercial_delivery"
    NOT_APPLICABLE = "not_applicable"
    UNKNOWN = "unknown"


class EvidenceType(StrEnum):
    VEHICLE_PHOTOGRAPHS = "vehicle_photographs"
    PROPERTY_PHOTOGRAPHS = "property_photographs"
    INCIDENT_REPORT = "incident_report"
    WITNESS_STATEMENT = "witness_statement"
    TRAFFIC_CAMERA_FOOTAGE = "traffic_camera_footage"
    DASHCAM_FOOTAGE = "dashcam_footage"
    TELEMATICS_DATA = "telematics_data"
    REPAIR_ESTIMATE = "repair_estimate"
    CONTRACTOR_REPORT = "contractor_report"
    FIRE_REPORT = "fire_report"
    WEATHER_REPORT = "weather_report"
    POLICY_DOCUMENT = "policy_document"
    OTHER = "other"


class SourceType(StrEnum):
    INVESTIGATION_NOTE = "investigation_note"
    POLICY_DOCUMENT = "policy_document"
    EVIDENCE = "evidence"


def exclusion_code(text: str) -> str:
    return "_".join(re.findall(r"[a-z0-9]+", text.lower()))[:64]


def not_in_future(value: date | None) -> date | None:
    # A day of slack, because the user can be in a timezone that is ahead of the server.
    if value and value > date.today() + timedelta(days=1):
        raise ValueError("The date cannot be in the future.")
    return value


class ClaimAttributes(BaseModel):
    """The structured form of a claim used for matching."""

    loss_type: LossType = LossType.UNKNOWN
    damage_category: DamageCategory = DamageCategory.UNKNOWN
    incident_context: IncidentContext = IncidentContext.UNKNOWN
    severity: Severity = Severity.UNKNOWN
    coverage_context: CoverageContext = CoverageContext.UNKNOWN
    liability_context: LiabilityContext = LiabilityContext.UNKNOWN
    vehicle_use: VehicleUse = VehicleUse.UNKNOWN
    policy_exclusions: list[str] = Field(default_factory=list, max_length=30)
    evidence_available: list[EvidenceType] = Field(default_factory=list)

    @field_validator("policy_exclusions")
    @classmethod
    def normalize_exclusions(cls, values: list[str]) -> list[str]:
        """Store exclusions as codes, so "Racing use" and "racing_use" compare as equal."""
        return sorted({code for value in values if (code := exclusion_code(value))})


class SourceRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ref: str
    source_type: SourceType
    evidence_type: EvidenceType | None = None
    title: str
    dated: date | None = None
    content: str = ""
    facts: dict[str, str] = Field(default_factory=dict)


class InvestigationStep(BaseModel):
    code: str
    finding: str
    source_ref: str


class Resolution(BaseModel):
    outcome: str
    summary: str
    liability_finding: str
    applied_exclusion: str | None = None
    settlement_amount: float | None = None
    resolved_date: date


Text255 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20_000)]


class ClaimBase(BaseModel):
    title: Text255
    line_of_business: LineOfBusiness
    region: Region
    sensitivity: Sensitivity = Sensitivity.STANDARD
    claimant_name: Text255
    policy_number: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)
    ]
    asset: Text255
    location: Text255
    incident_date: date
    reported_date: date
    description: LongText
    damage_description: LongText
    attributes: ClaimAttributes = Field(default_factory=ClaimAttributes)


class ClaimCreate(ClaimBase):
    @model_validator(mode="after")
    def check_dates(self) -> "ClaimCreate":
        if self.reported_date < self.incident_date:
            raise ValueError("The reported date cannot be before the date of loss.")
        return self


class ClaimEdit(ClaimCreate):
    version: int = Field(description="The version that was edited, to notice other changes")


class NoteCreate(BaseModel):
    title: Text255
    content: LongText
    dated: date | None = None

    @field_validator("dated")
    @classmethod
    def check_dated(cls, value: date | None) -> date | None:
        return not_in_future(value)


class Outcome(StrEnum):
    PAID = "paid"
    PAID_PARTIAL = "paid_partial"
    PAID_WITH_SUBROGATION = "paid_with_subrogation"
    DENIED = "denied"
    WITHDRAWN = "withdrawn"


class SettledLiability(StrEnum):
    INSURED = "insured_at_fault"
    THIRD_PARTY = "third_party_at_fault"
    SHARED = "shared_fault"
    NOT_APPLICABLE = "not_applicable"


class StepRecord(InvestigationStep):
    finding: LongText


class ResolutionCreate(BaseModel):
    """The decision that authorized staff made, recorded so later claims can learn from it."""

    outcome: Outcome
    summary: LongText
    liability_context: SettledLiability
    liability_finding: Text255
    applied_exclusion: str | None = None
    settlement_amount: Annotated[float, Field(ge=0, le=1e12)] | None = None
    resolved_date: date
    investigation_steps: list[StepRecord] = Field(default_factory=list, max_length=10)

    @field_validator("resolved_date")
    @classmethod
    def check_resolved_date(cls, value: date) -> date:
        return not_in_future(value)

    @field_validator("applied_exclusion")
    @classmethod
    def normalize_exclusion(cls, value: str | None) -> str | None:
        return exclusion_code(value or "") or None


class ReopenCreate(BaseModel):
    reason: LongText


class ClaimRecord(ClaimBase):
    """A claim with everything the workflow needs, independent of the database."""

    model_config = ConfigDict(from_attributes=True)

    claim_id: str
    resolution: Resolution | None = None
    investigation_steps: list[InvestigationStep] = Field(default_factory=list)
    sources: list[SourceRecord] = Field(default_factory=list)

    @property
    def citations(self) -> set[str]:
        """Every ID that may be cited for this claim, including the claim itself."""
        return {self.claim_id, *(source.ref for source in self.sources)}


class SourceSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ref: str
    source_type: SourceType
    evidence_type: EvidenceType | None
    title: str
    dated: date | None
    added_by: str | None = None
    added_at: datetime | None = None
    withdrawn_by: str | None = None
    withdrawn_at: datetime | None = None


class ClaimSummary(BaseModel):
    claim_id: str
    kind: str
    title: str
    line_of_business: LineOfBusiness
    region: Region
    sensitivity: Sensitivity
    location: str
    incident_date: date
    reported_date: date
    is_synthetic: bool
    outcome: str | None = None
    latest_analysis_id: str | None = None
    latest_analysis_status: str | None = None
    latest_analysis_is_outdated: bool = False
    latest_review_decision: str | None = None


class ClaimPage(BaseModel):
    items: list[ClaimSummary]
    total: int


class ImportProblem(BaseModel):
    claim: str
    message: str


class ImportReport(BaseModel):
    """Nothing is saved when there are problems, or when it was only a check."""

    saved: bool
    added: list[str]
    skipped: list[str] = Field(description="Claims that are already in the database")
    problems: list[ImportProblem]


class ClaimDetail(ClaimSummary):
    version: int
    claimant_name: str
    policy_number: str
    asset: str
    description: str
    damage_description: str
    attributes: ClaimAttributes
    resolution: Resolution | None
    sources: list[SourceSummary]


class SourceDetail(SourceSummary):
    claim_id: str
    claim_title: str
    content: str
    has_file: bool
    can_withdraw: bool
