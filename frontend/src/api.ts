import type {
  ApplicationCreatePayload,
  ApplicationDetailResponse,
  ApplicationItem,
  ApplicationListResponse,
  ApplicationUpdatePayload,
  CareerAdvicePayload,
  CareerAdviceResponse,
  CopilotNotificationActionResponse,
  CopilotNotificationItem,
  CopilotScanPayload,
  CopilotScanResponse,
  EvaluationResponse,
  HealthResponse,
  InterviewPrepPayload,
  InterviewPrepResponse,
  MatchRequestPayload,
  MatchResponse,
  MissionActionResolutionResponse,
  MissionCreatePayload,
  MissionResponse,
  OpportunityItem,
  OpportunityRankPayload,
  OpportunityRankResponse,
  PdfExtractResponse,
  QualificationProfilePayload,
  QualificationProfileResponse,
} from "./types";

async function parseError(res: Response): Promise<string> {
  try {
    const data = (await res.json()) as { detail?: unknown };
    if (typeof data.detail === "string") {
      return data.detail;
    }
    if (Array.isArray(data.detail) && data.detail.length > 0) {
      return data.detail.map((item) => item?.msg ?? JSON.stringify(item)).join("; ");
    }
  } catch {
    // Fallback to HTTP status message
  }
  return `Request failed with status ${res.status}`;
}

export async function apiRequest<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init);
  if (!response.ok) {
    throw new Error(await parseError(response));
  }
  return (await response.json()) as T;
}

export function fetchHealth(): Promise<HealthResponse> {
  return apiRequest<HealthResponse>("/api/health");
}

export function analyzeMatch(payload: MatchRequestPayload): Promise<MatchResponse> {
  return apiRequest<MatchResponse>("/api/match", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function fetchApplications(): Promise<ApplicationListResponse> {
  return apiRequest<ApplicationListResponse>("/api/applications");
}

export function createApplication(
  payload: ApplicationCreatePayload
): Promise<ApplicationItem> {
  return apiRequest<ApplicationItem>("/api/applications", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function updateApplication(
  id: number,
  payload: ApplicationUpdatePayload
): Promise<ApplicationItem> {
  return apiRequest<ApplicationItem>(`/api/applications/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function deleteApplication(
  id: number
): Promise<{ deleted: boolean; id: number }> {
  return apiRequest<{ deleted: boolean; id: number }>(`/api/applications/${id}`, {
    method: "DELETE",
  });
}

export function fetchApplicationDetail(
  id: number
): Promise<ApplicationDetailResponse> {
  return apiRequest<ApplicationDetailResponse>(`/api/applications/${id}/detail`);
}

export function extractResumePdf(file: File): Promise<PdfExtractResponse> {
  const formData = new FormData();
  formData.append("file", file);
  return apiRequest<PdfExtractResponse>("/api/resume/extract", {
    method: "POST",
    body: formData,
  });
}

export function generateCareerAdvice(
  payload: CareerAdvicePayload
): Promise<CareerAdviceResponse> {
  return apiRequest<CareerAdviceResponse>("/api/career-advice", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function fetchOpportunities(): Promise<OpportunityItem[]> {
  return apiRequest<OpportunityItem[]>("/api/opportunities");
}

export function rankOpportunities(
  payload: OpportunityRankPayload
): Promise<OpportunityRankResponse> {
  return apiRequest<OpportunityRankResponse>("/api/opportunities/rank", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function runCareerMission(
  payload: MissionCreatePayload
): Promise<MissionResponse> {
  return apiRequest<MissionResponse>("/api/missions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function approveMissionAction(
  missionId: string,
  actionId: string
): Promise<MissionActionResolutionResponse> {
  return apiRequest<MissionActionResolutionResponse>(
    `/api/missions/${missionId}/actions/${actionId}/approve`,
    { method: "POST" }
  );
}

export function rejectMissionAction(
  missionId: string,
  actionId: string
): Promise<MissionActionResolutionResponse> {
  return apiRequest<MissionActionResolutionResponse>(
    `/api/missions/${missionId}/actions/${actionId}/reject`,
    { method: "POST" }
  );
}

export function fetchEvaluationResults(): Promise<EvaluationResponse> {
  return apiRequest<EvaluationResponse>("/api/evaluation/results");
}

export function fetchCopilotProfile(): Promise<QualificationProfileResponse | null> {
  return apiRequest<QualificationProfileResponse | null>("/api/copilot/profile");
}

export function saveCopilotProfile(
  payload: QualificationProfilePayload
): Promise<QualificationProfileResponse> {
  return apiRequest<QualificationProfileResponse>("/api/copilot/profile", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function fetchCopilotNotifications(): Promise<CopilotNotificationItem[]> {
  return apiRequest<CopilotNotificationItem[]>("/api/copilot/notifications");
}

export function runCopilotScan(
  payload: CopilotScanPayload
): Promise<CopilotScanResponse> {
  return apiRequest<CopilotScanResponse>("/api/copilot/scan", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function applyCopilotNotification(
  id: number
): Promise<CopilotNotificationActionResponse> {
  return apiRequest<CopilotNotificationActionResponse>(
    `/api/copilot/notifications/${id}/apply`,
    { method: "POST" }
  );
}

export function dismissCopilotNotification(
  id: number
): Promise<CopilotNotificationActionResponse> {
  return apiRequest<CopilotNotificationActionResponse>(
    `/api/copilot/notifications/${id}/dismiss`,
    { method: "POST" }
  );
}

export function generateInterviewPrep(
  payload: InterviewPrepPayload
): Promise<InterviewPrepResponse> {
  return apiRequest<InterviewPrepResponse>("/api/interview-prep", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}
