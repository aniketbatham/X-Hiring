import { useEffect, useState, type FormEvent } from "react";
import { fetchApplications, generateInterviewPrep } from "../api";
import type { ApplicationItem, InterviewPrepResponse } from "../types";

export interface InterviewSeed {
  company: string;
  role: string;
  matched_skills: string[];
  missing_skills: string[];
  projects_summary: string;
}

interface InterviewCoachProps {
  seed: InterviewSeed | null;
}

export function InterviewCoach({ seed }: InterviewCoachProps) {
  const [company, setCompany] = useState(seed?.company ?? "VectorForge AI (Demo)");
  const [role, setRole] = useState(seed?.role ?? "AI Engineer Intern");
  const [matchedText, setMatchedText] = useState(
    seed?.matched_skills.join(", ") ?? "python, sql, machine_learning"
  );
  const [missingText, setMissingText] = useState(
    seed?.missing_skills.join(", ") ?? "llm, docker"
  );
  const [projectsSummary, setProjectsSummary] = useState(
    seed?.projects_summary ?? "FastAPI + SQLite career intelligence app"
  );

  const [trackedApps, setTrackedApps] = useState<ApplicationItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [prep, setPrep] = useState<InterviewPrepResponse | null>(null);
  const [revealedAnswers, setRevealedAnswers] = useState<Record<number, boolean>>({});
  const [confidentMap, setConfidentMap] = useState<Record<number, boolean>>({});
  const [practiceNotes, setPracticeNotes] = useState<Record<number, string>>({});

  useEffect(() => {
    let active = true;
    fetchApplications()
      .then((res) => {
        if (!active || !res || !Array.isArray(res.items)) return;
        setTrackedApps(res.items);
      })
      .catch(() => {
        // Optional quick-picker
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!seed) return;
    setCompany(seed.company);
    setRole(seed.role);
    setMatchedText(seed.matched_skills.join(", "));
    setMissingText(seed.missing_skills.join(", "));
    setProjectsSummary(seed.projects_summary);
  }, [seed]);

  function handleSelectTracked(appItem: ApplicationItem) {
    setCompany(appItem.company);
    setRole(appItem.role);
    setError(null);
  }

  async function handleGenerate(event: FormEvent) {
    event.preventDefault();
    setError(null);
    if (!company.trim() || !role.trim()) {
      setError("Company and role are required.");
      return;
    }
    const splitSkills = (raw: string) =>
      raw
        .split(",")
        .map((s) => s.trim().toLowerCase())
        .filter(Boolean);

    setLoading(true);
    setRevealedAnswers({});
    setConfidentMap({});
    try {
      const resp = await generateInterviewPrep({
        company: company.trim(),
        role: role.trim(),
        matched_skills: splitSkills(matchedText),
        missing_skills: splitSkills(missingText),
        projects_summary: projectsSummary.trim(),
      });
      setPrep(resp);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to generate interview prep."
      );
    } finally {
      setLoading(false);
    }
  }

  const totalQs = prep?.technical_questions.length ?? 0;
  const readyQs = prep
    ? prep.technical_questions.filter((_, i) => Boolean(confidentMap[i])).length
    : 0;
  const readinessPct = totalQs > 0 ? Math.round((readyQs / totalQs) * 100) : 0;

  return (
    <div>
      <section className="card hero-card" aria-labelledby="coach-heading">
        <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}>
          <div>
            <h2 id="coach-heading" style={{ margin: 0 }}>
              Interview &amp; Confidence Coach
            </h2>
            <p className="muted" style={{ margin: "0.3rem 0 0" }}>
              Practice company-specific technical questions, enhance core knowledge, and build calm interview confidence.
            </p>
          </div>
          <span className="pill pill-accent">Technical + Knowledge + Communication</span>
        </div>

        {trackedApps.length > 0 && (
          <div style={{ marginTop: "0.95rem" }}>
            <span className="stat-label">Quick-Load From Your Applied / Tracked Jobs:</span>
            <div style={{ display: "flex", gap: "0.45rem", flexWrap: "wrap", marginTop: "0.4rem" }}>
              {trackedApps.slice(0, 6).map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => handleSelectTracked(item)}
                >
                  {item.role} @ {item.company} ({item.status})
                </button>
              ))}
            </div>
          </div>
        )}

        <form onSubmit={(e) => void handleGenerate(e)} style={{ marginTop: "1rem" }}>
          <div className="grid-2">
            <div>
              <label htmlFor="coach-company">Target Company</label>
              <input
                id="coach-company"
                value={company}
                onChange={(e) => setCompany(e.target.value)}
              />
            </div>
            <div>
              <label htmlFor="coach-role">Target Role</label>
              <input
                id="coach-role"
                value={role}
                onChange={(e) => setRole(e.target.value)}
              />
            </div>
            <div>
              <label htmlFor="coach-matched">Your Matched Skills</label>
              <input
                id="coach-matched"
                value={matchedText}
                onChange={(e) => setMatchedText(e.target.value)}
              />
            </div>
            <div>
              <label htmlFor="coach-missing">Missing / Gap Skills to Prep</label>
              <input
                id="coach-missing"
                value={missingText}
                onChange={(e) => setMissingText(e.target.value)}
              />
            </div>
          </div>

          <div style={{ marginTop: "0.85rem" }}>
            <label htmlFor="coach-projects">Project Reference for STAR Stories</label>
            <input
              id="coach-projects"
              value={projectsSummary}
              onChange={(e) => setProjectsSummary(e.target.value)}
            />
          </div>

          <div style={{ marginTop: "1rem" }}>
            <button type="submit" className="btn" disabled={loading}>
              {loading ? "Preparing Session..." : "Generate Interview Prep"}
            </button>
          </div>
        </form>

        {error && (
          <div role="alert" className="alert alert-error">
            {error}
          </div>
        )}
      </section>

      {prep && (
        <>
          <section className="card">
            <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.75rem", alignItems: "center" }}>
              <div>
                <h3 style={{ margin: 0 }}>
                  {prep.role} @ {prep.company}
                </h3>
                {prep.company_overview && (
                  <p style={{ margin: "0.25rem 0 0", fontSize: "0.88rem" }}>
                    <strong>Company Overview:</strong> {prep.company_overview}
                  </p>
                )}
                {prep.hiring_focus && (
                  <p className="muted" style={{ margin: "0.2rem 0 0", fontSize: "0.85rem" }}>
                    <strong>Hiring Focus:</strong> {prep.hiring_focus}
                  </p>
                )}
                <p className="muted" style={{ fontSize: "0.82rem", margin: "0.25rem 0 0" }}>
                  {prep.disclaimer}
                </p>
              </div>
              <span className="pill">
                {prep.mode === "gemini"
                  ? `Gemini (${prep.model ?? "live"})`
                  : "Offline Coach"}
              </span>
            </div>

            <div style={{ marginTop: "0.9rem" }}>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.85rem", marginBottom: "0.3rem" }}>
                <strong>Session Confidence Progress</strong>
                <span>{readyQs}/{totalQs} questions marked confident ({readinessPct}%)</span>
              </div>
              <div className="progress-track">
                <div className="progress-fill" style={{ width: `${readinessPct}%` }} />
              </div>
            </div>
          </section>

          <section className="card" aria-labelledby="tech-q-heading">
            <h3 id="tech-q-heading">
              Technical Practice Questions ({prep.technical_questions.length})
            </h3>
            <div style={{ display: "grid", gap: "0.9rem" }}>
              {prep.technical_questions.map((q, idx) => (
                <article key={`${q.topic}-${idx}`} className="stat-box">
                  <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}>
                    <span className="pill">{q.topic}</span>
                    <div style={{ display: "flex", gap: "0.45rem", flexWrap: "wrap" }}>
                      <button
                        type="button"
                        className={`btn ${confidentMap[idx] ? "" : "btn-secondary"}`}
                        onClick={() =>
                          setConfidentMap((prev) => ({
                            ...prev,
                            [idx]: !prev[idx],
                          }))
                        }
                      >
                        {confidentMap[idx] ? "Confident" : "Mark Confident"}
                      </button>
                      <button
                        type="button"
                        className="btn btn-secondary"
                        onClick={() =>
                          setRevealedAnswers((prev) => ({
                            ...prev,
                            [idx]: !prev[idx],
                          }))
                        }
                      >
                        {revealedAnswers[idx] ? "Hide Key Points" : "Show Key Points"}
                      </button>
                    </div>
                  </div>
                  <strong style={{ marginTop: "0.4rem" }}>{q.question}</strong>
                  <span className="muted" style={{ fontSize: "0.85rem" }}>
                    Why asked: {q.why_asked}
                  </span>
                  <textarea
                    rows={3}
                    placeholder="Draft your spoken answer outline here to practice clarity..."
                    value={practiceNotes[idx] ?? ""}
                    onChange={(e) =>
                      setPracticeNotes((prev) => ({
                        ...prev,
                        [idx]: e.target.value,
                      }))
                    }
                    style={{ marginTop: "0.45rem" }}
                  />
                  {revealedAnswers[idx] && (
                    <ul style={{ margin: "0.4rem 0 0", paddingLeft: "1.1rem" }}>
                      {q.key_points.map((pt) => (
                        <li key={pt}>{pt}</li>
                      ))}
                    </ul>
                  )}
                </article>
              ))}
            </div>
          </section>

          <section className="card">
            <div className="grid-2">
              <div>
                <h3>Knowledge Boosters</h3>
                <div style={{ display: "grid", gap: "0.65rem" }}>
                  {prep.knowledge_boosters.map((kb) => (
                    <div key={kb.concept} className="stat-box">
                      <strong>{kb.concept}</strong>
                      <span>{kb.summary}</span>
                      <span className="muted" style={{ fontSize: "0.84rem" }}>
                        Drill: {kb.quick_example}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <h3>Communication &amp; Confidence Tips</h3>
                <div style={{ display: "grid", gap: "0.65rem" }}>
                  {prep.communication_tips.map((tip) => (
                    <div key={tip.title} className="stat-box">
                      <strong>{tip.title}</strong>
                      <span>{tip.tip}</span>
                      <span className="muted" style={{ fontSize: "0.84rem" }}>
                        Try saying: &ldquo;{tip.sample_phrase}&rdquo;
                      </span>
                    </div>
                  ))}
                </div>

                <h4 style={{ marginTop: "1rem" }}>Confidence Checklist</h4>
                <ul>
                  {prep.confidence_checklist.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </div>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
