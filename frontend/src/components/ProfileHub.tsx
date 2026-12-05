import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import {
  loginDemoProfile,
  loginProfile,
  registerProfile,
  setStoredAuthToken,
  updateMyProfile,
} from "../api";
import type { AutomationMode, UserProfile } from "../types";

interface ProfileHubProps {
  user: UserProfile | null;
  onAuthSuccess: (user: UserProfile, token?: string) => void;
  onLogout: () => void;
  onProfileUpdated: (user: UserProfile) => void;
  resumeText: string;
}

const AVATAR_COLORS = ["#6d28d9", "#0f766e", "#1d4ed8", "#be123c", "#b45309", "#15803d"];

function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "XH";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export function ProfileHub({
  user,
  onAuthSuccess,
  onLogout,
  onProfileUpdated,
  resumeText,
}: ProfileHubProps) {
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [regName, setRegName] = useState("");
  const [regHeadline, setRegHeadline] = useState("");
  const [regDegree, setRegDegree] = useState("");
  const [regGradYear, setRegGradYear] = useState("2026");
  const [regSkills, setRegSkills] = useState("Python, FastAPI, React, TypeScript, SQL");
  const [authBusy, setAuthBusy] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);

  // Edit profile form state
  const [fullName, setFullName] = useState("");
  const [headline, setHeadline] = useState("");
  const [degree, setDegree] = useState("");
  const [graduationYear, setGraduationYear] = useState("");
  const [location, setLocation] = useState("All");
  const [bio, setBio] = useState("");
  const [skillsText, setSkillsText] = useState("");
  const [targetRoles, setTargetRoles] = useState("");
  const [projectsSummary, setProjectsSummary] = useState("");
  const [minMatchScore, setMinMatchScore] = useState(50);
  const [automationMode, setAutomationMode] = useState<AutomationMode>("review_first");
  const [portfolioUrl, setPortfolioUrl] = useState("");
  const [githubUrl, setGithubUrl] = useState("");
  const [linkedinUrl, setLinkedinUrl] = useState("");
  const [avatarColor, setAvatarColor] = useState("#6d28d9");
  const [saveBusy, setSaveBusy] = useState(false);
  const [saveNotice, setSaveNotice] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    setFullName(user.full_name);
    setHeadline(user.headline);
    setDegree(user.degree);
    setGraduationYear(user.graduation_year);
    setLocation(user.location || "All");
    setBio(user.bio);
    setSkillsText(user.skills.join(", "));
    setTargetRoles(user.target_roles);
    setProjectsSummary(user.projects_summary);
    setMinMatchScore(user.min_match_score);
    setAutomationMode(user.automation_mode);
    setPortfolioUrl(user.portfolio_url);
    setGithubUrl(user.github_url);
    setLinkedinUrl(user.linkedin_url);
    setAvatarColor(user.avatar_color || "#6d28d9");
  }, [user]);

  async function handleAuthSubmit(event: FormEvent) {
    event.preventDefault();
    setAuthError(null);
    setAuthBusy(true);
    try {
      const res =
        authMode === "login"
          ? await loginProfile({ email, password })
          : await registerProfile({
              email,
              password,
              full_name: regName,
              headline: regHeadline,
              degree: regDegree,
              graduation_year: regGradYear,
              skills: regSkills
                .split(",")
                .map((s) => s.trim())
                .filter(Boolean),
            });
      setStoredAuthToken(res.token);
      onAuthSuccess(res.user, res.token);
      setPassword("");
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setAuthBusy(false);
    }
  }

  async function handleDemoSignIn() {
    setAuthError(null);
    setAuthBusy(true);
    try {
      const res = await loginDemoProfile();
      setStoredAuthToken(res.token);
      onAuthSuccess(res.user, res.token);
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Failed to load demo profile.");
    } finally {
      setAuthBusy(false);
    }
  }

  async function handleSaveProfile(event: FormEvent) {
    event.preventDefault();
    setSaveBusy(true);
    setSaveError(null);
    setSaveNotice(null);
    try {
      const parsedSkills = skillsText
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      const updated = await updateMyProfile({
        full_name: fullName,
        headline,
        degree,
        graduation_year: graduationYear,
        location,
        bio,
        skills: parsedSkills,
        target_roles: targetRoles,
        projects_summary: projectsSummary,
        min_match_score: Number(minMatchScore) || 50,
        automation_mode: automationMode,
        portfolio_url: portfolioUrl,
        github_url: githubUrl,
        linkedin_url: linkedinUrl,
        avatar_color: avatarColor,
      });
      onProfileUpdated(updated);
      setSaveNotice("Profile saved and synced with Smart Copilot & Application Tracker.");
    } catch (err) {
      setSaveError(err instanceof Error ? err.message : "Failed to save profile.");
    } finally {
      setSaveBusy(false);
    }
  }

  function handleImportFromResume() {
    if (!resumeText.trim()) return;
    const merged = [skillsText.trim(), resumeText.slice(0, 600)].filter(Boolean).join(", ");
    setSkillsText(merged);
    setSaveNotice("Added resume text into skills field — click Save Profile to extract canonical skills.");
  }

  if (!user) {
    return (
      <section className="stack-lg">
        <div className="card">
          <div className="card-header">
            <div>
              <h2>Candidate Profile & Account</h2>
              <p className="muted">
                Sign in or create your personal X Hiring profile to isolate your applications,
                missions, and Smart Copilot preferences.
              </p>
            </div>
            <button
              type="button"
              className="btn btn-secondary"
              disabled={authBusy}
              onClick={handleDemoSignIn}
            >
              1-Click Demo Profile
            </button>
          </div>

          <div className="action-row" style={{ marginBottom: "1rem" }}>
            <button
              type="button"
              className={`btn ${authMode === "login" ? "btn-primary" : "btn-secondary"}`}
              onClick={() => {
                setAuthMode("login");
                setAuthError(null);
              }}
            >
              Sign In
            </button>
            <button
              type="button"
              className={`btn ${authMode === "register" ? "btn-primary" : "btn-secondary"}`}
              onClick={() => {
                setAuthMode("register");
                setAuthError(null);
              }}
            >
              Create Account
            </button>
          </div>

          {authError && <div className="banner banner-error">{authError}</div>}

          <form className="stack-md" onSubmit={handleAuthSubmit}>
            <div className="grid-2">
              <label className="field">
                <span>Email</span>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@university.edu"
                />
              </label>
              <label className="field">
                <span>Password</span>
                <input
                  type="password"
                  required
                  minLength={6}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="At least 6 characters"
                />
              </label>
            </div>

            {authMode === "register" && (
              <>
                <div className="grid-2">
                  <label className="field">
                    <span>Full Name</span>
                    <input
                      type="text"
                      required
                      value={regName}
                      onChange={(e) => setRegName(e.target.value)}
                      placeholder="Aniket Batham"
                    />
                  </label>
                  <label className="field">
                    <span>Headline</span>
                    <input
                      type="text"
                      value={regHeadline}
                      onChange={(e) => setRegHeadline(e.target.value)}
                      placeholder="CS Senior • AI & Full-Stack"
                    />
                  </label>
                </div>
                <div className="grid-2">
                  <label className="field">
                    <span>Degree</span>
                    <input
                      type="text"
                      value={regDegree}
                      onChange={(e) => setRegDegree(e.target.value)}
                      placeholder="B.S. Computer Science"
                    />
                  </label>
                  <label className="field">
                    <span>Graduation Year</span>
                    <input
                      type="text"
                      value={regGradYear}
                      onChange={(e) => setRegGradYear(e.target.value)}
                      placeholder="2026"
                    />
                  </label>
                </div>
                <label className="field">
                  <span>Core Skills (comma-separated)</span>
                  <input
                    type="text"
                    value={regSkills}
                    onChange={(e) => setRegSkills(e.target.value)}
                    placeholder="Python, FastAPI, React, TypeScript, SQL"
                  />
                </label>
              </>
            )}

            <div className="action-row">
              <button type="submit" className="btn btn-primary" disabled={authBusy}>
                {authBusy
                  ? "Please wait..."
                  : authMode === "login"
                    ? "Sign In to Profile"
                    : "Create My Profile"}
              </button>
            </div>
          </form>
        </div>
      </section>
    );
  }

  return (
    <section className="stack-lg">
      <div className="card">
        <div className="profile-banner">
          <div className="profile-banner-main">
            <div
              className="profile-avatar-lg"
              style={{ backgroundColor: avatarColor }}
              aria-hidden="true"
            >
              {getInitials(user.full_name)}
            </div>
            <div style={{ minWidth: 0 }}>
              <h2 style={{ margin: 0 }}>{user.full_name}</h2>
              <p className="muted" style={{ margin: "0.2rem 0" }}>
                {user.headline || "Candidate on X Hiring"} · {user.email}
              </p>
              <div className="chip-row">
                {user.degree && <span className="pill">{user.degree}</span>}
                {user.graduation_year && <span className="pill">Class of {user.graduation_year}</span>}
                <span className="pill">{user.location || "All"}</span>
              </div>
            </div>
          </div>
          <button type="button" className="btn btn-secondary" onClick={onLogout}>
            Sign Out
          </button>
        </div>

        <div className="stats-grid" style={{ marginTop: "1.1rem" }}>
          <div className="stat-box">
            <span className="stat-label">Applications</span>
            <strong className="stat-value">{user.stats.applications_count}</strong>
          </div>
          <div className="stat-box">
            <span className="stat-label">Interviewing</span>
            <strong className="stat-value">{user.stats.interviewing_count}</strong>
          </div>
          <div className="stat-box">
            <span className="stat-label">Offers</span>
            <strong className="stat-value">{user.stats.offers_count}</strong>
          </div>
          <div className="stat-box">
            <span className="stat-label">Missions</span>
            <strong className="stat-value">{user.stats.missions_count}</strong>
          </div>
          <div className="stat-box">
            <span className="stat-label">Copilot Alerts</span>
            <strong className="stat-value">{user.stats.unread_notifications}</strong>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h3>Edit Profile & Career Preferences</h3>
            <p className="muted">
              Changes sync automatically with Smart Copilot and your personal workspace.
            </p>
          </div>
          {resumeText.trim().length > 0 && (
            <button
              type="button"
              className="btn btn-secondary"
              onClick={handleImportFromResume}
            >
              Sync Skills from Resume
            </button>
          )}
        </div>

        {saveError && <div className="banner banner-error">{saveError}</div>}
        {saveNotice && <div className="banner banner-info">{saveNotice}</div>}

        <form className="stack-md" onSubmit={handleSaveProfile}>
          <div className="grid-2">
            <label className="field">
              <span>Full Name</span>
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
              />
            </label>
            <label className="field">
              <span>Headline</span>
              <input
                type="text"
                value={headline}
                onChange={(e) => setHeadline(e.target.value)}
                placeholder="CS Senior • AI & Backend"
              />
            </label>
          </div>

          <div className="grid-2">
            <label className="field">
              <span>Degree</span>
              <input
                type="text"
                value={degree}
                onChange={(e) => setDegree(e.target.value)}
                placeholder="B.S. Computer Science"
              />
            </label>
            <label className="field">
              <span>Graduation Year</span>
              <input
                type="text"
                value={graduationYear}
                onChange={(e) => setGraduationYear(e.target.value)}
                placeholder="2026"
              />
            </label>
          </div>

          <div className="grid-2">
            <label className="field">
              <span>Preferred Location</span>
              <select value={location} onChange={(e) => setLocation(e.target.value)}>
                <option value="All">All Locations</option>
                <option value="Remote">Remote</option>
                <option value="San Francisco">San Francisco</option>
                <option value="New York">New York</option>
                <option value="Seattle">Seattle</option>
                <option value="Austin">Austin</option>
              </select>
            </label>
            <label className="field">
              <span>Target Roles</span>
              <input
                type="text"
                value={targetRoles}
                onChange={(e) => setTargetRoles(e.target.value)}
                placeholder="AI Engineer Intern, Backend Developer"
              />
            </label>
          </div>

          <div className="grid-2">
            <label className="field">
              <span>Min Copilot Match Score (%)</span>
              <input
                type="number"
                min={0}
                max={100}
                value={minMatchScore}
                onChange={(e) => setMinMatchScore(Number(e.target.value))}
              />
            </label>
            <label className="field">
              <span>Copilot Automation Mode</span>
              <select
                value={automationMode}
                onChange={(e) => setAutomationMode(e.target.value as AutomationMode)}
              >
                <option value="review_first">Review First (Ask before applying)</option>
                <option value="full_autopilot">Full Autopilot (Auto-tailor & apply)</option>
              </select>
            </label>
          </div>

          <label className="field">
            <span>Skills (comma-separated — canonicalized deterministically on save)</span>
            <input
              type="text"
              value={skillsText}
              onChange={(e) => setSkillsText(e.target.value)}
              placeholder="Python, FastAPI, React, TypeScript, SQL, Docker"
            />
          </label>

          {user.skills.length > 0 && (
            <div className="chip-row">
              {user.skills.map((skill) => (
                <span key={skill} className="chip chip-matched">
                  {skill}
                </span>
              ))}
            </div>
          )}

          <label className="field">
            <span>Bio</span>
            <textarea
              rows={2}
              value={bio}
              onChange={(e) => setBio(e.target.value)}
              placeholder="Short candidate summary..."
            />
          </label>

          <label className="field">
            <span>Key Projects Summary</span>
            <textarea
              rows={3}
              value={projectsSummary}
              onChange={(e) => setProjectsSummary(e.target.value)}
              placeholder="Highlight 1-2 measurable technical projects..."
            />
          </label>

          <div className="grid-2">
            <label className="field">
              <span>GitHub URL</span>
              <input
                type="url"
                value={githubUrl}
                onChange={(e) => setGithubUrl(e.target.value)}
                placeholder="https://github.com/username"
              />
            </label>
            <label className="field">
              <span>LinkedIn URL</span>
              <input
                type="url"
                value={linkedinUrl}
                onChange={(e) => setLinkedinUrl(e.target.value)}
                placeholder="https://linkedin.com/in/username"
              />
            </label>
          </div>

          <div className="grid-2">
            <label className="field">
              <span>Portfolio URL</span>
              <input
                type="url"
                value={portfolioUrl}
                onChange={(e) => setPortfolioUrl(e.target.value)}
                placeholder="https://yourportfolio.dev"
              />
            </label>
            <div className="field">
              <span>Avatar Accent Color</span>
              <div className="action-row" style={{ marginTop: "0.25rem" }}>
                {AVATAR_COLORS.map((color) => (
                  <button
                    key={color}
                    type="button"
                    aria-label={`Select color ${color}`}
                    className={`color-dot ${avatarColor === color ? "color-dot-active" : ""}`}
                    style={{ backgroundColor: color }}
                    onClick={() => setAvatarColor(color)}
                  />
                ))}
              </div>
            </div>
          </div>

          <div className="action-row">
            <button type="submit" className="btn btn-primary" disabled={saveBusy}>
              {saveBusy ? "Saving..." : "Save Profile"}
            </button>
          </div>
        </form>
      </div>
    </section>
  );
}
