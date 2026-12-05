import { useState, type ChangeEvent, type FormEvent } from "react";
import { analyzeMatch, extractResumePdf, generateCareerAdvice } from "./api";
import { ApplicationTracker } from "./components/ApplicationTracker";
import type { CareerAdviceResponse, MatchResponse } from "./types";

const SAMPLE_RESUME = "Experienced with Python, SQL, Excel and Tableau.";
const SAMPLE_JD = "Required skills: Python, SQL, Excel, AWS and Docker.";

type TabKey = "analyzer" | "tracker";

export function App() {
  const [activeTab, setActiveTab] = useState<TabKey>("analyzer");
  const [resumeText, setResumeText] = useState("");
  const [jobDescription, setJobDescription] = useState("");
  const [loading, setLoading] = useState(false);
  const [pdfLoading, setPdfLoading] = useState(false);
  const [pdfMeta, setPdfMeta] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<MatchResponse | null>(null);
  const [objective, setObjective] = useState("Land an early-career software or data role");
  const [adviceLoading, setAdviceLoading] = useState(false);
  const [adviceError, setAdviceError] = useState<string | null>(null);
  const [advice, setAdvice] = useState<CareerAdviceResponse | null>(null);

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

    setLoading(true);
    try {
      const response = await analyzeMatch({
        resume_text: resumeText,
        job_description: jobDescription,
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

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <h1>HireTrack AI</h1>
          <p>Local-first career intelligence for students &amp; early-career talent</p>
        </div>

        <nav className="nav-tabs" aria-label="Primary navigation">
          <button
            type="button"
            className="nav-tab"
            aria-current={activeTab === "analyzer" ? "page" : undefined}
            onClick={() => setActiveTab("analyzer")}
          >
            Resume Analyzer
          </button>
          <button
            type="button"
            className="nav-tab"
            aria-current={activeTab === "tracker" ? "page" : undefined}
            onClick={() => setActiveTab("tracker")}
          >
            Application Tracker
          </button>
        </nav>
      </header>

      <main>
        {activeTab === "analyzer" ? (
          <section className="card" aria-labelledby="analyzer-heading">
            <h2 id="analyzer-heading">Resume Analyzer</h2>
            <form onSubmit={handleAnalyze}>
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
                  <div>
                    <div className="score-display">{result.score}%</div>
                    <p className="muted">{result.explanation}</p>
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

                <div style={{ marginTop: "1rem" }}>
                  <h3>All Recognized Required Skills ({result.required_skills.length})</h3>
                  {result.required_skills.length === 0 ? (
                    <p className="muted">No recognized skills detected in job description.</p>
                  ) : (
                    <ul className="pill-list">
                      {result.required_skills.map((skill) => (
                        <li key={skill} className="pill">
                          {skill}
                        </li>
                      ))}
                    </ul>
                  )}
                </div>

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
        ) : (
          <ApplicationTracker />
        )}
      </main>
    </div>
  );
}

export default App;
