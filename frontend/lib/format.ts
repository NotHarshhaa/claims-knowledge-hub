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
    maximumFractionDigits: 0,
  }).format(value);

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
