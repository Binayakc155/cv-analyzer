import { apiRequest } from "@/lib/api/client";

export type ExperimentalFeatureState = {
  status?: string;
  review_required?: boolean;
  automatic_rejection?: boolean;
  production_qualified?: boolean;
  independent_evaluation_completed?: boolean;
};

export type ExperimentalScreening = ExperimentalFeatureState & {
  candidate_id: string;
  job_id: string;
  experimental_score: number | null;
  ranking_score: number | null;
  score_scale: string;
  features: Record<string, number | null>;
  feature_names: string[];
  available_features: string[];
  missing_features: string[];
  model_input_policy?: string;
  retrieval?: Record<string, unknown>;
  model_provenance?: Record<string, unknown>;
  timing?: Record<string, number>;
  warnings?: string[];
  fallbacks?: Array<{ component?: string; error?: string }>;
};

export type ExperimentalRankingCandidate = ExperimentalScreening & {
  retrieval_rank: number | null;
  experimental_rank: number | null;
};

export type ExperimentalRanking = ExperimentalFeatureState & {
  job_id: string;
  candidates: ExperimentalRankingCandidate[];
  top_k: number;
  retrieval?: Record<string, unknown>;
  limitations?: string[];
  model_provenance?: Record<string, unknown>;
};

export type IntegrityEvidence = {
  claim_id?: string;
  text?: string;
  start?: number;
  end?: number;
  section?: string;
};

export type IntegrityFinding = {
  outcome?: string;
  category?: string;
  explanation?: string;
  method?: string;
  rule_version?: string;
  uncertainty?: string;
  claim_ids?: string[];
  evidence?: IntegrityEvidence[];
  alternatives?: string[];
  abstention_reason?: string | null;
  weak_signal?: boolean;
};

export type IntegrityClaim = {
  claim_id?: string;
  text?: string;
  subject?: string;
  predicate?: string;
  object_value?: string | null;
  section?: string;
  start?: number;
  end?: number;
  uncertainty?: string;
};

export type ExperimentalIntegrity = ExperimentalFeatureState & {
  assessment?: Record<string, unknown>;
  claims?: IntegrityClaim[];
  temporal_findings?: IntegrityFinding[];
  numerical_findings?: IntegrityFinding[];
  semantic_findings?: IntegrityFinding[];
  cross_section_findings?: IntegrityFinding[];
  knowledge_findings?: IntegrityFinding[];
  anomaly_signals?: IntegrityFinding[];
  semantic_nli_findings?: IntegrityFinding[];
  structured_reasoning_findings?: IntegrityFinding[];
  semantic_nli_pairs?: Array<Record<string, unknown>>;
  retrieval_provenance?: Record<string, unknown>;
  model_provenance?: Record<string, unknown>;
  inference_seconds?: number | null;
  timing?: Record<string, number>;
  warnings?: string[];
  fraud_verdict?: null;
  screening_separation?: Record<string, unknown>;
};

export const previewExperimentalScreening = (resumeId: string, jobId: string) => apiRequest<ExperimentalScreening>("/api/v1/experimental/core-ai/screening/preview", {
  method: "POST",
  body: JSON.stringify({ resume_id: resumeId, job_id: jobId }),
  headers: { "Content-Type": "application/json" },
});

export const previewExperimentalIntegrity = (resumeId: string, applicationId?: string) => apiRequest<ExperimentalIntegrity>("/api/v1/experimental/core-ai/integrity/preview", {
  method: "POST",
  body: JSON.stringify({ resume_id: resumeId, ...(applicationId ? { application_id: applicationId } : {}) }),
  headers: { "Content-Type": "application/json" },
});

export const runExperimentalRanking = (jobId: string, topK = 50) => apiRequest<ExperimentalRanking>(`/api/v1/experimental/core-ai/ranking/${jobId}`, {
  method: "POST",
  body: JSON.stringify({ top_k: topK }),
  headers: { "Content-Type": "application/json" },
});
