import { useEffect, useState } from "react";
import {
  fetchApplications,
  fetchCopilotNotifications,
  fetchEvaluationResults,
  fetchHealth,
} from "../api";

type TabTarget =
  | "overview"
  | "analyzer"
  | "explorer"
  | "tracker"
  | "mission"
  | "lab"
  | "copilot"
  | "coach";

interface OverviewDashboardProps {
  onNavigate: (tab: TabTarget) => void;
  onUnreadCountChange?: (count: number) => void;
}

const FAQS = [
  {
    q: "How does X Hiring match my skills without exaggerating my resume?",
    a: "All coverage scores are computed deterministically by Python set and weight math (unique matched required skills / required skills * 100). If a job description has no recognized requirements, X Hiring returns insufficient_information instead of guessing.",
  },
  {
    q: "What does X Hiring Autopilot automate for job seekers?",
    a: "Save your Qualification Profile once. X Hiring Autopilot automatically evaluates opportunities, designs an ATS-ready tailored resume using only your verified skills and experience, logs applied roles in your local tracker, and queues company-specific interview prep.",
  },
  {
    q: "How does the Interview & Confidence Coach prepare me?",
    a: "For every matched or applied company, the coach generates technical questions covering both your strengths and skill gaps, concise concept boosters, and STAR communication scripts to build real interview confidence.",
  },
  {
    q: "Does X Hiring store my raw PDF resume or share API keys?",
    a: "No. Uploaded PDFs are parsed strictly in memory (<= 5 MB, <= 20 pages) and discarded immediately. Raw resumes are never persisted in SQLite, and offline deterministic fallbacks work even with AI_ENABLED=false.",
  },
];

const TESTIMONIALS = [
  {
    quote:
      "X Hiring Autopilot matched my Python and SQL experience to five openings and tailored a clean resume for each company in seconds.",
    author: "Aarav Mehta",
    role: "Software Engineer Applicant",
  },
  {
    quote:
      "Instead of guessing why my resume wasn't shortlisted, seeing exact missing skill weights showed me Docker and AWS mattered most.",
    author: "Neha Kulkarni",
    role: "Data Analyst (Career Switcher)",
  },
  {
    quote:
      "The Interview Coach turned my missing-skill anxiety into structured STAR answers. Marking questions confident kept me calm.",
    author: "Rohan Deshmukh",
    role: "Full-Stack Job Seeker",
  },
  {
    quote:
      "Our hiring mentors love Intelligence Lab because it exposes negation failure cases honestly instead of faking 100% accuracy.",
    author: "Priya Nair",
    role: "Technical Hiring Mentor",
  },
  {
    quote:
      "Mission Control keeps five AI roles bounded and never touches the tracker without explicit approval. Safe and transparent.",
    author: "Kabir Verma",
    role: "Backend Developer",
  },
  {
    quote:
      "Even without an API key, offline mode ran the full pipeline, tailored resume drafts, and technical interview prep smoothly.",
    author: "Simran Kaur",
    role: "Product & AI Builder",
  },
];

