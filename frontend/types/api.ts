/** Shapes returned by the API. Keep in step with backend/app/schemas. */

export type Role = "adjuster" | "supervisor" | "admin";

export interface UserProfile {
  email: string;
  full_name: string;
  role: Role;
  regions: string[];
  must_change_password: boolean;
}

export interface UserDetail extends UserProfile {
  is_active: boolean;
}

export interface Token {
  access_token: string;
  expires_in: number;
}

export interface NewPassword {
  user: UserDetail;
  temporary_password: string;
}

export interface Page<T> {
  items: T[];
  total: number;
}

export interface ImportReport {
  saved: boolean;
  added: string[];
  skipped: string[];
  problems: { claim: string; message: string }[];
}

export interface Insights {
  days: number;
  open_claims: number;
  resolved_claims: number;
  not_analyzed: number;
  awaiting_review: number;
  out_of_date: number;
  analyses: number;
  by_status: Partial<Record<RetrievalStatus, number>>;
  by_review: Partial<Record<ReviewDecision | "not_reviewed", number>>;
  per_day: { day: string; analyses: number }[];
  median_ms: number | null;
  slowest_ms: number | null;
  steps: { step: string; average_ms: number }[];
  llm_calls: number;
  input_tokens: number;
  output_tokens: number;
  estimated_cost_usd: number;
  statements_checked: number;
  statements_removed: number;
}

export type RetrievalStatus = "matches_found" | "weak_matches" | "no_match";
export type ReviewDecision = "accepted" | "needs_more_information" | "rejected";

export interface ClaimSummary {
  claim_id: string;
  kind: "new" | "historical";
  title: string;
  line_of_business: string;
  region: string;
  sensitivity: "standard" | "restricted";
  location: string;
  incident_date: string;
  reported_date: string;
  is_synthetic: boolean;
  outcome: string | null;
  latest_analysis_id: string | null;
  latest_analysis_status: RetrievalStatus | null;
  latest_analysis_is_outdated: boolean;
  latest_review_decision: ReviewDecision | null;
}

export interface ClaimAttributes {
  loss_type: string;
  damage_category: string;
  incident_context: string;
  severity: string;
  coverage_context: string;
  liability_context: string;
  vehicle_use: string;
  policy_exclusions: string[];
  evidence_available: string[];
}

export interface Resolution {
  outcome: string;
  summary: string;
  liability_finding: string;
  applied_exclusion: string | null;
  settlement_amount: number | null;
  resolved_date: string;
}

export interface SourceSummary {
  ref: string;
  source_type: "investigation_note" | "policy_document" | "evidence";
  evidence_type: string | null;
  title: string;
  dated: string | null;
  added_by: string | null;
  added_at: string | null;
  withdrawn_by: string | null;
  withdrawn_at: string | null;
}

export interface SourceDetail extends SourceSummary {
  claim_id: string;
  claim_title: string;
  content: string;
  has_file: boolean;
  can_withdraw: boolean;
}

export interface ClaimDetail extends ClaimSummary {
  version: number;
  claimant_name: string;
  policy_number: string;
  asset: string;
  description: string;
  damage_description: string;
  attributes: ClaimAttributes;
  resolution: Resolution | null;
  sources: SourceSummary[];
}

export type Verdict = "similar" | "partial" | "different" | "unknown" | "context";
export type Comparability = "comparable" | "near_match" | "limited";

export interface Statement {
  dimension: string;
  text: string;
  citations: string[];
  material: boolean;
  origin: "rule" | "llm";
}

export interface DimensionComparison {
  dimension: string;
  verdict: Verdict;
  new_value: string;
  historical_value: string;
  material: boolean;
  citations: string[];
}

export interface HistoricalMatch {
  claim_id: string;
  title: string;
  relevance: "high" | "low" | "none";
  relevance_score: number;
  score_breakdown: Record<string, number>;
  comparability: Comparability;
  dimensions: DimensionComparison[];
  similarities: Statement[];
  differences: Statement[];
  evidence_references: string[];
  investigation_considerations: string[];
  historical_outcome: Resolution | null;
}

export interface Recommendation {
  code: string;
  action: string;
  rationale: string;
  basis: "historical_evidence" | "information_gap" | "contradiction" | "llm";
  priority: "high" | "normal";
  citations: string[];
}

export interface Contradiction {
  claim_id: string;
  fact: string;
  description: string;
  values: Record<string, string[]>;
}

export interface AnalysisResult {
  claim_id: string;
  retrieval_status: RetrievalStatus;
  summary: string;
  attributes: ClaimAttributes;
  attribute_origins: Record<string, "provided" | "extracted" | "unknown">;
  historical_matches: HistoricalMatch[];
  excluded_candidates: {
    claim_id: string;
    title: string;
    relevance_score: number;
    reason: string;
  }[];
  contradictions: Contradiction[];
  information_gaps: { claim_id: string; item: string; description: string }[];
  recommendations: Recommendation[];
  uncertainties: string[];
  warnings: string[];
  review_reasons: string[];
  human_review_required: true;
}

export interface AnalysisSummary {
  id: string;
  created_by: string;
  created_at: string;
  retrieval_status: RetrievalStatus;
  review_decision: ReviewDecision | null;
  reviewed_by: string | null;
}

export interface AnalysisDetail {
  id: string;
  claim_id: string;
  created_by: string;
  created_at: string;
  is_outdated: boolean;
  result: AnalysisResult;
  metrics: {
    provider: string;
    latency_ms: number;
    llm_calls: number;
    input_tokens: number;
    output_tokens: number;
    estimated_cost_usd: number;
    statements_checked: number;
    statements_removed: number;
  };
  review_decision: ReviewDecision | null;
  review_notes: string | null;
  reviewed_by: string | null;
  reviewed_at: string | null;
}

export interface AuditEntry {
  id: number;
  at: string;
  actor: string;
  action: string;
  resource: string;
  allowed: boolean;
  details: Record<string, unknown>;
}
