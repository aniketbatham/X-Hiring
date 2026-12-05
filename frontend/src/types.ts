export interface HealthResponse {
  status: "ok";
  service: string;
  ai_enabled: boolean;
}

export interface SkillContribution {
  skill: string;
  matched: boolean;
  weight: number;
  contribution: number;
}

export interface MatchResponse {
  score: number | null;
  status: "matched" | "insufficient_information";
  mode: "standard" | "weighted";
  matched_skills: string[];
  missing_skills: string[];
  required_skills: string[];
  candidate_skills: string[];
  contributions: SkillContribution[];
  explanation: string;
}

export interface MatchRequestPayload {
  resume_text: string;
  job_description: string;
  weights?: Record<string, number>;
}

export type ApplicationStatus =
  | "Saved"
  | "Applied"
  | "Interviewing"
  | "Offer"
  | "Rejected";

export const APPLICATION_STATUSES: ApplicationStatus[] = [
  "Saved",
  "Applied",
  "Interviewing",
  "Offer",
  "Rejected",
];

export interface ApplicationItem {
  id: number;
  company: string;
  role: string;
  status: ApplicationStatus;
  match_score: number | null;
  notes: string;
  created_at: string;
  updated_at: string;
}

export interface ApplicationAnalytics {
  total: number;
  by_status: Record<string, number>;
}

export interface ApplicationListResponse {
  items: ApplicationItem[];
  analytics: ApplicationAnalytics;
}

export interface ApplicationCreatePayload {
  company: string;
  role: string;
  status?: ApplicationStatus;
  match_score?: number | null;
  notes?: string;
}

export interface ApplicationUpdatePayload {
  company?: string;
  role?: string;
  status?: ApplicationStatus;
  match_score?: number | null;
  notes?: string;
}

export interface PdfExtractResponse {
  filename: string;
  page_count: number;
  char_count: number;
  extracted_text: string;
}

export interface RoadmapStep {
  phase: string;
  focus: string;
  actions: string[];
}

export interface CareerAdvicePayload {
  objective: string;
  score: number | null;
  matched_skills: string[];
  missing_skills: string[];
  candidate_context?: string;
}

export interface CareerAdviceResponse {
  mode: "gemini" | "offline_fallback";
  model: string | null;
  summary: string;
  recommendations: string[];
  priorities: string[];
  roadmap: RoadmapStep[];
  disclaimer: string;
}

export interface OpportunityItem {
  id: string;
  is_demo: true;
  company: string;
  role: string;
  requirements: string[];
  weights: Record<string, number>;
  experience_level: string;
  location: string;
  description: string;
}

export interface OpportunityRankPayload {
  resume_text: string;
  mode: "standard" | "weighted";
  location?: string;
  experience_level?: string;
  search?: string;
  min_score?: number;
}

export interface RankedOpportunity {
  opportunity: OpportunityItem;
  match: MatchResponse;
}

export interface OpportunityRankResponse {
  mode: "standard" | "weighted";
  total: number;
  items: RankedOpportunity[];
}
