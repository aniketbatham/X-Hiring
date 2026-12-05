import { useEffect, useState, type FormEvent } from "react";
import {
  createApplication,
  deleteApplication,
  fetchApplications,
  updateApplication,
} from "../api";
import {
  APPLICATION_STATUSES,
  type ApplicationAnalytics,
  type ApplicationItem,
  type ApplicationStatus,
} from "../types";

export function ApplicationTracker() {
  const [items, setItems] = useState<ApplicationItem[]>([]);
  const [analytics, setAnalytics] = useState<ApplicationAnalytics>({
    total: 0,
    by_status: { Saved: 0, Applied: 0, Interviewing: 0, Offer: 0, Rejected: 0 },
  });
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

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
      await updateApplication(id, { status: nextStatus });
      await loadApplications();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update status.");
    }
  }

  async function handleDelete(id: number) {
    setError(null);
    try {
      await deleteApplication(id);
      await loadApplications();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete record.");
    }
  }

  return (
    <div>
      <section className="card" aria-labelledby="analytics-heading">
        <h2 id="analytics-heading">Pipeline Analytics</h2>
        <div className="stats-grid">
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

      <section className="card" aria-labelledby="add-app-heading">
        <h2 id="add-app-heading">Add Application</h2>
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

      <section className="card" aria-labelledby="tracked-apps-heading">
        <h2 id="tracked-apps-heading">Tracked Applications ({items.length})</h2>
        {loading ? (
          <p className="muted">Loading applications...</p>
        ) : items.length === 0 ? (
          <p className="muted">No applications tracked yet. Add one above or save from Opportunity Explorer.</p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Company</th>
                  <th>Role</th>
                  <th>Stage</th>
                  <th>Match Score</th>
                  <th>Notes</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.id}>
                    <td>{item.company}</td>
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
                            {stage}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td>{item.match_score !== null ? `${item.match_score}%` : "—"}</td>
                    <td>{item.notes || "—"}</td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-secondary"
                        onClick={() => void handleDelete(item.id)}
                      >
                        Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