export function OverviewDashboard({
  onNavigate,
  onUnreadCountChange,
}: OverviewDashboardProps) {
  const [healthStatus, setHealthStatus] = useState<string>("Checking...");
  const [aiStatus, setAiStatus] = useState<string>("Offline Deterministic");
  const [totalApps, setTotalApps] = useState<number>(0);
  const [byStatus, setByStatus] = useState<Record<string, number>>({});
  const [unreadAlerts, setUnreadAlerts] = useState<number>(0);
  const [contextF1, setContextF1] = useState<string>("97.6%");
  const [baselineF1, setBaselineF1] = useState<string>("86.3%");
  const [analyticsTab, setAnalyticsTab] = useState<"skills" | "pipeline">("skills");
  const [openFaq, setOpenFaq] = useState<number | null>(0);

  useEffect(() => {
    let active = true;
    async function loadSummary() {
      const [hRes, aRes, nRes, eRes] = await Promise.allSettled([
        fetchHealth(),
        fetchApplications(),
        fetchCopilotNotifications(),
        fetchEvaluationResults(),
      ]);
      if (!active) return;

      if (hRes.status === "fulfilled") {
        setHealthStatus(hRes.value.status.toUpperCase());
        setAiStatus(hRes.value.ai_enabled ? "Gemini Live" : "Offline Deterministic");
      } else {
        setHealthStatus("Backend Offline");
      }
      if (aRes.status === "fulfilled") {
        setTotalApps(aRes.value.analytics.total);
        setByStatus(aRes.value.analytics.by_status ?? {});
      }
      if (nRes.status === "fulfilled") {
        const count = nRes.value.filter(
          (item) => item.status === "unread_pending"
        ).length;
        setUnreadAlerts(count);
        onUnreadCountChange?.(count);
      }
      if (eRes.status === "fulfilled" && eRes.value.splits[0]) {
        setContextF1(`${eRes.value.splits[0].context_aware.f1}%`);
        setBaselineF1(`${eRes.value.splits[0].baseline.f1}%`);
      }
    }
    void loadSummary();
    return () => {
      active = false;
    };
  }, []);

  return (
    <div>
      {/* Editorial Hero */}
      <section className="editorial-hero" aria-labelledby="overview-heading">
        <h2 id="overview-heading">
          Automate Your Career Search &amp; Interview Readiness
        </h2>
        <p>
          Set your qualifications once — for freshers, career switchers, and experienced professionals alike. X Hiring matches top roles deterministically, tailors ATS-ready resumes, tracks every application, and coaches your technical &amp; communication confidence.
        </p>

        <div className="hero-ctas">
          <button
            type="button"
            className="btn"
            onClick={() => onNavigate("copilot")}
          >
            Start Career Autopilot
          </button>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => onNavigate("analyzer")}
          >
            Analyze Resume Free
          </button>
        </div>

        {/* Layered Vibrant Hero Visual */}
        <div className="hero-stage-wrap">
          <div className="hero-peek-yellow" aria-hidden="true" />
          <div className="hero-peek-pink" aria-hidden="true" />
          <div className="hero-purple-canvas">
            <div style={{ textAlign: "left" }}>
              <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginBottom: "1rem" }}>
                <span
                  className="pill"
                  style={{
                    background: healthStatus === "OK" ? "rgba(16,185,129,0.22)" : "rgba(239,68,68,0.25)",
                    color: "#ffffff",
                    borderColor: "transparent",
                  }}
                >
                  API: {healthStatus}
                </span>
                <span
                  className="pill"
                  style={{
                    background: "rgba(255,255,255,0.16)",
                    color: "#ffffff",
                    borderColor: "transparent",
                  }}
                >
                  {aiStatus}
                </span>
              </div>
              <h3 style={{ fontSize: "1.75rem", margin: "0 0 0.65rem", lineHeight: 1.2 }}>
                From Raw Resume to Applied &amp; Interview-Ready in One Flow
              </h3>
              <p style={{ color: "#e2e8f0", margin: "0 0 1.25rem", fontSize: "0.96rem" }}>
                Transparent skill weights, zero fabricated scores, SQLite persistence, and company-specific technical + confidence coaching.
              </p>
              <div style={{ display: "flex", gap: "0.65rem", flexWrap: "wrap" }}>
                <button
                  type="button"
                  className="btn"
                  style={{ background: "#facc15", color: "#0f172a" }}
                  onClick={() => onNavigate("coach")}
                >
                  Open Interview Coach
                </button>
                <button
                  type="button"
                  className="btn"
                  style={{ background: "rgba(255,255,255,0.14)", color: "#ffffff" }}
                  onClick={() => onNavigate("lab")}
                >
                  Inspect F1 Lab
                </button>
              </div>
            </div>

            {/* Custom Original Career Intelligence SVG Artwork */}
            <div style={{ display: "flex", justifyContent: "center" }}>
              <svg
                viewBox="0 0 360 230"
                width="100%"
                style={{ maxWidth: "360px" }}
                role="img"
                aria-label="X Hiring career pipeline graphic"
              >
                <rect x="20" y="22" width="210" height="175" rx="18" fill="#1e1b4b" stroke="rgba(255,255,255,0.22)" />
                <rect x="38" y="42" width="90" height="12" rx="6" fill="#facc15" />
                <rect x="38" y="64" width="165" height="9" rx="4.5" fill="rgba(255,255,255,0.3)" />
                <rect x="38" y="82" width="140" height="9" rx="4.5" fill="rgba(255,255,255,0.22)" />
                <rect x="38" y="108" width="66" height="24" rx="12" fill="#10b981" />
                <text x="71" y="124" textAnchor="middle" fill="#ffffff" fontSize="11" fontWeight="700">Python</text>
                <rect x="112" y="108" width="52" height="24" rx="12" fill="#f43f8e" />
                <text x="138" y="124" textAnchor="middle" fill="#ffffff" fontSize="11" fontWeight="700">SQL</text>
                <rect x="172" y="108" width="44" height="24" rx="12" fill="#fb923c" />
                <text x="194" y="124" textAnchor="middle" fill="#ffffff" fontSize="11" fontWeight="700">AI</text>
                <rect x="38" y="148" width="174" height="28" rx="14" fill="#6d28d9" />
                <text x="125" y="166" textAnchor="middle" fill="#ffffff" fontSize="11" fontWeight="700">Auto-Tailored Resume</text>

                <circle cx="286" cy="86" r="46" fill="#f43f8e" />
                <circle cx="286" cy="86" r="36" fill="#3b0764" />
                <text x="286" y="84" textAnchor="middle" fill="#facc15" fontSize="18" fontWeight="800">85%</text>
                <text x="286" y="100" textAnchor="middle" fill="#ffffff" fontSize="9" fontWeight="600">MATCH FIT</text>

                <rect x="218" y="146" width="124" height="58" rx="16" fill="#facc15" />
                <text x="234" y="170" fill="#0f172a" fontSize="11" fontWeight="800">Confidence</text>
                <text x="234" y="188" fill="#4318a8" fontSize="15" fontWeight="800">STAR Ready</text>
              </svg>
            </div>
          </div>
        </div>
      </section>

      {/* Analytics Bento Section */}
      <section aria-labelledby="analytics-bento-heading">
        <div className="section-head">
          <h3 id="analytics-bento-heading">
            Real-Time Career Analytics &amp; Benchmark Insights
          </h3>
        </div>

        <div className="bento-grid">
          <div className="card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "0.5rem", flexWrap: "wrap" }}>
              <h4 style={{ margin: 0, fontSize: "1.1rem" }}>
                {analyticsTab === "skills" ? "Skill Coverage & Readiness" : "Tracked Pipeline Metrics"}
              </h4>
              <div style={{ display: "flex", gap: "0.35rem" }}>
                <button
                  type="button"
                  className={`nav-tab ${analyticsTab === "skills" ? "" : ""}`}
                  style={{
                    background: analyticsTab === "skills" ? "var(--primary)" : "var(--surface-muted)",
                    color: analyticsTab === "skills" ? "#ffffff" : "var(--text-muted)",
                  }}
                  onClick={() => setAnalyticsTab("skills")}
                >
                  By Skill
                </button>
                <button
                  type="button"
                  className="nav-tab"
                  style={{
                    background: analyticsTab === "pipeline" ? "var(--primary)" : "var(--surface-muted)",
                    color: analyticsTab === "pipeline" ? "#ffffff" : "var(--text-muted)",
                  }}
                  onClick={() => setAnalyticsTab("pipeline")}
                >
                  Pipeline
                </button>
              </div>
            </div>

            <div style={{ display: "grid", gap: "0.75rem", marginTop: "1.15rem" }}>
              {analyticsTab === "skills" ? (
                <>
                  <span className="muted" style={{ fontSize: "0.78rem" }}>
                    Sample candidate readiness template (run Resume Analyzer for live match %)
                  </span>
                  {[
                    { label: "Python & Backend (Sample)", pct: 92, color: "#f472b6" },
                    { label: "SQL & Data Modeling (Sample)", pct: 86, color: "#fb7185" },
                    { label: "FastAPI & REST APIs (Sample)", pct: 80, color: "#a855f7" },
                    { label: "Docker & Cloud Basics (Sample)", pct: 64, color: "#fb923c" },
                    { label: "Interview STAR Framing (Sample)", pct: 78, color: "#facc15" },
                  ].map((bar) => (
                    <div key={bar.label}>
                      <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.84rem", marginBottom: "0.25rem" }}>
                        <span>{bar.label}</span>
                        <strong>{bar.pct}%</strong>
                      </div>
                      <div className="progress-track">
                        <div
                          style={{
                            width: `${bar.pct}%`,
                            height: "100%",
                            background: bar.color,
                            borderRadius: "999px",
                          }}
                        />
                      </div>
                    </div>
                  ))}
                </>
              ) : (
                <>
                  <span className="muted" style={{ fontSize: "0.78rem" }}>
                    Live SQLite Application Tracker counts (Total: {totalApps})
                  </span>
                  {[
                    { stage: "Saved", color: "#a855f7" },
                    { stage: "Applied", color: "#2563eb" },
                    { stage: "Interviewing", color: "#facc15" },
                    { stage: "Offer", color: "#10b981" },
                    { stage: "Rejected", color: "#f43f8e" },
                  ].map(({ stage, color }) => {
                    const count = byStatus[stage] ?? 0;
                    const pct = totalApps > 0 ? Math.round((count / totalApps) * 100) : 0;
                    return (
                      <div key={stage}>
                        <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.84rem", marginBottom: "0.25rem" }}>
                          <span>{stage}</span>
                          <strong>{count} ({pct}%)</strong>
                        </div>
                        <div className="progress-track">
                          <div
                            style={{
                              width: `${pct}%`,
                              height: "100%",
                              background: color,
                              borderRadius: "999px",
                            }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </>
              )}
            </div>
          </div>

          <div className="card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "0.5rem" }}>
              <h4 style={{ margin: 0, fontSize: "1.1rem" }}>Optimizing Hiring Readiness</h4>
              <span className="pill pill-accent">Live Metrics</span>
            </div>

            <div className="metric-pair">
              <div className="metric-yellow">
                <div style={{ fontSize: "0.78rem", fontWeight: 600 }}>Context-Aware F1</div>
                <div className="metric-big-num">{contextF1}</div>
                <div style={{ fontSize: "0.75rem" }}>vs {baselineF1} baseline</div>
              </div>
              <div className="metric-pink">
                <div style={{ fontSize: "0.78rem", fontWeight: 600 }}>Tracked / Alerts</div>
                <div className="metric-big-num">
                  {totalApps} / {unreadAlerts}
                </div>
                <div style={{ fontSize: "0.75rem" }}>SQLite persisted</div>
              </div>
            </div>

            <svg viewBox="0 0 360 110" width="100%" aria-hidden="true">
              <defs>
                <linearGradient id="trendGrad" x1="0" y1="0" x2="1" y2="0">
                  <stop offset="0%" stopColor="#f43f8e" />
                  <stop offset="100%" stopColor="#6d28d9" />
                </linearGradient>
              </defs>
              <line x1="12" y1="92" x2="348" y2="92" stroke="var(--border)" strokeWidth="1" />
              <polyline
                fill="none"
                stroke="url(#trendGrad)"
                strokeWidth="4"
                strokeLinecap="round"
                strokeLinejoin="round"
                points="18,78 88,68 158,76 226,45 295,30 342,16"
              />
              <circle cx="158" cy="76" r="5" fill="#f43f8e" />
              <circle cx="226" cy="45" r="5" fill="#7c3aed" />
              <circle cx="342" cy="16" r="6" fill="#10b981" />
            </svg>
          </div>
        </div>
      </section>

      {/* Numbered 01 / 02 / 03 Autopilot Cards */}
      <section aria-labelledby="autopilot-steps-heading">
        <div className="section-head">
          <h3 id="autopilot-steps-heading">Autopilot Workflows</h3>
          <p>Click any workflow stage to jump directly into the live tool.</p>
        </div>

        <div className="steps-3-grid">
          <button
            type="button"
            className="step-card-vibrant step-card-orange"
            onClick={() => onNavigate("copilot")}
          >
            <div>
              <div style={{ fontSize: "0.95rem", fontWeight: 700, opacity: 0.9 }}>
                Auto-Match &amp; Tailor Resumes
              </div>
              <p style={{ margin: "0.5rem 0 0", fontSize: "0.9rem", opacity: 0.92 }}>
                Scan opportunities against your qualifications and generate tailored A4 resumes automatically.
              </p>
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end" }}>
              <span className="step-num-giant">01</span>
              <span style={{ fontWeight: 700 }}>Open Copilot →</span>
            </div>
          </button>

          <button
            type="button"
            className="step-card-vibrant step-card-pink"
            onClick={() => onNavigate("mission")}
          >
            <div>
              <div style={{ fontSize: "0.95rem", fontWeight: 700, opacity: 0.9 }}>
                Bounded Agent Mission Control
              </div>
              <p style={{ margin: "0.5rem 0 0", fontSize: "0.9rem", opacity: 0.92 }}>
                Five specialized roles rank gaps, craft roadmaps, and guard tracker writes with human approval.
              </p>
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end" }}>
              <span className="step-num-giant">02</span>
              <span style={{ fontWeight: 700 }}>Open Missions →</span>
            </div>
          </button>

          <button
            type="button"
            className="step-card-vibrant step-card-purple"
            onClick={() => onNavigate("coach")}
          >
            <div>
              <div style={{ fontSize: "0.95rem", fontWeight: 700, opacity: 0.9 }}>
                Interview &amp; Confidence Coach
              </div>
              <p style={{ margin: "0.5rem 0 0", fontSize: "0.9rem", opacity: 0.92 }}>
                Company-specific technical questions, knowledge boosters, and STAR communication drills.
              </p>
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end" }}>
              <span className="step-num-giant">03</span>
              <span style={{ fontWeight: 700 }}>Open Coach →</span>
            </div>
          </button>
        </div>
      </section>

      {/* Big Statement & Kinetic Stats */}
      <section aria-labelledby="impact-statement-heading">
        <div className="section-head">
          <h3 id="impact-statement-heading">
            X Hiring&apos;s Deterministic Engine Analyzes Career Data in Real-Time, Delivering Actionable Skill Insights &amp; Confidence
          </h3>
        </div>

        <div className="stat-showcase-list">
          <div className="stat-showcase-row">
            <div
              style={{
                width: "84px",
                height: "84px",
                borderRadius: "18px",
                background: "linear-gradient(135deg, #4318a8, #f97316)",
                display: "grid",
                placeItems: "center",
                color: "#fff",
                fontWeight: 800,
              }}
            >
              F1
            </div>
            <div className="stat-giant">{contextF1}</div>
            <p className="muted" style={{ margin: 0 }}>
              Micro F1 achieved by our context-aware extractor across 28 labeled synthetic cases (handling negation &amp; future intent, up from {baselineF1} keyword baseline).
            </p>
          </div>

          <div className="stat-showcase-row">
            <div
              style={{
                width: "84px",
                height: "84px",
                borderRadius: "18px",
                background: "linear-gradient(135deg, #6d28d9, #ec4899)",
                display: "grid",
                placeItems: "center",
                color: "#fff",
                fontWeight: 800,
              }}
            >
              ROLES
            </div>
            <div className="stat-giant">13+</div>
            <p className="muted" style={{ margin: 0 }}>
              Weighted demo opportunities ranked transparently with per-skill contribution percentages and instant transfer into your Application Tracker.
            </p>
          </div>

          <div className="stat-showcase-row">
            <div
              style={{
                width: "84px",
                height: "84px",
                borderRadius: "18px",
                background: "linear-gradient(135deg, #facc15, #f97316)",
                display: "grid",
                placeItems: "center",
                color: "#0f172a",
                fontWeight: 800,
              }}
            >
              SAFE
            </div>
            <div className="stat-giant">&lt;10s</div>
            <p className="muted" style={{ margin: 0 }}>
              Bounded Gemini AI timeouts with max 1 transient retry and a 100% deterministic offline fallback that never alters your numeric match score.
            </p>
          </div>
        </div>
      </section>

      {/* Testimonials */}
      <section aria-labelledby="quotes-heading">
        <div className="section-head">
          <h3 id="quotes-heading">Built for Everyone Looking for Their Next Role</h3>
          <p>Designed for freshers, career switchers, and experienced professionals alike (sample showcase quotes).</p>
        </div>
        <div className="testimonial-grid">
          {TESTIMONIALS.map((item) => (
            <article key={item.author} className="quote-card">
              <div>
                <div className="quote-mark" aria-hidden="true">&ldquo;</div>
                <p style={{ margin: "0.35rem 0 0", fontSize: "0.92rem" }}>{item.quote}</p>
              </div>
              <div>
                <strong style={{ display: "block", fontSize: "0.9rem" }}>{item.author}</strong>
                <span className="muted" style={{ fontSize: "0.8rem" }}>{item.role}</span>
              </div>
            </article>
          ))}
        </div>
      </section>

      {/* FAQ Accordion */}
      <section aria-labelledby="faq-heading">
        <div className="section-head">
          <h3 id="faq-heading">Frequently Asked Questions</h3>
        </div>
        <div className="faq-list">
          {FAQS.map((item, idx) => {
            const isOpen = openFaq === idx;
            return (
              <div key={item.q} className="faq-item">
                <button
                  type="button"
                  className="faq-trigger"
                  aria-expanded={isOpen}
                  onClick={() => setOpenFaq(isOpen ? null : idx)}
                >
                  <span>{item.q}</span>
                  <span>{isOpen ? "−" : "+"}</span>
                </button>
                {isOpen && <div className="faq-answer">{item.a}</div>}
              </div>
            );
          })}
        </div>
      </section>

      {/* Bottom Rounded Purple CTA Banner */}
      <section className="cta-banner">
        <div>
          <h3>Land Your Next Role &amp; Walk Into Every Interview Confident.</h3>
          <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn"
              style={{ background: "#facc15", color: "#0f172a" }}
              onClick={() => onNavigate("copilot")}
            >
              Launch Smart Copilot
            </button>
            <button
              type="button"
              className="btn"
              style={{ background: "rgba(255,255,255,0.16)", color: "#ffffff" }}
              onClick={() => onNavigate("tracker")}
            >
              View Tracker ({totalApps})
            </button>
          </div>
        </div>
        <div style={{ display: "flex", justifyContent: "center" }}>
          <svg viewBox="0 0 220 150" width="220" aria-hidden="true">
            <rect x="30" y="20" width="150" height="105" rx="20" fill="#312e81" />
            <circle cx="165" cy="40" r="14" fill="#facc15" />
            <rect x="52" y="46" width="90" height="12" rx="6" fill="#f43f8e" />
            <rect x="52" y="68" width="106" height="10" rx="5" fill="#a5b4fc" />
            <rect x="52" y="88" width="76" height="10" rx="5" fill="#10b981" />
          </svg>
        </div>
      </section>

      <footer className="site-footer">
        <strong>X Hiring · Career Autopilot Studio</strong>
        <span>Deterministic Coverage · Local SQLite · Offline-First AI</span>
      </footer>
    </div>
  );
}
