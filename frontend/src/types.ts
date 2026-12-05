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

export interface MissionCreatePayload {
  profile_text: string;
  objective: string;
  preferences?: {
    location?: string;
    experience_level?: string;
    mode?: "standard" | "weighted";
  };
}

export interface MissionActivityEvent {
  step: number;
  role: string;
  tool_name: string;
  status: "ok" | "denied" | "error" | "skipped";
  summary: string;
  duration_ms: number;
}

export interface PendingMissionAction {
  action_id: string;
  mission_id: string;
  tool_name: "save_application";
  company: string;
  role: string;
  match_score: number | null;
  notes: string;
  status: "pending" | "approved" | "rejected";
  application_id: number | null;
}

export interface MissionLimits {
  max_model_calls: number;
  used_model_calls: number;
  max_tool_calls: number;
  used_tool_calls: number;
  per_tool_cap: number;
  per_call_timeout_seconds: number;
  overall_deadline_seconds: number;
  elapsed_seconds: number;
}

export interface MissionResponse {
  mission_id: string;
  objective: string;
  execution_mode: "gemini_assisted" | "offline_deterministic";
  model: string | null;
  profile: {
    recognized_skills: string[];
    skill_count: number;
  };
  ranked_opportunities: RankedOpportunity[];
  skill_gaps: string[];
  roadmap: RoadmapStep[];
  critic_findings: string[];
  activity: MissionActivityEvent[];
  pending_actions: PendingMissionAction[];
  limits: MissionLimits;
}

export interface MissionActionResolutionResponse {
  action: PendingMissionAction;
  already_processed: boolean;
  application: ApplicationItem | null;
}

export type EvidenceLabel =
  | "practical_experience"
  | "mention_only"
  | "negated"
  | "ambiguous";

export interface SkillEvidenceItem {
  skill: string;
  label: EvidenceLabel;
  excerpt: string;
  supported: boolean;
}

export interface EvaluationMethodMetrics {
  method: "keyword_baseline" | "context_aware";
  tp: number;
  fp: number;
  fn: number;
  precision: number;
  recall: number;
  f1: number;
}

export interface EvaluationExampleResult {
  example_id: string;
  split: "development" | "held_out";
  category: string;
  text: string;
  expected_skills: string[];
  baseline_predicted: string[];
  context_predicted: string[];
  baseline_fp: string[];
  baseline_fn: string[];
  context_fp: string[];
  context_fn: string[];
  evidence: SkillEvidenceItem[];
  context_is_exact_match: boolean;
}

export interface EvaluationSplitSummary {
  split: "overall" | "development" | "held_out";
  example_count: number;
  baseline: EvaluationMethodMetrics;
  context_aware: EvaluationMethodMetrics;
}

export interface EvaluationResponse {
  dataset_version: string;
  total_examples: number;
  development_count: number;
  held_out_count: number;
  splits: EvaluationSplitSummary[];
  examples: EvaluationExampleResult[];
  failure_cases: EvaluationExampleResult[];
  limitations: string[];
  proficiency_note: string;
}

export type AutomationMode = "full_autopilot" | "review_first";

export interface QualificationProfilePayload {
  full_name: string;
  degree: string;
  graduation_year: string;
  skills_input: string;
  projects_summary: string;
  target_roles: string;
  preferred_location: string;
  preferred_experience_level?: string;
  priority_companies?: string;
  min_match_score: number;
  automation_mode?: AutomationMode;
}

export interface QualificationProfileResponse {
  full_name: string;
  degree: string;
  graduation_year: string;
  recognized_skills: string[];
  projects_summary: string;
  target_roles: string;
  preferred_location: string;
  preferred_experience_level?: string;
  priority_companies?: string;
  min_match_score: number;
  automation_mode: AutomationMode;
  updated_at: string;
}

export interface CopilotNotificationItem {
  id: number;
  opportunity_id: string;
  company: string;
  role: string;
  match_score: number;
  matched_skills: string[];
  missing_skills: string[];
  tailored_resume_md: string;
  message: string;
  status: "unread_pending" | "applied" | "dismissed";
  is_priority_company?: boolean;
  application_id: number | null;
  created_at: string;
  updated_at: string;
}

export interface CopilotScanPayload {
  simulated_opportunity?: {
    company: string;
    role: string;
    location: string;
    experience_level: string;
    description: string;
  };
}

export interface CopilotScanResponse {
  new_notifications: number;
  auto_applied_count: number;
  unread_count: number;
  notifications: CopilotNotificationItem[];
  mode: "gemini" | "offline_fallback";
}

export interface CopilotNotificationActionResponse {
  notification: CopilotNotificationItem;
  already_processed: boolean;
  application: ApplicationItem | null;
}

export interface InterviewPrepPayload {
  company: string;
  role: string;
  matched_skills: string[];
  missing_skills: string[];
  projects_summary?: string;
}

export interface TechnicalQuestionItem {
  topic: string;
  question: string;
  why_asked: string;
  key_points: string[];
}

export interface KnowledgeBoosterItem {
  concept: string;
  summary: string;
  quick_example: string;
}

export interface CommunicationTipItem {
  title: string;
  tip: string;
  sample_phrase: string;
}

export interface InterviewPrepResponse {
  company: string;
  role: string;
  company_overview?: string;
  hiring_focus?: string;
  mode: "gemini" | "offline_fallback";
  model: string | null;
  technical_questions: TechnicalQuestionItem[];
  knowledge_boosters: KnowledgeBoosterItem[];
  communication_tips: CommunicationTipItem[];
  confidence_checklist: string[];
  disclaimer: string;
}

export interface ApplicationDetailResponse {
  application: ApplicationItem;
  company_overview: string;
  hiring_focus: string;
  location: string;
  experience_level: string;
  matched_skills: string[];
  missing_skills: string[];
  tailored_resume_md: string | null;
}

export interface ProfileStats {
  applications_count: number;
  interviewing_count: number;
  offers_count: number;
  missions_count: number;
  unread_notifications: number;
}

export interface UserProfile {
  id: number;
  email: string;
  full_name: string;
  headline: string;
  degree: string;
  graduation_year: string;
  location: string;
  bio: string;
  skills: string[];
  target_roles: string;
  projects_summary: string;
  min_match_score: number;
  automation_mode: AutomationMode;
  portfolio_url: string;
  github_url: string;
  linkedin_url: string;
  avatar_color: string;
  created_at: string;
  updated_at: string;
  stats: ProfileStats;
}

export interface AuthResponse {
  token: string;
  user: UserProfile;
}

export interface AuthRegisterPayload {
  email: string;
  password: string;
  full_name: string;
  headline?: string;
  degree?: string;
  graduation_year?: string;
  location?: string;
  skills?: string[];
  target_roles?: string;
}

export interface AuthLoginPayload {
  email: string;
  password: string;
}

export interface ProfileUpdatePayload {
  full_name: string;
  headline: string;
  degree: string;
  graduation_year: string;
  location: string;
  bio: string;
  skills: string[];
  target_roles: string;
  projects_summary: string;
  min_match_score: number;
  automation_mode: AutomationMode;
  portfolio_url: string;
  github_url: string;
  linkedin_url: string;
  avatar_color: string;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export interface ChatRequestPayload {
  message: string;
  history: ChatMessage[];
  context_tab?: string;
}

export interface ChatResponse {
  reply: string;
  mode: "gemini" | "offline_fallback";
  model: string | null;
  suggested_tab: string | null;
}
