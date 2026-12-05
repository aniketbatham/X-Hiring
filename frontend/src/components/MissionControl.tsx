import { useState, type FormEvent } from "react";
import {
  approveMissionAction,
  rejectMissionAction,
  runCareerMission,
} from "../api";
import type { MissionResponse } from "../types";

interface MissionControlProps {
  initialProfileText: string;
}

const DEFAULT_PROFILE =
  "I know Python, SQL, basic machine learning and data visualization.";
const DEFAULT_OBJECTIVE =
  "I want to become an AI Engineer in six months. Identify suitable opportunities and a practical roadmap.";

export function MissionControl({ initialProfileText }: MissionControlProps) {
  const [profileText, setProfileText] = useState(
    initialProfileText.trim() || DEFAULT_PROFILE
  );
  const [objective, setObjective] = useState(DEFAULT_OBJECTIVE);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [mission, setMission] = useState<MissionResponse | null>(null);
  const [actionBusy, setActionBusy] = useState<Record<string, boolean>>({});
  const [actionNotice, setActionNotice] = useState<string | null>(null);

  async function handleRunMission(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setActionNotice(null);

    if (!profileText.trim() || !objective.trim()) {
      setError("Please provide both your profile text and career objective.");
      return;
    }

    setLoading(true);
    try {
      const resp = await runCareerMission({
        profile_text: profileText.trim(),
        objective: objective.trim(),
        preferences: { mode: "weighted" },
      });
      setMission(resp);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to run Career Mission Control."
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleActionDecision(
    actionId: string,
    decision: "approve" | "reject"
  ) {
    if (!mission) return;
    setError(null);
    setActionNotice(null);
    setActionBusy((prev) => ({ ...prev, [actionId]: true }));
    try {
      const res =
        decision === "approve"
          ? await approveMissionAction(mission.mission_id, actionId)
          : await rejectMissionAction(mission.mission_id, actionId);

      setMission((prev) =>
        prev
          ? {
              ...prev,
              pending_actions: prev.pending_actions.map((act) =>
                act.action_id === actionId ? res.action : act
              ),
            }
          : prev
      );
      setActionNotice(
        decision === "approve"
          ? `Approved ${res.action.role} at ${res.action.company}${
              res.already_processed ? " (already processed)" : " — saved to tracker"
            }.`
          : `Rejected ${res.action.role} at ${res.action.company} (no record written).`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to process action.");
    } finally {
      setActionBusy((prev) => ({ ...prev, [actionId]: false }));
    }
  }

  return (
    <div>
      <section className="card" aria-labelledby="mission-heading">
        <h2 id="mission-heading">Career Mission Control</h2>
        <p className="muted" style={{ marginTop: 0 }}>
          Bounded 5-role workflow: Orchestrator, Profile Analyst, Opportunity Scout, Skill Strategist, and Critic.
        </p>

        <form onSubmit={(e) => void handleRunMission(e)}>
          <div className="grid-2">
            <div>
              <label htmlFor="mission-profile">Candidate Profile / Resume Text</label>
              <textarea
                id="mission-profile"
                rows={4}
                value={profileText}
                onChange={(e) => setProfileText(e.target.value)}
              />
            </div>
            <div>
              <label htmlFor="mission-objective">Career Objective</label>
              <textarea
                id="mission-objective"
                rows={4}
                value={objective}
                onChange={(e) => setObjective(e.target.value)}
              />
            </div>
          </div>

          <div style={{ marginTop: "1rem" }}>
            <button type="submit" className="btn" disabled={loading}>
              {loading ? "Running Mission..." : "Launch Mission"}
            </button>
          </div>
        </form>

        {error && (
          <div role="alert" className="alert alert-error">
            {error}
          </div>
        )}
        {actionNotice && (
          <div className="alert" style={{ background: "var(--success-bg)", color: "var(--success-text)" }}>
            {actionNotice}
          </div>
        )}
      </section>

      {mission && (
        <>
          <section className="card">
            <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.75rem" }}>
              <div>
                <h3 style={{ margin: 0 }}>Mission {mission.mission_id}</h3>
                <p className="muted" style={{ margin: "0.2rem 0 0", fontSize: "0.88rem" }}>
                  Skills recognized: {mission.profile.recognized_skills.join(", ") || "none"}
                </p>
              </div>
              <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", alignItems: "center" }}>
                <span className="pill">
                  {mission.execution_mode === "gemini_assisted"
                    ? `Gemini Assisted (${mission.model ?? "live"})`
                    : "Offline Deterministic"}
                </span>
                <span className="pill">
                  Model calls: {mission.limits.used_model_calls}/{mission.limits.max_model_calls}
                </span>
                <span className="pill">
                  Tool calls: {mission.limits.used_tool_calls}/{mission.limits.max_tool_calls}
                </span>
              </div>
            </div>
          </section>

          <section className="card" aria-labelledby="pending-actions-heading">
            <h3 id="pending-actions-heading">
              Pending Tracker Approvals ({mission.pending_actions.length})
            </h3>
            {mission.pending_actions.length === 0 ? (
              <p className="muted">No new applications staged (or all top roles already tracked).</p>
            ) : (
              <div style={{ display: "grid", gap: "0.75rem" }}>
                {mission.pending_actions.map((act) => (
                  <div
                    key={act.action_id}
                    style={{
                      border: "1px solid var(--border)",
                      borderRadius: "10px",
                      padding: "0.9rem",
                      background: "var(--surface-muted)",
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      gap: "1rem",
                      flexWrap: "wrap",
                    }}
                  >
                    <div>
                      <strong>
                        {act.role} — {act.company}
                      </strong>
                      <div className="muted" style={{ fontSize: "0.85rem" }}>
                        Match: {act.match_score !== null ? `${act.match_score}%` : "N/A"} · Status:{" "}
                        <strong>{act.status}</strong>
                      </div>
                      <div className="muted" style={{ fontSize: "0.82rem" }}>
                        {act.notes}
                      </div>
                    </div>

                    <div style={{ display: "flex", gap: "0.5rem" }}>
                      <button
                        type="button"
                        className="btn"
                        disabled={act.status !== "pending" || Boolean(actionBusy[act.action_id])}
                        onClick={() => void handleActionDecision(act.action_id, "approve")}
                      >
                        Approve &amp; Save
                      </button>
                      <button
                        type="button"
                        className="btn btn-secondary"
                        disabled={act.status !== "pending" || Boolean(actionBusy[act.action_id])}
                        onClick={() => void handleActionDecision(act.action_id, "reject")}
                      >
                        Reject
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="card">
            <div className="grid-2">
              <div>
                <h3>Skill Gaps ({mission.skill_gaps.length})</h3>
                <ul className="pill-list">
                  {mission.skill_gaps.map((g) => (
                    <li key={g} className="pill pill-missing">
                      {g}
                    </li>
                  ))}
                </ul>
                <h3 style={{ marginTop: "1rem" }}>Critic Findings</h3>
                <ul>
                  {mission.critic_findings.map((finding) => (
                    <li key={finding}>{finding}</li>
                  ))}
                </ul>
              </div>

              <div>
                <h3>Action Roadmap</h3>
                <div style={{ display: "grid", gap: "0.65rem" }}>
                  {mission.roadmap.map((step) => (
                    <div key={step.phase} className="stat-box">
                      <strong>
                        {step.phase}: {step.focus}
                      </strong>
                      <ul style={{ margin: "0.3rem 0 0", paddingLeft: "1.1rem" }}>
                        {step.actions.map((a) => (
                          <li key={a}>{a}</li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </section>

          <section className="card">
            <h3>Role Activity Trace</h3>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Step</th>
                    <th>Role</th>
                    <th>Tool</th>
                    <th>Status</th>
                    <th>Summary</th>
                    <th>Duration</th>
                  </tr>
                </thead>
                <tbody>
                  {mission.activity.map((ev) => (
                    <tr key={`${ev.step}-${ev.tool_name}`}>
                      <td>{ev.step}</td>
                      <td>{ev.role}</td>
                      <td><code>{ev.tool_name}</code></td>
                      <td>{ev.status}</td>
                      <td>{ev.summary}</td>
                      <td>{ev.duration_ms} ms</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
