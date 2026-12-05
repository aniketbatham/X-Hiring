import { useEffect, useState, type FormEvent } from "react";
import {
  createApplication,
  deleteApplication,
  fetchApplicationDetail,
  fetchApplications,
  generateInterviewPrep,
  updateApplication,
} from "../api";
import {
  APPLICATION_STATUSES,
  type ApplicationAnalytics,
  type ApplicationDetailResponse,
  type ApplicationItem,
  type ApplicationStatus,
  type InterviewPrepResponse,
} from "../types";
import type { InterviewSeed } from "./InterviewCoach";

interface ApplicationTrackerProps {
  onOpenCoach?: (seed: InterviewSeed) => void;
}

export function ApplicationTracker({ onOpenCoach }: ApplicationTrackerProps) {
  const [items, setItems] = useState<ApplicationItem[]>([]);
  const [analytics, setAnalytics] = useState<ApplicationAnalytics>({
    total: 0,
    by_status: { Saved: 0, Applied: 0, Interviewing: 0, Offer: 0, Rejected: 0 },
  });
  const [stageFilter, setStageFilter] = useState<"All" | ApplicationStatus>("All");
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [selectedDetail, setSelectedDetail] =
    useState<ApplicationDetailResponse | null>(null);
  const [companyPrep, setCompanyPrep] = useState<InterviewPrepResponse | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const [company, setCompany] = useState("");
  const [role, setRole] = useState("");
  const [status, setStatus] = useState<ApplicationStatus>("Saved");
  const [matchScore, setMatchScore] = useState("");
  const [notes, setNotes] = useState("");

  async function loadApplications() {
    setError(null);
    setLoading(true);
    try {
      const data = await fetchApplications();
      setItems(data.items);
      setAnalytics(data.analytics);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load tracked applications."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadApplications();
  }, []);

  async function handleInspectCompany(item: ApplicationItem) {
    setError(null);
    setDetailLoading(true);
    setCompanyPrep(null);
    try {
      const detail = await fetchApplicationDetail(item.id);
      setSelectedDetail(detail);
      const prep = await generateInterviewPrep({
        company: detail.application.company,
        role: detail.application.role,
        matched_skills: detail.matched_skills,
        missing_skills: detail.missing_skills,
        projects_summary: detail.application.notes,
      });
      setCompanyPrep(prep);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load company details."
      );
    } finally {
      setDetailLoading(false);
    }
  }

  async function handleCreate(event: FormEvent) {
    event.preventDefault();
    setError(null);
    if (!company.trim() || !role.trim()) {
      setError("Company and role are required.");
      return;
    }

    let parsedScore: number | null = null;
    if (matchScore.trim() !== "") {
      const n = Number(matchScore);
      if (!Number.isFinite(n) || n < 0 || n > 100) {
        setError("Match score must be a number between 0 and 100.");
        return;
      }
      parsedScore = n;
    }

    setSubmitting(true);
    try {
      await createApplication({
        company: company.trim(),
        role: role.trim(),
        status,
        match_score: parsedScore,
        notes: notes.trim(),
      });
      setCompany("");
      setRole("");
      setStatus("Saved");
      setMatchScore("");
      setNotes("");
      await loadApplications();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to create application."
      );
    } finally {
      setSubmitting(false);
    }
  }

  async function handleStatusChange(id: number, nextStatus: ApplicationStatus) {
    setError(null);
    try {
      const updated = await updateApplication(id, { status: nextStatus });
      if (selectedDetail && selectedDetail.application.id === id) {
        setSelectedDetail({ ...selectedDetail, application: updated });
      }
      await loadApplications();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update status.");
    }
  }

  async function handleDelete(id: number) {
    setError(null);
    try {
      await deleteApplication(id);
      if (selectedDetail && selectedDetail.application.id === id) {
        setSelectedDetail(null);
        setCompanyPrep(null);
      }
      await loadApplications();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete record.");
    }
  }

  const visibleItems =
    stageFilter === "All"
      ? items
      : items.filter((item) => item.status === stageFilter);

  return (
    <div>
      <section className="card" aria-labelledby="analytics-heading">
        <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem", alignItems: "center" }}>
          <h2 id="analytics-heading" style={{ margin: 0 }}>
            Pipeline Analytics &amp; Selection Tracker
          </h2>
          <span className="pill pill-accent">Click any company for details &amp; interview prep</span>
        </div>
        <div className="stats-grid" style={{ marginTop: "0.9rem" }}>
          <div className="stat-box">
            <span className="stat-label">Total</span>
            <strong className="stat-value">{analytics.total}</strong>
          </div>
          {APPLICATION_STATUSES.map((stage) => (
            <div key={stage} className="stat-box">
              <span className="stat-label">{stage}</span>
              <strong className="stat-value">{analytics.by_status[stage] ?? 0}</strong>
            </div>
          ))}
        </div>
      </section>

      <section className="card" aria-labelledby="tracked-apps-heading">
        <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.75rem", alignItems: "center", marginBottom: "0.85rem" }}>
          <h2 id="tracked-apps-heading" style={{ margin: 0 }}>
            Applied &amp; Tracked Companies ({visibleItems.length})
          </h2>
          <div style={{ display: "flex", gap: "0.35rem", flexWrap: "wrap" }}>
            {(["All", ...APPLICATION_STATUSES] as const).map((stage) => (
              <button
                key={stage}
                type="button"
                className={`btn ${stageFilter === stage ? "" : "btn-secondary"}`}
                style={{ padding: "0.35rem 0.75rem", fontSize: "0.8rem" }}
                onClick={() => setStageFilter(stage)}
              >
                {stage}
              </button>
            ))}
          </div>
        </div>

        {loading ? (
          <p className="muted">Loading applications...</p>
        ) : visibleItems.length === 0 ? (
          <p className="muted">
            No applications in this stage yet. Save your Qualification Profile in Copilot to auto-apply, or add one below.
          </p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Company (Click for Guide)</th>
                  <th>Role</th>
                  <th>Selection Status</th>
                  <th>Match Score</th>
                  <th>Notes</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {visibleItems.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <button
                        type="button"
                        className="btn btn-secondary"
                        style={{ padding: "0.35rem 0.75rem", fontSize: "0.84rem" }}
                        onClick={() => void handleInspectCompany(item)}
                      >
                        {item.company}
                      </button>
                    </td>
                    <td>{item.role}</td>
                    <td>
                      <select
                        aria-label={`Status for ${item.company} ${item.role}`}
                        value={item.status}
                        onChange={(e) =>
                          void handleStatusChange(
                            item.id,
                            e.target.value as ApplicationStatus
                          )
                        }
                      >
                        {APPLICATION_STATUSES.map((stage) => (
                          <option key={stage} value={stage}>
                            {stage === "Offer" ? "Offer (Selected)" : stage}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td>{item.match_score !== null ? `${item.match_score}%` : "—"}</td>
                    <td>{item.notes || "—"}</td>
                    <td>
                      <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
                        <button
                          type="button"
                          className="btn"
                          style={{ padding: "0.35rem 0.7rem", fontSize: "0.8rem" }}
                          onClick={() => void handleInspectCompany(item)}
                        >
                          Company &amp; Prep
                        </button>
                        <button
                          type="button"
                          className="btn btn-secondary"
                          style={{ padding: "0.35rem 0.7rem", fontSize: "0.8rem" }}
                          onClick={() => void handleDelete(item.id)}
                        >
                          Delete
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {detailLoading && (
        <section className="card">
          <p className="muted">Loading company intelligence and interview preparation...</p>
        </section>
      )}

      {selectedDetail && !detailLoading && (
        <section className="card hero-card" aria-labelledby="company-guide-heading">
          <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.75rem", alignItems: "flex-start" }}>
            <div>
              <h3 id="company-guide-heading" style={{ margin: 0, fontSize: "1.35rem" }}>
                {selectedDetail.application.company} — {selectedDetail.application.role}
              </h3>
              <p className="muted" style={{ margin: "0.25rem 0 0" }}>
                {selectedDetail.location} · {selectedDetail.experience_level} · Status:{" "}
                <strong>{selectedDetail.application.status}</strong>
              </p>
            </div>
            <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
              {selectedDetail.application.match_score !== null && (
                <span className="pill pill-matched">
                  {selectedDetail.application.match_score}% Match
                </span>
              )}
              {onOpenCoach && (
                <button
                  type="button"
                  className="btn"
                  onClick={() =>
                    onOpenCoach({
                      company: selectedDetail.application.company,
                      role: selectedDetail.application.role,
                      matched_skills: selectedDetail.matched_skills,
                      missing_skills: selectedDetail.missing_skills,
                      projects_summary: selectedDetail.application.notes,
                    })
                  }
                >
                  Open Full Interview Coach →
                </button>
              )}
            </div>
          </div>

          <div className="grid-2" style={{ marginTop: "1rem" }}>
            <div className="stat-box">
              <strong>Company &amp; Role Overview</strong>
              <span>{selectedDetail.company_overview}</span>
            </div>
            <div className="stat-box">
              <strong>What This Company Evaluates</strong>
              <span>{selectedDetail.hiring_focus}</span>
            </div>
          </div>

          {(selectedDetail.matched_skills.length > 0 ||
            selectedDetail.missing_skills.length > 0) && (
            <div className="grid-2" style={{ marginTop: "0.9rem" }}>
              <div>
                <strong>Verified Matched Skills</strong>
                <ul className="pill-list">
                  {selectedDetail.matched_skills.map((s) => (
                    <li key={s} className="pill pill-matched">
                      {s}
                    </li>
                  ))}
                </ul>
              </div>
              <div>
                <strong>Skill Gaps to Prepare Before Interview</strong>
                <ul className="pill-list">
                  {selectedDetail.missing_skills.map((s) => (
                    <li key={s} className="pill pill-missing">
                      {s}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          )}

          {selectedDetail.tailored_resume_md && (
            <div style={{ marginTop: "1rem" }}>
              <strong>Auto-Designed Tailored Resume Used</strong>
              <pre className="code-preview">{selectedDetail.tailored_resume_md}</pre>
            </div>
          )}

          {companyPrep && (
            <div style={{ marginTop: "1.15rem" }}>
              <h4>Company Interview Guide, Technical Questions &amp; Confidence Tips</h4>
              <div className="grid-2">
                <div>
                  <strong>Technical Practice Questions</strong>
                  <div style={{ display: "grid", gap: "0.55rem", marginTop: "0.45rem" }}>
                    {companyPrep.technical_questions.map((q, idx) => (
                      <div key={`${q.topic}-${idx}`} className="stat-box">
                        <span className="pill" style={{ width: "fit-content" }}>{q.topic}</span>
                        <strong>{q.question}</strong>
                        <span className="muted" style={{ fontSize: "0.82rem" }}>
                          Key points: {q.key_points.join(" · ")}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
                <div>
                  <strong>Knowledge &amp; Communication Confidence</strong>
                  <div style={{ display: "grid", gap: "0.55rem", marginTop: "0.45rem" }}>
                    {companyPrep.knowledge_boosters.slice(0, 2).map((kb) => (
                      <div key={kb.concept} className="stat-box">
                        <strong>{kb.concept}</strong>
                        <span>{kb.summary}</span>
                      </div>
                    ))}
                    {companyPrep.communication_tips.map((tip) => (
                      <div key={tip.title} className="stat-box">
                        <strong>{tip.title}</strong>
                        <span>{tip.tip}</span>
                        <span className="muted" style={{ fontSize: "0.82rem" }}>
                          Try saying: &ldquo;{tip.sample_phrase}&rdquo;
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}
        </section>
      )}

      <section className="card" aria-labelledby="add-app-heading">
        <h2 id="add-app-heading">Add Application Manually</h2>
        <form onSubmit={handleCreate}>
          <div className="grid-2">
            <div>
              <label htmlFor="app-company">Company</label>
              <input
                id="app-company"
                value={company}
                onChange={(e) => setCompany(e.target.value)}
                placeholder="e.g. DataPulse Labs"
              />
            </div>
            <div>
              <label htmlFor="app-role">Role</label>
              <input
                id="app-role"
                value={role}
                onChange={(e) => setRole(e.target.value)}
                placeholder="e.g. Junior Data Analyst"
              />
            </div>
            <div>
              <label htmlFor="app-status">Stage</label>
              <select
                id="app-status"
                value={status}
                onChange={(e) => setStatus(e.target.value as ApplicationStatus)}
              >
                {APPLICATION_STATUSES.map((stage) => (
                  <option key={stage} value={stage}>
                    {stage}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="app-score">Match Score % (Optional)</label>
              <input
                id="app-score"
                type="number"
                min={0}
                max={100}
                step="0.1"
                value={matchScore}
                onChange={(e) => setMatchScore(e.target.value)}
                placeholder="e.g. 75"
              />
            </div>
          </div>

          <div style={{ marginTop: "0.85rem" }}>
            <label htmlFor="app-notes">Notes</label>
            <input
              id="app-notes"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Key gaps, recruiter contact, or next action"
            />
          </div>

          <div style={{ marginTop: "1rem" }}>
            <button type="submit" className="btn" disabled={submitting}>
              {submitting ? "Saving..." : "Save Application"}
            </button>
          </div>
        </form>

        {error && (
          <div role="alert" className="alert alert-error">
            {error}
          </div>
        )}
      </section>
    </div>
  );
}
