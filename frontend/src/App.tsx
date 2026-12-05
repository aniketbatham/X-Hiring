import { useEffect, useState, type ChangeEvent, type FormEvent } from "react";
import {
  analyzeMatch,
  extractResumePdf,
  generateCareerAdvice,
} from "./api";
import { ApplicationTracker } from "./components/ApplicationTracker";
import { IntelligenceLab } from "./components/IntelligenceLab";
import { InterviewCoach, type InterviewSeed } from "./components/InterviewCoach";
import { MissionControl } from "./components/MissionControl";
import { OpportunityExplorer } from "./components/OpportunityExplorer";
import { OverviewDashboard } from "./components/OverviewDashboard";
import { SmartCopilot } from "./components/SmartCopilot";
import type { CareerAdviceResponse, MatchResponse } from "./types";

const SAMPLE_RESUME = "Experienced with Python, SQL, Excel and Tableau.";
const SAMPLE_JD = "Required skills: Python, SQL, Excel, AWS and Docker.";

type TabKey =
  | "analyzer"
  | "overview"
  | "copilot"
  | "coach"
  | "explorer"
  | "mission"
  | "lab"
  | "tracker";

const TAB_META: Record<TabKey, { title: string; subtitle: string }> = {
  overview: {
    title: "Overview Dashboard",
    subtitle: "Live career metrics, Autopilot activity, and benchmark health",
  },
  analyzer: {
    title: "Resume Analyzer",
    subtitle: "Deterministic standard & weighted skill coverage + PDF parsing",
  },
  copilot: {
    title: "Smart Copilot",
    subtitle: "Automated opportunity matching, tailored resume design & auto-apply",
  },
  coach: {
    title: "Interview Coach",
    subtitle: "Company-specific technical drills, knowledge boosters & confidence tips",
  },
  explorer: {
    title: "Opportunity Explorer",
    subtitle: "Rank 13 fictional demo opportunities with filters & skill weights",
  },
  mission: {
    title: "Mission Control",
    subtitle: "Bounded 5-role agent workflow with explicit human approval",
  },
  lab: {
    title: "Intelligence Lab",
    subtitle: "28-case evaluation comparing keyword baseline vs context-aware rules",
  },
  tracker: {
    title: "Application Tracker",
    subtitle: "Persistent SQLite pipeline & stage analytics",
  },
};

function parseWeightInput(raw: string): Record<string, number> {
  const weights: Record<string, number> = {};
  for (const part of raw.split(",")) {
    const trimmed = part.trim();
    if (!trimmed) continue;
    const [skillPart, numPart] = trimmed.split(":");
    if (!skillPart || !numPart) {
      throw new Error(
        `Invalid weight entry '${trimmed}'. Use format like python:5, sql:3.`
      );
    }
    const weight = Number(numPart.trim());
    if (!Number.isFinite(weight) || weight <= 0) {
      throw new Error(`Weight for '${skillPart.trim()}' must be a positive number.`);
    }
    weights[skillPart.trim().toLowerCase()] = weight;
  }
  return weights;
}

