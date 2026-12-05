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
  AutomationMode,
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
  const [newSkillAddon, setNewSkillAddon] = useState("");
  const [projectsSummary, setProjectsSummary] = useState(
    "Built X Hiring career intelligence platform with FastAPI, SQLite, and React."
  );
  const [targetRoles, setTargetRoles] = useState(
    "AI Engineer Intern, Junior Data Analyst, Backend Intern"
  );
  const [preferredLocation, setPreferredLocation] = useState("All");
  const [preferredExperienceLevel, setPreferredExperienceLevel] = useState("All");
  const [priorityCompanies, setPriorityCompanies] = useState("");
  const [minMatchScore, setMinMatchScore] = useState("55");
  const [automationMode, setAutomationMode] =
    useState<AutomationMode>("full_autopilot");

  const [savedProfile, setSavedProfile] =
    useState<QualificationProfileResponse | null>(null);
  const [notifications, setNotifications] = useState<CopilotNotificationItem[]>([]);
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [rawMdOpen, setRawMdOpen] = useState<Record<number, boolean>>({});
  const [liveWatcher, setLiveWatcher] = useState(false);
  const [showSimDrop, setShowSimDrop] = useState(false);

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
          setPreferredExperienceLevel(prof.preferred_experience_level ?? "All");
          setPriorityCompanies(prof.priority_companies ?? "");
          setMinMatchScore(String(prof.min_match_score));
          setAutomationMode(prof.automation_mode ?? "full_autopilot");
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

  useEffect(() => {
    if (!liveWatcher || !savedProfile) return;
    const timer = window.setInterval(() => {
      void runCopilotScan({})
        .then((res) => syncNotifications(res.notifications))
        .catch(() => {});
    }, 15000);
    return () => window.clearInterval(timer);
  }, [liveWatcher, savedProfile]);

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
        preferred_experience_level: preferredExperienceLevel,
        priority_companies: priorityCompanies,
        min_match_score: scoreNum,
        automation_mode: automationMode,
      });
      setSavedProfile(saved);
      if (saved.automation_mode === "full_autopilot") {
        const scanRes = await runCopilotScan({});
        syncNotifications(scanRes.notifications);
        if (scanRes.notifications.length > 0 && expandedId === null) {
          setExpandedId(scanRes.notifications[0].id);
        }
        setNotice(
          `Qualification profile saved (${saved.recognized_skills.length} skills). Autopilot automatically matched & applied to ${scanRes.auto_applied_count} role(s) with tailored resumes!`
        );
      } else {
        setNotice(
          `Qualification profile saved (${saved.recognized_skills.length} recognized skills, mode: Review First). Now run Opportunity Watcher Scan!`
        );
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to save qualification profile."
      );
    } finally {
      setBusy(false);
    }
  }

  async function handleAddSkillQualification() {
    const trimmed = newSkillAddon.trim();
    if (!trimmed) return;
    const updatedSkills = skillsInput.trim()
      ? `${skillsInput.trim()}, ${trimmed}`
      : trimmed;
    setSkillsInput(updatedSkills);
    setNewSkillAddon("");
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      const scoreNum = Number(minMatchScore) || 55;
      const saved = await saveCopilotProfile({
        full_name: fullName,
        degree,
        graduation_year: graduationYear,
        skills_input: updatedSkills,
        projects_summary: projectsSummary,
        target_roles: targetRoles,
        preferred_location: preferredLocation,
        preferred_experience_level: preferredExperienceLevel,
        priority_companies: priorityCompanies,
        min_match_score: scoreNum,
        automation_mode: automationMode,
      });
      setSavedProfile(saved);
      const scanRes = await runCopilotScan({});
      syncNotifications(scanRes.notifications);
      setNotice(
        `Added '${trimmed}' to your qualifications! Re-scanned opportunities (${scanRes.auto_applied_count} new auto-applied, ${scanRes.new_notifications} new alerts).`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to add qualification.");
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
                experience_level:
                  preferredExperienceLevel === "All"
                    ? "Intern"
                    : preferredExperienceLevel,
                description: simDesc.trim(),
              },
            }
          : {}
      );
      syncNotifications(res.notifications);
      if (res.notifications.length > 0 && expandedId === null) {
        setExpandedId(res.notifications[0].id);
      }
      if (withSimulatedDrop) {
        setSimCompany("");
        setSimRole("");
        setSimDesc("");
      }
      if (res.auto_applied_count > 0) {
        setNotice(
          `Autopilot completed: ${res.auto_applied_count} role(s) matched, tailored resumes generated & auto-applied! Interview Coach is ready for each company.`
        );
      } else {
        setNotice(
          `Scan complete: ${res.new_notifications} new match alert(s) generated with tailored resume drafts.`
        );
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Copilot scan failed.");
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
      setError(err instanceof Error ? err.message : "Failed to update notification.");
    } finally {
      setBusy(false);
    }
  }

  function handleDownloadResume(item: CopilotNotificationItem) {
    const blob = new Blob([item.tailored_resume_md], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${item.company.replace(/[^a-z0-9]+/gi, "_")}_tailored_resume.md`;
    a.click();
    URL.revokeObjectURL(url);
  }

  function handleLoadSampleDrop() {
    setSimCompany("BharatAI Labs");
    setSimRole("AI & FastAPI Engineer");
    setSimDesc("Looking for Python, SQL, FastAPI, Docker, and Git.");
  }

  const appliedCount = notifications.filter((n) => n.status === "applied").length;
  const pendingCount = notifications.filter((n) => n.status === "unread_pending").length;

  return (
    <div>
      {/* Hero Banner matched to X Hiring Theme */}
      <section className="card autopilot-banner" aria-labelledby="copilot-profile-heading">
        <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "1rem", alignItems: "center" }}>
          <div style={{ maxWidth: "680px" }}>
            <span
              className="pill"
              style={{
                background: "#facc15",
                color: "#0f172a",
                borderColor: "transparent",
                marginBottom: "0.65rem",
              }}
            >
              X Hiring Career Autopilot
            </span>
            <h2 id="copilot-profile-heading" style={{ margin: 0, fontSize: "1.85rem", lineHeight: 1.2 }}>
              Tell Us About You Once. Let Autopilot Handle Matching, Resumes &amp; Applications.
            </h2>
            <p className="muted" style={{ margin: "0.5rem 0 0", fontSize: "0.96rem" }}>
              Set your skills, job type, match threshold, and dream companies. Every time your skills grow or new openings arrive, X Hiring designs a tailored resume, applies in your tracker, and prepares your interview guide.
            </p>
          </div>

          <div style={{ display: "grid", gap: "0.55rem", minWidth: "210px" }}>
            <div className="pill" style={{ background: "rgba(16,185,129,0.22)", color: "#a7f3d0", borderColor: "transparent", justifyContent: "space-between", padding: "0.45rem 0.9rem" }}>
              <span>Applied Roles</span>
              <strong>{appliedCount}</strong>
            </div>
            <div className="pill" style={{ background: "rgba(244,63,142,0.25)", color: "#fbcfe8", borderColor: "transparent", justifyContent: "space-between", padding: "0.45rem 0.9rem" }}>
              <span>Pending Review</span>
              <strong>{pendingCount}</strong>
            </div>
            <button
              type="button"
              className="btn btn-secondary"
              style={{ width: "100%", fontSize: "0.82rem" }}
              onClick={() => setLiveWatcher((v) => !v)}
            >
              {liveWatcher ? "Live Watcher: ON" : "Live Watcher: OFF"}
            </button>
          </div>
        </div>
      </section>

      {/* Step 1: Clean 2-Card Editorial Profile & Precision Filters */}
      <form onSubmit={(e) => void handleSaveProfile(e)}>
        <div className="grid-2" style={{ alignItems: "start" }}>
          <section className="card copilot-card-purple copilot-form-group">
            <div>
              <span className="copilot-step-tag">Step 1A · Your Background</span>
              <h3 style={{ margin: 0 }}>Candidate Qualifications &amp; Skills</h3>
              <p className="muted" style={{ margin: "0.25rem 0 0", fontSize: "0.86rem" }}>
                Add your current skills and experience. Update anytime as you learn new tools.
              </p>
            </div>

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
                <label htmlFor="prof-degree">Qualification / Background</label>
                <input
                  id="prof-degree"
                  value={degree}
                  onChange={(e) => setDegree(e.target.value)}
                />
              </div>
            </div>

            <div>
              <label htmlFor="prof-grad">Experience / Graduation Year</label>
              <input
                id="prof-grad"
                value={graduationYear}
                onChange={(e) => setGraduationYear(e.target.value)}
                placeholder="e.g. 2026 or 2+ years"
              />
            </div>

            <div>
              <label htmlFor="prof-skills">Verified Skills &amp; Qualifications</label>
              <textarea
                id="prof-skills"
                rows={3}
                value={skillsInput}
                onChange={(e) => setSkillsInput(e.target.value)}
              />
              <div style={{ display: "flex", gap: "0.5rem", marginTop: "0.55rem", flexWrap: "wrap" }}>
                <input
                  aria-label="Add new qualification or skill"
                  style={{ flex: "1 1 200px" }}
                  value={newSkillAddon}
                  onChange={(e) => setNewSkillAddon(e.target.value)}
                  placeholder="Learned a new skill? Type e.g. Docker, AWS..."
                />
                <button
                  type="button"
                  className="btn btn-secondary"
                  disabled={busy || !newSkillAddon.trim()}
                  onClick={() => void handleAddSkillQualification()}
                >
                  + Add &amp; Auto-Match
                </button>
              </div>
            </div>

            <div>
              <label htmlFor="prof-projects">Key Projects / Work Impact Summary</label>
              <textarea
                id="prof-projects"
                rows={2}
                value={projectsSummary}
                onChange={(e) => setProjectsSummary(e.target.value)}
              />
            </div>

            {savedProfile && (
              <div>
                <span className="stat-label">
                  Active Canonical Skills ({savedProfile.recognized_skills.length})
                </span>
                <ul className="pill-list">
                  {savedProfile.recognized_skills.map((s) => (
                    <li key={s} className="pill pill-matched">
                      {s}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </section>

          <section className="card copilot-card-pink copilot-form-group">
            <div>
              <span
                className="copilot-step-tag"
                style={{ background: "rgba(244, 63, 142, 0.12)", color: "#db2777" }}
              >
                Step 1B · Precision Filters
              </span>
              <h3 style={{ margin: 0 }}>Target Job Filters &amp; Priority Companies</h3>
              <p className="muted" style={{ margin: "0.25rem 0 0", fontSize: "0.86rem" }}>
                Tell AI which roles to target, your minimum match score, and which companies to apply to first.
              </p>
            </div>

            <div>
              <label htmlFor="prof-mode">Automation Mode</label>
              <select
                id="prof-mode"
                value={automationMode}
                onChange={(e) => setAutomationMode(e.target.value as AutomationMode)}
              >
                <option value="full_autopilot">
                  Full Autopilot (Auto-Find, Auto-Tailor &amp; Auto-Apply)
                </option>
                <option value="review_first">
                  Review First (Generate Tailored Draft &amp; Wait for Approval)
                </option>
              </select>
            </div>

            <div>
              <label htmlFor="prof-priority">Priority / Dream Companies (Apply First)</label>
              <input
                id="prof-priority"
                value={priorityCompanies}
                onChange={(e) => setPriorityCompanies(e.target.value)}
                placeholder="e.g. CloudHarbor, VectorForge, PulseGrid"
              />
            </div>

            <div>
              <label htmlFor="prof-roles">Target Roles (What roles do you want?)</label>
              <input
                id="prof-roles"
                value={targetRoles}
                onChange={(e) => setTargetRoles(e.target.value)}
                placeholder="e.g. Backend Engineer, Data Analyst, AI Engineer"
              />
            </div>

            <div className="grid-2">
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
              <div>
                <label htmlFor="prof-exp">Job Type / Level</label>
                <select
                  id="prof-exp"
                  value={preferredExperienceLevel}
                  onChange={(e) => setPreferredExperienceLevel(e.target.value)}
                >
                  <option value="All">All Levels</option>
                  <option value="Intern">Intern</option>
                  <option value="Entry Level">Entry Level</option>
                  <option value="Junior">Junior</option>
                </select>
              </div>
            </div>

            <div>
              <label htmlFor="prof-min">Min Match Threshold % (Higher = More Selective)</label>
              <div style={{ display: "flex", gap: "0.45rem", alignItems: "center", flexWrap: "wrap" }}>
                <input
                  id="prof-min"
                  type="number"
                  min={0}
                  max={100}
                  style={{ flex: "1 1 110px" }}
                  value={minMatchScore}
                  onChange={(e) => setMinMatchScore(e.target.value)}
                />
                {["50", "70", "85"].map((preset) => (
                  <button
                    key={preset}
                    type="button"
                    className={`btn ${minMatchScore === preset ? "" : "btn-secondary"}`}
                    style={{ padding: "0.45rem 0.78rem", fontSize: "0.8rem" }}
                    onClick={() => setMinMatchScore(preset)}
                  >
                    {preset}%+
                  </button>
                ))}
              </div>
            </div>

            <div style={{ display: "flex", gap: "0.65rem", marginTop: "0.4rem", flexWrap: "wrap" }}>
              <button type="submit" className="btn" disabled={busy}>
                {busy ? "Running Autopilot..." : "Save Qualification Profile"}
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
          </section>
        </div>
      </form>

      {error && (
        <div role="alert" className="alert alert-error">
          {error}
        </div>
      )}
      {notice && <div className="alert alert-success">{notice}</div>}

      {/* Compact Demo Trigger Card */}
      <section className="card copilot-card-orange" aria-labelledby="sim-drop-heading" style={{ marginTop: "1rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.75rem", alignItems: "center" }}>
          <div>
            <span
              className="copilot-step-tag"
              style={{ background: "rgba(249, 115, 22, 0.14)", color: "#ea580c", marginBottom: "0.25rem" }}
            >
              Live Demo Trigger
            </span>
            <h3 id="sim-drop-heading" style={{ margin: 0 }}>
              Simulate New Incoming Opportunity
            </h3>
          </div>
          <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => {
                setShowSimDrop((s) => !s);
                if (!simCompany) handleLoadSampleDrop();
              }}
            >
              {showSimDrop ? "Hide Job Drop Form" : "Simulate New Job Drop"}
            </button>
          </div>
        </div>

        {showSimDrop && (
          <div style={{ marginTop: "1rem" }}>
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
                  placeholder="e.g. Junior Python & AI Engineer"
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
            <div style={{ display: "flex", gap: "0.65rem", marginTop: "0.85rem", flexWrap: "wrap" }}>
              <button
                type="button"
                className="btn"
                disabled={busy}
                onClick={() => void handleScan(true)}
              >
                Drop Opportunity &amp; Auto-Tailor Resume
              </button>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={handleLoadSampleDrop}
              >
                Fill Sample Job
              </button>
            </div>
          </div>
        )}
      </section>

      {/* Step 2: Clean Opportunity Alerts & A4 Tailored Resume Feed */}
      <section className="card" aria-labelledby="notif-inbox-heading">
        <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem", alignItems: "center", marginBottom: "1rem" }}>
          <div>
            <span className="copilot-step-tag">Step 2 · Automated Results</span>
            <h3 id="notif-inbox-heading" style={{ margin: 0 }}>
              Matched Alerts &amp; Tailored Resumes ({notifications.length})
            </h3>
          </div>
        </div>

        {notifications.length === 0 ? (
          <p className="muted">
            No alerts yet. Click <strong>Save Qualification Profile</strong> above to run Autopilot matching immediately.
          </p>
        ) : (
          <div style={{ display: "grid", gap: "1rem" }}>
            {notifications.map((item) => (
              <article key={item.id} className="copilot-alert-card">
                <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.75rem", alignItems: "flex-start" }}>
                  <div>
                    <strong style={{ fontSize: "1.06rem" }}>
                      {item.role} — {item.company}
                    </strong>
                    <p className="muted" style={{ margin: "0.25rem 0 0", fontSize: "0.88rem" }}>
                      {item.message}
                    </p>
                  </div>
                  <div style={{ display: "flex", gap: "0.45rem", alignItems: "center", flexWrap: "wrap" }}>
                    {item.is_priority_company && (
                      <span className="pill" style={{ background: "#fde047", color: "#0f172a", borderColor: "transparent" }}>
                        Priority Company
                      </span>
                    )}
                    <span className="pill pill-matched">{item.match_score}% Match</span>
                    <span className={`pill ${item.status === "applied" ? "pill-matched" : "pill-accent"}`}>
                      {item.status === "applied" ? "Applied" : item.status}
                    </span>
                  </div>
                </div>

                <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginTop: "0.9rem" }}>
                  <button
                    type="button"
                    className="btn"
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
                    Prepare Interview →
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
                    onClick={() => handleDownloadResume(item)}
                  >
                    Download (.md)
                  </button>
                  {item.status === "unread_pending" && (
                    <>
                      <button
                        type="button"
                        className="btn"
                        disabled={busy}
                        onClick={() => void handleDecision(item.id, "apply")}
                      >
                        Approve &amp; Apply
                      </button>
                      <button
                        type="button"
                        className="btn btn-secondary"
                        disabled={busy}
                        onClick={() => void handleDecision(item.id, "dismiss")}
                      >
                        Dismiss
                      </button>
                    </>
                  )}
                </div>

                {expandedId === item.id && (
                  <div className="resume-sheet" aria-label={`Tailored resume for ${item.company}`}>
                    <div className="resume-sheet-header">
                      <div>
                        <strong style={{ fontSize: "1.12rem" }}>{fullName}</strong>
                        <div style={{ color: "#475569", fontSize: "0.84rem" }}>
                          {degree} ({graduationYear}) · Tailored for {item.role} @ {item.company}
                        </div>
                      </div>
                      <span className="pill pill-matched">{item.match_score}% Skill Fit</span>
                    </div>

                    <h4>Tailored Summary</h4>
                    <p style={{ margin: "0.25rem 0" }}>
                      {degree} candidate aligned to {item.role} at {item.company}, bringing verified hands-on experience in{" "}
                      {item.matched_skills.join(", ") || "core technical skills"}.
                    </p>

                    <h4>Role-Matched Skills</h4>
                    <ul className="pill-list">
                      {item.matched_skills.map((s) => (
                        <li key={s} className="pill pill-matched">{s}</li>
                      ))}
                    </ul>

                    <h4>Selected Project &amp; Work Evidence</h4>
                    <p style={{ margin: "0.25rem 0" }}>{projectsSummary}</p>

                    {item.missing_skills.length > 0 && (
                      <>
                        <h4>Honest Upskilling Focus</h4>
                        <p style={{ margin: "0.25rem 0", color: "#475569" }}>
                          Currently building practical projects in: {item.missing_skills.join(", ")}.
                        </p>
                      </>
                    )}

                    <div style={{ marginTop: "0.85rem" }}>
                      <button
                        type="button"
                        className="btn btn-secondary"
                        style={{ padding: "0.35rem 0.75rem", fontSize: "0.78rem" }}
                        onClick={() =>
                          setRawMdOpen((prev) => ({
                            ...prev,
                            [item.id]: !prev[item.id],
                          }))
                        }
                      >
                        {rawMdOpen[item.id] ? "Hide Raw Markdown" : "View Raw Markdown"}
                      </button>
                    </div>

                    {rawMdOpen[item.id] && (
                      <pre className="code-preview" style={{ marginTop: "0.65rem" }}>
                        {item.tailored_resume_md}
                      </pre>
                    )}
                  </div>
                )}
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
