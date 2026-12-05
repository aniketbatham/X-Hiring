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