export function App() {
  const [activeTab, setActiveTab] = useState<TabKey>("analyzer");
  const [theme, setTheme] = useState<"light" | "dark">("light");
  const [unreadAlerts, setUnreadAlerts] = useState<number>(0);
  const [interviewSeed, setInterviewSeed] = useState<InterviewSeed | null>(null);

  const [resumeText, setResumeText] = useState("");
  const [jobDescription, setJobDescription] = useState("");
  const [scoringMode, setScoringMode] = useState<"standard" | "weighted">("standard");
  const [weightsText, setWeightsText] = useState("python:5, sql:3, excel:2");
  const [loading, setLoading] = useState(false);
  const [pdfLoading, setPdfLoading] = useState(false);
  const [pdfMeta, setPdfMeta] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<MatchResponse | null>(null);
  const [objective, setObjective] = useState("Land an early-career software or data role");
  const [adviceLoading, setAdviceLoading] = useState(false);
  const [adviceError, setAdviceError] = useState<string | null>(null);
  const [advice, setAdvice] = useState<CareerAdviceResponse | null>(null);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
  }, [theme]);

  async function handlePdfUpload(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;
    setError(null);
    setPdfMeta(null);
    setPdfLoading(true);
    try {
      const extracted = await extractResumePdf(file);
      setResumeText(extracted.extracted_text);
      setPdfMeta(
        `Extracted ${extracted.char_count} characters from ${extracted.filename} (${extracted.page_count} page${extracted.page_count === 1 ? "" : "s"}). Review before analyzing.`
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to extract text from PDF."
      );
    } finally {
      setPdfLoading(false);
      event.target.value = "";
    }
  }

  async function handleAnalyze(event: FormEvent) {
    event.preventDefault();
    setError(null);

    if (!resumeText.trim() || !jobDescription.trim()) {
      setError("Please provide both resume text and a job description.");
      return;
    }

    let parsedWeights: Record<string, number> | undefined;
    if (scoringMode === "weighted") {
      try {
        parsedWeights = parseWeightInput(weightsText);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Invalid weights format.");
        return;
      }
    }

    setLoading(true);
    try {
      const response = await analyzeMatch({
        resume_text: resumeText,
        job_description: jobDescription,
        weights: parsedWeights,
      });
      setResult(response);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to analyze skills. Make sure the backend server is running."
      );
      setResult(null);
    } finally {
      setLoading(false);
    }
  }

  function handleLoadSample() {
    setResumeText(SAMPLE_RESUME);
    setJobDescription(SAMPLE_JD);
    setError(null);
  }

  async function handleGenerateAdvice() {
    setAdviceError(null);
    if (!objective.trim()) {
      setAdviceError("Please enter a career objective for guidance.");
      return;
    }
    setAdviceLoading(true);
    try {
      const response = await generateCareerAdvice({
        objective: objective.trim(),
        score: result ? result.score : null,
        matched_skills: result ? result.matched_skills : [],
        missing_skills: result ? result.missing_skills : [],
        candidate_context: result
          ? `Recognized candidate skills: ${result.candidate_skills.slice(0, 12).join(", ")}`
          : "",
      });
      setAdvice(response);
    } catch (err) {
      setAdviceError(
        err instanceof Error ? err.message : "Unable to generate career advice."
      );
    } finally {
      setAdviceLoading(false);
    }
  }

  const currentMeta = TAB_META[activeTab];
  const scorePct = result?.score ?? 0;
  const ringRadius = 40;
  const ringCircumference = 2 * Math.PI * ringRadius;
  const ringOffset = ringCircumference * (1 - scorePct / 100);

  return (
    <div className="saas-layout">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <div className="brand-mark" aria-hidden="true">HT</div>
          <div>
            <h1>HireTrack AI</h1>
            <p>Career Autopilot Studio</p>
          </div>
        </div>

        <nav className="nav-tabs" aria-label="Primary navigation">
          <button
            type="button"
            className="nav-tab"
            aria-current={activeTab === "overview" ? "page" : undefined}
            onClick={() => setActiveTab("overview")}
          >
            <span className="nav-tab-label">Overview</span>
          </button>
          <button
            type="button"
            className="nav-tab"
            aria-current={activeTab === "analyzer" ? "page" : undefined}
            onClick={() => setActiveTab("analyzer")}
          >
            <span className="nav-tab-label">Resume Analyzer</span>
          </button>
          <button
            type="button"
            className="nav-tab"
            aria-current={activeTab === "copilot" ? "page" : undefined}
            onClick={() => setActiveTab("copilot")}
          >
            <span className="nav-tab-label">Smart Copilot</span>
            {unreadAlerts > 0 && <span className="badge-count">{unreadAlerts}</span>}
          </button>
          <button
            type="button"
            className="nav-tab"
            aria-current={activeTab === "coach" ? "page" : undefined}
            onClick={() => setActiveTab("coach")}
          >
            <span className="nav-tab-label">Interview Coach</span>
          </button>
          <button
            type="button"
            className="nav-tab"
            aria-current={activeTab === "explorer" ? "page" : undefined}
            onClick={() => setActiveTab("explorer")}
          >
            <span className="nav-tab-label">Opportunity Explorer</span>
          </button>
          <button
            type="button"
            className="nav-tab"
            aria-current={activeTab === "mission" ? "page" : undefined}
            onClick={() => setActiveTab("mission")}
          >
            <span className="nav-tab-label">Mission Control</span>
          </button>
          <button
            type="button"
            className="nav-tab"
            aria-current={activeTab === "lab" ? "page" : undefined}
            onClick={() => setActiveTab("lab")}
          >
            <span className="nav-tab-label">Intelligence Lab</span>
          </button>
          <button
            type="button"
            className="nav-tab"
            aria-current={activeTab === "tracker" ? "page" : undefined}
            onClick={() => setActiveTab("tracker")}
          >
            <span className="nav-tab-label">Application Tracker</span>
          </button>
        </nav>

        <div className="sidebar-footer">
          <span style={{ fontSize: "0.76rem", color: "#94a3b8" }}>
            Local-first deterministic scoring + SQLite persistence
          </span>
        </div>
      </aside>

      <div className="app-shell">
        <header className="topbar">
          <div className="topbar-title">
            <h2>{currentMeta.title}</h2>
            <p>{currentMeta.subtitle}</p>
          </div>
          <button
            type="button"
            className="btn btn-secondary"
            aria-label="Toggle color theme"
            onClick={() => setTheme((prev) => (prev === "light" ? "dark" : "light"))}
          >
            {theme === "light" ? "Dark Mode" : "Light Mode"}
          </button>
        </header>

        <main>
          {activeTab === "overview" && (
            <OverviewDashboard
              onNavigate={(tab) => setActiveTab(tab)}
              onUnreadCountChange={setUnreadAlerts}
            />
          )}

          {activeTab === "analyzer" && (
            <section className="card" aria-labelledby="analyzer-heading">
              <h2 id="analyzer-heading" style={{ marginTop: 0 }}>Resume Analyzer</h2>
              <form onSubmit={(e) => void handleAnalyze(e)}>
                <div className="grid-2">
                  <div>
                    <label htmlFor="resume-pdf">Upload Resume PDF (optional, &lt;= 5 MB, &lt;= 20 pages)</label>
                    <input
                      id="resume-pdf"
                      type="file"
                      accept=".pdf,application/pdf"
                      onChange={(e) => void handlePdfUpload(e)}
                      disabled={pdfLoading}
                    />
                    {pdfMeta && (
                      <p className="muted" style={{ fontSize: "0.85rem", marginTop: "0.35rem" }}>
                        {pdfMeta}
                      </p>
                    )}
                    <label htmlFor="resume-text" style={{ marginTop: "0.75rem" }}>
                      Resume Text
                    </label>
                    <textarea
                      id="resume-text"
                      rows={7}
                      value={resumeText}
                      onChange={(e) => setResumeText(e.target.value)}
                      placeholder="Paste your resume skills and experience or upload a text PDF..."
                    />
                  </div>
                  <div>
                    <label htmlFor="job-description">Job Description</label>
                    <textarea
                      id="job-description"
                      rows={7}
                      value={jobDescription}
                      onChange={(e) => setJobDescription(e.target.value)}
                      placeholder="Paste target role requirements..."
                    />
                    <div className="grid-2" style={{ marginTop: "0.75rem" }}>
                      <div>
                        <label htmlFor="scoring-mode">Matching Mode</label>
                        <select
                          id="scoring-mode"
                          value={scoringMode}
                          onChange={(e) =>
                            setScoringMode(e.target.value as "standard" | "weighted")
                          }
                        >
                          <option value="standard">Standard Coverage</option>
                          <option value="weighted">Weighted Coverage</option>
                        </select>
                      </div>
                      {scoringMode === "weighted" && (
                        <div>
                          <label htmlFor="skill-weights">Skill Weights (skill:weight)</label>
                          <input
                            id="skill-weights"
                            value={weightsText}
                            onChange={(e) => setWeightsText(e.target.value)}
                            placeholder="python:5, sql:3, excel:2"
                          />
                        </div>
                      )}
                    </div>
                  </div>
                </div>

                <div style={{ display: "flex", gap: "0.75rem", marginTop: "1rem", flexWrap: "wrap" }}>
                  <button type="submit" className="btn" disabled={loading}>
                    {loading ? "Analyzing..." : "Analyze"}
                  </button>
                  <button type="button" className="btn btn-secondary" onClick={handleLoadSample}>
                    Load Sample
                  </button>
                </div>
              </form>

              {error && (
                <div role="alert" className="alert alert-error">
                  {error}
                </div>
              )}

              {!result && !error && !loading && (
                <p className="muted" style={{ marginTop: "1rem" }}>
                  Enter your resume text and a job description, then click Analyze to compute deterministic skill coverage.
                </p>
              )}

              {result && (
                <div style={{ marginTop: "1.25rem" }} aria-live="polite">
                  {result.status === "insufficient_information" ? (
                    <div className="alert alert-warn">
                      <strong>Insufficient Information:</strong> {result.explanation}
                    </div>
                  ) : (
                    <div className="score-row">
                      <div className="score-ring" aria-hidden="true">
                        <svg width="96" height="96" viewBox="0 0 96 96">
                          <circle
                            cx="48"
                            cy="48"
                            r={ringRadius}
                            fill="none"
                            stroke="var(--border)"
                            strokeWidth="8"
                          />
                          <circle
                            cx="48"
                            cy="48"
                            r={ringRadius}
                            fill="none"
                            stroke="var(--primary)"
                            strokeWidth="8"
                            strokeLinecap="round"
                            strokeDasharray={ringCircumference}
                            strokeDashoffset={ringOffset}
                            transform="rotate(-90 48 48)"
                          />
                        </svg>
                        <div className="score-display" style={{ position: "absolute" }}>
                          {result.score}%
                        </div>
                      </div>
                      <div>
                        <div className="score-display" style={{ fontSize: "1.75rem" }}>
                          {result.score}%
                        </div>
                        <p className="muted" style={{ margin: "0.2rem 0 0" }}>
                          {result.explanation}
                        </p>
                      </div>
                    </div>
                  )}

                  <div className="grid-2" style={{ marginTop: "1rem" }}>
                    <div>
                      <h3>Matched Skills ({result.matched_skills.length})</h3>
                      {result.matched_skills.length === 0 ? (
                        <p className="muted">None</p>
                      ) : (
                        <ul className="pill-list">
                          {result.matched_skills.map((skill) => (
                            <li key={skill} className="pill pill-matched">
                              {skill}
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>

                    <div>
                      <h3>Missing Required Skills ({result.missing_skills.length})</h3>
                      {result.missing_skills.length === 0 ? (
                        <p className="muted">None</p>
                      ) : (
                        <ul className="pill-list">
                          {result.missing_skills.map((skill) => (
                            <li key={skill} className="pill pill-missing">
                              {skill}
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>
                  </div>

                  {result.contributions.length > 0 && (
                    <div style={{ marginTop: "1rem" }}>
                      <h3>Contribution Breakdown ({result.mode})</h3>
                      <ul className="pill-list">
                        {result.contributions.map((c) => (
                          <li
                            key={c.skill}
                            className={`pill ${c.matched ? "pill-matched" : "pill-missing"}`}
                          >
                            {c.skill}: w={c.weight} ({c.matched ? `+${c.contribution}%` : "0%"})
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  <div className="card" style={{ marginTop: "1.25rem", background: "var(--surface-muted)" }}>
                    <h3>Career Advisor (Gemini + Offline Fallback)</h3>
                    <label htmlFor="career-objective">Career Objective</label>
                    <input
                      id="career-objective"
                      value={objective}
                      onChange={(e) => setObjective(e.target.value)}
                      placeholder="e.g. Become a Data Engineer in 6 months"
                    />
                    <div style={{ marginTop: "0.75rem" }}>
                      <button
                        type="button"
                        className="btn"
                        onClick={() => void handleGenerateAdvice()}
                        disabled={adviceLoading}
                      >
                        {adviceLoading ? "Generating Advice..." : "Generate Career Advice"}
                      </button>
                    </div>

                    {adviceError && (
                      <div role="alert" className="alert alert-error">
                        {adviceError}
                      </div>
                    )}

                    {advice && (
                      <div style={{ marginTop: "1rem" }}>
                        <p>
                          <span className="pill">
                            {advice.mode === "gemini"
                              ? `Gemini (${advice.model ?? "live"})`
                              : "Offline Fallback"}
                          </span>
                        </p>
                        <p><strong>{advice.summary}</strong></p>
                        <p className="muted" style={{ fontSize: "0.85rem" }}>{advice.disclaimer}</p>
                        <div className="grid-2">
                          <div>
                            <h4>Top Priorities</h4>
                            <ul>
                              {advice.priorities.map((p) => (
                                <li key={p}>{p}</li>
                              ))}
                            </ul>
                          </div>
                          <div>
                            <h4>Recommendations</h4>
                            <ul>
                              {advice.recommendations.map((r) => (
                                <li key={r}>{r}</li>
                              ))}
                            </ul>
                          </div>
                        </div>
                        <h4>Roadmap</h4>
                        <div className="grid-2">
                          {advice.roadmap.map((step) => (
                            <div key={step.phase} className="stat-box">
                              <strong>{step.phase}: {step.focus}</strong>
                              <ul style={{ margin: "0.35rem 0 0", paddingLeft: "1.1rem" }}>
                                {step.actions.map((act) => (
                                  <li key={act}>{act}</li>
                                ))}
                              </ul>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </section>
          )}

          {activeTab === "copilot" && (
            <SmartCopilot
              onUnreadCountChange={setUnreadAlerts}
              onStartInterviewPrep={(seed) => {
                setInterviewSeed(seed);
                setActiveTab("coach");
              }}
            />
          )}

          {activeTab === "coach" && <InterviewCoach seed={interviewSeed} />}

          {activeTab === "explorer" && (
            <OpportunityExplorer initialResumeText={resumeText} />
          )}

          {activeTab === "mission" && (
            <MissionControl initialProfileText={resumeText} />
          )}

          {activeTab === "lab" && <IntelligenceLab />}

          {activeTab === "tracker" && <ApplicationTracker />}
        </main>
      </div>
    </div>
  );
}

export default App;
