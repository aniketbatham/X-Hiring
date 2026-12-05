import { useState, type FormEvent } from "react";
import { analyzeMatch } from "./api";
import { ApplicationTracker } from "./components/ApplicationTracker";
import type { MatchResponse } from "./types";

const SAMPLE_RESUME = "Experienced with Python, SQL, Excel and Tableau.";
const SAMPLE_JD = "Required skills: Python, SQL, Excel, AWS and Docker.";

type TabKey = "analyzer" | "tracker";

export function App() {
  const [activeTab, setActiveTab] = useState<TabKey>("analyzer");
  const [resumeText, setResumeText] = useState("");
  const [jobDescription, setJobDescription] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<MatchResponse | null>(null);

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
                  <label htmlFor="resume-text">Resume Text</label>
                  <textarea
                    id="resume-text"
                    rows={7}
                    value={resumeText}
                    onChange={(e) => setResumeText(e.target.value)}
                    placeholder="Paste your resume skills and experience..."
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
