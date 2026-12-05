import { useState, type FormEvent } from "react";
import { createApplication, rankOpportunities } from "../api";
import type { RankedOpportunity } from "../types";

interface OpportunityExplorerProps {
  initialResumeText: string;
  onSaved?: () => void;
}

const DEFAULT_RESUME = "Experienced with Python, SQL, Excel, Machine Learning and Git.";

export function OpportunityExplorer({
  initialResumeText,
  onSaved,
}: OpportunityExplorerProps) {
  const [resumeText, setResumeText] = useState(
    initialResumeText.trim() || DEFAULT_RESUME
  );
  const [mode, setMode] = useState<"standard" | "weighted">("weighted");
  const [location, setLocation] = useState("All");
  const [experienceLevel, setExperienceLevel] = useState("All");
  const [search, setSearch] = useState("");
  const [minScore, setMinScore] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [items, setItems] = useState<RankedOpportunity[] | null>(null);
  const [savedIds, setSavedIds] = useState<Record<string, boolean>>({});
  const [saveNotice, setSaveNotice] = useState<string | null>(null);

  async function handleRank(event?: FormEvent) {
    event?.preventDefault();
    setError(null);
    setSaveNotice(null);

    if (!resumeText.trim()) {
      setError("Please enter resume text to rank fictional demo opportunities.");
      return;
    }

    let parsedMinScore: number | undefined;
    if (minScore.trim() !== "") {
      const n = Number(minScore);
      if (!Number.isFinite(n) || n < 0 || n > 100) {
        setError("Minimum score filter must be between 0 and 100.");
        return;
      }
      parsedMinScore = n;
    }

    setLoading(true);
    try {
      const resp = await rankOpportunities({
        resume_text: resumeText,
        mode,
        location: location === "All" ? undefined : location,
        experience_level: experienceLevel === "All" ? undefined : experienceLevel,
        search: search.trim() || undefined,
        min_score: parsedMinScore,
      });
      setItems(resp.items);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to rank demo opportunities."
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleSave(item: RankedOpportunity) {
    setError(null);
    setSaveNotice(null);
    try {
      await createApplication({
        company: item.opportunity.company,
        role: item.opportunity.role,
        status: "Saved",
        match_score: item.match.score,
        notes: `Demo job (${item.opportunity.location}, ${item.opportunity.experience_level}). Missing: ${
          item.match.missing_skills.join(", ") || "none"
        }`,
      });
      setSavedIds((prev) => ({ ...prev, [item.opportunity.id]: true }));
      setSaveNotice(`Saved ${item.opportunity.role} at ${item.opportunity.company} to Application Tracker.`);
      onSaved?.();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to save opportunity to tracker."
      );
    }
  }

  return (
    <div>
      <section className="card" aria-labelledby="explorer-heading">
        <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}>
          <h2 id="explorer-heading" style={{ margin: 0 }}>
            Opportunity Explorer
          </h2>
          <span className="pill">Fictional Demo Jobs (Not Live Vacancies)</span>
        </div>

        <form onSubmit={(e) => void handleRank(e)} style={{ marginTop: "1rem" }}>
          <div>
            <label htmlFor="explorer-resume">Candidate Resume / Skills Text</label>
            <textarea
              id="explorer-resume"
              rows={3}
              value={resumeText}
              onChange={(e) => setResumeText(e.target.value)}
            />
          </div>

          <div className="grid-2" style={{ marginTop: "0.85rem" }}>
            <div>
              <label htmlFor="explorer-mode">Scoring Mode</label>
              <select
                id="explorer-mode"
                value={mode}
                onChange={(e) => setMode(e.target.value as "standard" | "weighted")}
              >
                <option value="weighted">Weighted Coverage (Skill Importance)</option>
                <option value="standard">Standard Coverage (Equal Weight)</option>
              </select>
            </div>
            <div>
              <label htmlFor="explorer-location">Location</label>
              <select
                id="explorer-location"
                value={location}
                onChange={(e) => setLocation(e.target.value)}
              >
                <option value="All">All Locations</option>
                <option value="Remote">Remote</option>
                <option value="Bengaluru">Bengaluru</option>
                <option value="Hyderabad">Hyderabad</option>
                <option value="Austin">Austin</option>
              </select>
            </div>
            <div>
              <label htmlFor="explorer-exp">Experience Level</label>
              <select
                id="explorer-exp"
                value={experienceLevel}
                onChange={(e) => setExperienceLevel(e.target.value)}
              >
                <option value="All">All Levels</option>
                <option value="Intern">Intern</option>
                <option value="Entry Level">Entry Level</option>
                <option value="Junior">Junior</option>
              </select>
            </div>
            <div>
              <label htmlFor="explorer-min-score">Min Score %</label>
              <input
                id="explorer-min-score"
                type="number"
                min={0}
                max={100}
                value={minScore}
                onChange={(e) => setMinScore(e.target.value)}
                placeholder="e.g. 40"
              />
            </div>
          </div>

          <div style={{ marginTop: "0.85rem" }}>
            <label htmlFor="explorer-search">Keyword Filter</label>
            <input
              id="explorer-search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter by skill, role, or demo company..."
            />
          </div>

          <div style={{ marginTop: "1rem" }}>
            <button type="submit" className="btn" disabled={loading}>
              {loading ? "Ranking..." : "Rank Demo Opportunities"}
            </button>
          </div>
        </form>

        {error && (
          <div role="alert" className="alert alert-error">
            {error}
          </div>
        )}
        {saveNotice && (
          <div className="alert" style={{ background: "var(--success-bg)", color: "var(--success-text)" }}>
            {saveNotice}
          </div>
        )}
      </section>

      {items && (
        <section className="card" aria-labelledby="ranked-results-heading">
          <h3 id="ranked-results-heading">
            Ranked Fictional Demo Opportunities ({items.length})
          </h3>
          {items.length === 0 ? (
            <p className="muted">No demo roles matched your current filters.</p>
          ) : (
            <div style={{ display: "grid", gap: "0.9rem" }}>
              {items.map(({ opportunity, match }) => (
                <article
                  key={opportunity.id}
                  style={{
                    border: "1px solid var(--border)",
                    borderRadius: "10px",
                    padding: "1rem",
                    background: "var(--surface-muted)",
                  }}
                >
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "flex-start",
                      gap: "1rem",
                      flexWrap: "wrap",
                    }}
                  >
                    <div style={{ flex: "1 1 200px", minWidth: 0 }}>
                      <h4 style={{ margin: 0 }}>
                        {opportunity.role} — {opportunity.company}
                      </h4>
                      <p className="muted" style={{ margin: "0.2rem 0", fontSize: "0.88rem" }}>
                        {opportunity.location} · {opportunity.experience_level} · Fictional Demo
                      </p>
                    </div>
                    <div style={{ textAlign: "right", flexShrink: 0 }}>
                      <strong style={{ fontSize: "1.4rem", color: "var(--primary)" }}>
                        {match.score !== null ? `${match.score}%` : "N/A"}
                      </strong>
                      <div className="muted" style={{ fontSize: "0.8rem" }}>
                        {match.mode} coverage
                      </div>
                    </div>
                  </div>

                  <p style={{ margin: "0.5rem 0" }}>{opportunity.description}</p>
                  <p className="muted" style={{ margin: "0.35rem 0", fontSize: "0.85rem" }}>
                    {match.explanation}
                  </p>

                  <ul className="pill-list" style={{ marginBottom: "0.75rem" }}>
                    {match.contributions.map((c) => (
                      <li
                        key={c.skill}
                        className={`pill ${c.matched ? "pill-matched" : "pill-missing"}`}
                      >
                        {c.skill} (w={c.weight}
                        {c.matched ? `, +${c.contribution}%` : ", missing"})
                      </li>
                    ))}
                  </ul>

                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => void handleSave({ opportunity, match })}
                    disabled={Boolean(savedIds[opportunity.id])}
                  >
                    {savedIds[opportunity.id] ? "Saved to Tracker" : "Save to Tracker"}
                  </button>
                </article>
              ))}
            </div>
          )}
        </section>
      )}
    </div>
  );
}
