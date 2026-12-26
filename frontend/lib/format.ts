import type { Comparability, RetrievalStatus, ReviewDecision, Verdict } from "@/types/api";

const LABELS: Record<string, string> = {
  front_end_damage: "Front-end damage",
  rear_end_damage: "Rear-end damage",
  side_impact_damage: "Side-impact damage",
  rear_end_collision: "Rear-end collision",
  lane_change_collision: "Lane-change collision",
  insured_at_fault: "Insured at fault",
  third_party_at_fault: "Third party at fault",
  racing: "Racing or speed contests",
  commercial_delivery_use: "Paid delivery use",
  commercial_delivery: "Paid delivery",
  paid_with_subrogation: "Paid, costs recovered",
  paid_partial: "Partly paid",
  unknown: "Not known",
};

/** Readable wording for a stored code such as "vehicle_collision". */
export function label(code: string): string {
  const text = LABELS[code] ?? code.replaceAll("_", " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

const dateFormat = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "short",
  year: "numeric",
  timeZone: "UTC",
});

const timeFormat = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "short",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  timeZone: "UTC",
});

export const formatDate = (value: string) => dateFormat.format(new Date(value));
export const formatTime = (value: string) => `${timeFormat.format(new Date(value))} UTC`;

export const formatMoney = (value: number) =>
  new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    // Whole dollars, unless there are cents to show.
    minimumFractionDigits: Number.isInteger(value) ? 0 : 2,
  }).format(value);

export const formatCount = (value: number) => new Intl.NumberFormat("en-US").format(value);

export const formatDuration = (ms: number) =>
  ms < 1000 ? `${Math.round(ms)} ms` : `${(ms / 1000).toFixed(1)} s`;

export const plural = (total: number, noun: string) =>
  `${formatCount(total)} ${noun}${total === 1 ? "" : "s"}`;

/** Codes that are offered in forms. Keep in step with backend/app/schemas/claims.py. */
export const OPTIONS = {
  line_of_business: ["auto", "property", "marine"],
  region: ["west", "central", "east"],
  coverage_context: ["unknown", "active_policy", "lapsed_policy", "coverage_in_question"],
  liability_context: [
    "unknown",
    "under_investigation",
    "insured_at_fault",
    "third_party_at_fault",
    "shared_fault",
    "not_applicable",
  ],
  vehicle_use: ["unknown", "personal", "commercial_delivery", "not_applicable"],
  loss_type: [
    "unknown",
    "vehicle_collision",
    "vehicle_theft",
    "vandalism",
    "weather_damage",
    "water_damage",
    "fire_damage",
    "watercraft_damage",
    "other",
  ],
  damage_category: [
    "unknown",
    "front_end_damage",
    "rear_end_damage",
    "side_impact_damage",
    "hail_damage",
    "water_intrusion",
    "fire_smoke_damage",
    "hull_damage",
    "other",
  ],
  incident_context: [
    "unknown",
    "intersection_collision",
    "rear_end_collision",
    "lane_change_collision",
    "parked_vehicle",
    "storm_event",
    "plumbing_failure",
    "kitchen_fire",
    "mooring_failure",
    "other",
  ],
  severity: ["unknown", "minor", "moderate", "severe"],
  outcome: ["paid", "paid_partial", "paid_with_subrogation", "denied", "withdrawn"],
};

/** Investigation steps that later claims can learn from. Keep in step with the planner. */
export const STEP_LABELS: Record<string, string> = {
  obtain_traffic_camera_footage: "Traffic camera footage",
  obtain_dashcam_footage: "Dashcam footage",
  interview_independent_witness: "Independent witness",
  verify_vehicle_use: "Checking how the vehicle was used",
  review_policy_exclusions: "Reading the policy exclusions",
  reconcile_witness_statements: "Comparing witness statements",
  inspect_for_prior_damage: "Looking for older damage",
  obtain_contractor_cause_report: "Contractor's report",
  obtain_fire_service_report: "Fire service report",
  obtain_weather_records: "Weather records",
};

export const STATUS_LABELS: Record<RetrievalStatus, string> = {
  matches_found: "Matches found",
  weak_matches: "Weak matches only",
  no_match: "No match",
};

export const REVIEW_LABELS: Record<ReviewDecision, string> = {
  accepted: "Analysis accepted",
  needs_more_information: "Needs more information",
  rejected: "Analysis rejected",
};

export const COMPARABILITY_LABELS: Record<Comparability, string> = {
  comparable: "Comparable",
  near_match: "Near match",
  limited: "Loosely related",
};

export const VERDICT_LABELS: Record<Verdict, string> = {
  similar: "Similar",
  partial: "Partly similar",
  different: "Different",
  unknown: "Not known yet",
  context: "History only",
};
