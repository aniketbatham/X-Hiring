import { useEffect, useState, type FormEvent } from "react";
import {
  applyCopilotNotification,
  dismissCopilotNotification,
  fetchCopilotNotifications,
  fetchCopilotProfile,
  runCopilotScan,
  saveCopilotProfile,
} from "../api";
import type {
  CopilotNotificationItem,
  QualificationProfileResponse,
} from "../types";

interface SmartCopilotProps {
  onUnreadCountChange: (count: number) => void;
  onStartInterviewPrep: (seed: {
    company: string;
    role: string;
    matched_skills: string[];
    missing_skills: string[];
    projects_summary: string;
  }) => void;
}

export function SmartCopilot({
  onUnreadCountChange,
  onStartInterviewPrep,
}: SmartCopilotProps) {
  const [fullName, setFullName] = useState("Aniket Sharma");
  const [degree, setDegree] = useState("B.Tech Computer Science");
  const [graduationYear, setGraduationYear] = useState("2026");
  const [skillsInput, setSkillsInput] = useState(
    "Python, SQL, FastAPI, Machine Learning, Git, Excel"
  );
  const [projectsSummary, setProjectsSummary] = useState(
    "Built HireTrack AI career intelligence app with FastAPI, SQLite, and React."
  );
  const [targetRoles, setTargetRoles] = useState(
    "AI Engineer Intern, Junior Data Analyst, Backend Intern"
  );
  const [preferredLocation, setPreferredLocation] = useState("All");
  const [minMatchScore, setMinMatchScore] = useState("55");

  const [savedProfile, setSavedProfile] =
    useState<QualificationProfileResponse | null>(null);
  const [notifications, setNotifications] = useState<CopilotNotificationItem[]>([]);
  const [expandedId, setExpandedId] = useState<number | null>(null);

  const [simCompany, setSimCompany] = useState("");
  const [simRole, setSimRole] = useState("");
  const [simDesc, setSimDesc] = useState("");

  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  function syncNotifications(list: CopilotNotificationItem[]) {
    setNotifications(list);
    onUnreadCountChange(
      list.filter((item) => item.status === "unread_pending").length
    );
  }

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [prof, notifs] = await Promise.all([
          fetchCopilotProfile(),
          fetchCopilotNotifications(),
        ]);
        if (!active) return;
        if (prof) {
          setSavedProfile(prof);
          setFullName(prof.full_name);
          setDegree(prof.degree);
          setGraduationYear(prof.graduation_year);
          setSkillsInput(prof.recognized_skills.join(", "));
          setProjectsSummary(prof.projects_summary);
          setTargetRoles(prof.target_roles);
          setPreferredLocation(prof.preferred_location);
          setMinMatchScore(String(prof.min_match_score));
        }
        syncNotifications(notifs);
      } catch {
        // Non-blocking initial load
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, []);

  async function handleSaveProfile(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setNotice(null);

    const scoreNum = Number(minMatchScore);
    if (!Number.isFinite(scoreNum) || scoreNum < 0 || scoreNum > 100) {
      setError("Minimum match score threshold must be between 0 and 100.");
      return;
    }

    setBusy(true);
    try {
      const saved = await saveCopilotProfile({
        full_name: fullName,
        degree,
        graduation_year: graduationYear,
        skills_input: skillsInput,
        projects_summary: projectsSummary,
        target_roles: targetRoles,
        preferred_location: preferredLocation,
        min_match_score: scoreNum,
      });
      setSavedProfile(saved);
      setNotice(
        `Qualification profile saved (${saved.recognized_skills.length} recognized skills). Now run Opportunity Watcher Scan!`
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to save qualification profile."
      );
    } finally {
      setBusy(false);
    }
  }

  async function handleScan(withSimulatedDrop: boolean) {
    setError(null);
    setNotice(null);
    if (withSimulatedDrop && (!simCompany.trim() || !simRole.trim() || !simDesc.trim())) {
      setError("Provide company, role, and required skills for a simulated opportunity drop.");
      return;
    }

    setBusy(true);
    try {
      const res = await runCopilotScan(
        withSimulatedDrop
          ? {
              simulated_opportunity: {
                company: simCompany.trim(),
                role: simRole.trim(),
                location: preferredLocation === "All" ? "Remote" : preferredLocation,
                experience_level: "Intern",
                description: simDesc.trim(),
              },
            }
          : {}
      );
      syncNotifications(res.notifications);
      if (withSimulatedDrop) {
        setSimCompany("");
        setSimRole("");
        setSimDesc("");
      }
      setNotice(
        `Scan complete: ${res.new_notifications} new match notification(s) generated with tailored resume drafts.`
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Copilot scan failed."
      );
    } finally {
      setBusy(false);
    }
  }

  async function handleDecision(id: number, decision: "apply" | "dismiss") {
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      const res =
        decision === "apply"
          ? await applyCopilotNotification(id)
          : await dismissCopilotNotification(id);

      const updatedList = notifications.map((n) =>
        n.id === id ? res.notification : n
      );
      syncNotifications(updatedList);
      setNotice(
        decision === "apply"
          ? `Approved & Applied to ${res.notification.role} at ${res.notification.company} (recorded in Application Tracker).`
          : `Dismissed ${res.notification.role} at ${res.notification.company}.`
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to update notification."
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <section className="card" aria-labelledby="copilot-profile-heading">
        <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}>
          <h2 id="copilot-profile-heading" style={{ margin: 0 }}>
            Qualification Copilot &amp; Auto-Tailor Queue
          </h2>
          <span className="pill">Human-in-the-Loop Safe Apply</span>
        </div>
        <p className="muted" style={{ marginTop: "0.4rem" }}>
          Save your qualifications once. Whenever matching opportunities arrive, the backend automatically tailors a truthful resume draft and alerts you here for 1-click Apply.
        </p>

        <form onSubmit={(e) => void handleSaveProfile(e)}>
          <div className="grid-2">
            <div>
              <label htmlFor="prof-name">Full Name</label>
              <input
                id="prof-name"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
              />
            </div>
            <div>
              <label htmlFor="prof-degree">Degree / Qualification</label>
              <input
                id="prof-degree"
                value={degree}
                onChange={(e) => setDegree(e.target.value)}
              />
            </div>
            <div>
              <label htmlFor="prof-grad">Graduation Year</label>
              <input
                id="prof-grad"
                value={graduationYear}
                onChange={(e) => setGraduationYear(e.target.value)}
              />
            </div>
            <div>
              <label htmlFor="prof-min">Min Match Threshold (%)</label>
              <input
                id="prof-min"
                type="number"
                min={0}
                max={100}
                value={minMatchScore}
                onChange={(e) => setMinMatchScore(e.target.value)}
              />
            </div>
          </div>

          <div className="grid-2" style={{ marginTop: "0.85rem" }}>
            <div>
              <label htmlFor="prof-skills">Verified Skills &amp; Coursework</label>
              <textarea
                id="prof-skills"
                rows={3}
                value={skillsInput}
                onChange={(e) => setSkillsInput(e.target.value)}
              />
            </div>
            <div>
              <label htmlFor="prof-projects">Key Projects Summary</label>
              <textarea
                id="prof-projects"
                rows={3}
                value={projectsSummary}
                onChange={(e) => setProjectsSummary(e.target.value)}
              />
            </div>
          </div>

          <div className="grid-2" style={{ marginTop: "0.85rem" }}>
            <div>
              <label htmlFor="prof-roles">Target Roles</label>
              <input
                id="prof-roles"
                value={targetRoles}
                onChange={(e) => setTargetRoles(e.target.value)}
              />
            </div>
            <div>
              <label htmlFor="prof-loc">Preferred Location</label>
              <select
                id="prof-loc"
                value={preferredLocation}
                onChange={(e) => setPreferredLocation(e.target.value)}
              >
                <option value="All">All Locations</option>
                <option value="Remote">Remote</option>
                <option value="Bengaluru">Bengaluru</option>
                <option value="Hyderabad">Hyderabad</option>
                <option value="Austin">Austin</option>
              </select>
            </div>
          </div>

          <div style={{ display: "flex", gap: "0.75rem", marginTop: "1rem", flexWrap: "wrap" }}>
            <button type="submit" className="btn" disabled={busy}>
              Save Qualification Profile
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              disabled={busy}
              onClick={() => void handleScan(false)}
            >
              Run Opportunity Watcher Scan
            </button>
          </div>
        </form>

        {savedProfile && (
          <p className="muted" style={{ fontSize: "0.85rem", marginTop: "0.75rem" }}>
            Active Profile Skills ({savedProfile.recognized_skills.length}):{" "}
            {savedProfile.recognized_skills.join(", ")}
          </p>
        )}

        {error && (
          <div role="alert" className="alert alert-error">
            {error}
          </div>
        )}
        {notice && (
          <div className="alert alert-success">{notice}</div>
        )}
      </section>

      <section className="card" aria-labelledby="sim-drop-heading">
        <h3 id="sim-drop-heading">Simulate New Opportunity Drop (Live Demo Trigger)</h3>
        <div className="grid-2">
          <div>
            <label htmlFor="sim-company">New Company</label>
            <input
              id="sim-company"
              value={simCompany}
              onChange={(e) => setSimCompany(e.target.value)}
              placeholder="e.g. BharatAI Labs"
            />
          </div>
          <div>
            <label htmlFor="sim-role">Role Title</label>
            <input
              id="sim-role"
              value={simRole}
              onChange={(e) => setSimRole(e.target.value)}
              placeholder="e.g. Junior Python & AI Intern"
            />
          </div>
        </div>
        <div style={{ marginTop: "0.75rem" }}>
          <label htmlFor="sim-desc">Required Skills / Description</label>
          <input
            id="sim-desc"
            value={simDesc}
            onChange={(e) => setSimDesc(e.target.value)}
            placeholder="e.g. Looking for Python, SQL, FastAPI, Docker, and Git."
          />
        </div>
        <div style={{ marginTop: "0.85rem" }}>
          <button
            type="button"
            className="btn"
            disabled={busy}
            onClick={() => void handleScan(true)}
          >
            Drop Opportunity &amp; Auto-Tailor Resume
          </button>
        </div>
      </section>

      <section className="card" aria-labelledby="notif-inbox-heading">
        <h3 id="notif-inbox-heading">
          Opportunity Alerts &amp; Auto-Designed Resumes ({notifications.length})
        </h3>
        {notifications.length === 0 ? (
          <p className="muted">
            No alerts yet. Save your Qualification Profile and click Run Opportunity Watcher Scan.
          </p>
        ) : (
          <div style={{ display: "grid", gap: "0.9rem" }}>
            {notifications.map((item) => (
              <article
                key={item.id}
                style={{
                  border: "1px solid var(--border)",
                  borderRadius: "10px",
                  padding: "1rem",
                  background: "var(--surface-muted)",
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.75rem" }}>
                  <div>
                    <strong>
                      {item.role} — {item.company}
                    </strong>
                    <p className="muted" style={{ margin: "0.2rem 0", fontSize: "0.88rem" }}>
                      {item.message}
                    </p>
                  </div>
                  <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                    <span className="pill pill-matched">{item.match_score}% Match</span>
                    <span className="pill">{item.status}</span>
                  </div>
                </div>

                <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginTop: "0.75rem" }}>
                  <button
                    type="button"
                    className="btn"
                    disabled={busy || item.status !== "unread_pending"}
                    onClick={() => void handleDecision(item.id, "apply")}
                  >
                    {item.status === "applied" ? "Applied" : "Approve & Apply"}
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() =>
                      setExpandedId(expandedId === item.id ? null : item.id)
                    }
                  >
                    {expandedId === item.id ? "Hide Tailored Resume" : "Preview Tailored Resume"}
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() =>
                      onStartInterviewPrep({
                        company: item.company,
                        role: item.role,
                        matched_skills: item.matched_skills,
                        missing_skills: item.missing_skills,
                        projects_summary: projectsSummary,
                      })
                    }
                  >
                    Prepare Interview
                  </button>
                  {item.status === "unread_pending" && (
                    <button
                      type="button"
                      className="btn btn-secondary"
                      disabled={busy}
                      onClick={() => void handleDecision(item.id, "dismiss")}
                    >
                      Dismiss
                    </button>
                  )}
                </div>

                {expandedId === item.id && (
                  <pre className="code-preview">{item.tailored_resume_md}</pre>
                )}
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
