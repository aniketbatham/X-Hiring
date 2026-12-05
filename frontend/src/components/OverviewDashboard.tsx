import {
  useEffect,
  useRef,
  useState,
  type PointerEvent,
  type WheelEvent,
} from "react";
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

interface HeroDeckCard {
  id: string;
  tag: string;
  title: string;
  description: string;
  gradient: string;
  textColor: string;
  mutedColor: string;
  primaryCta: { label: string; tab: TabTarget; bg: string; color: string };
  secondaryCta: { label: string; tab: TabTarget };
  visualType: "autopilot" | "resume" | "coach" | "matcher" | "lab";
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
  const [activeCardIdx, setActiveCardIdx] = useState<number>(0);
  const [flipTick, setFlipTick] = useState<number>(0);
  const [skillCardFlipped, setSkillCardFlipped] = useState<boolean>(false);
  const [readinessCardFlipped, setReadinessCardFlipped] = useState<boolean>(false);
  const [snakeOffset, setSnakeOffset] = useState<number>(0);
  const [snakeLoopWidth, setSnakeLoopWidth] = useState<number>(1140);
  const [snakePaused, setSnakePaused] = useState<boolean>(false);
  const [snakeHovering, setSnakeHovering] = useState<boolean>(false);
  const [snakeDragging, setSnakeDragging] = useState<boolean>(false);
  const topTrackRef = useRef<HTMLDivElement | null>(null);
  const snakeDragRef = useRef<{
    active: boolean;
    startX: number;
    startOffset: number;
    dir: 1 | -1;
  }>({ active: false, startX: 0, startOffset: 0, dir: -1 });

  useEffect(() => {
    const measure = () => {
      if (topTrackRef.current && topTrackRef.current.scrollWidth > 0) {
        setSnakeLoopWidth(topTrackRef.current.scrollWidth / 3);
      }
    };
    measure();
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, []);

  useEffect(() => {
    if (
      typeof window === "undefined" ||
      typeof navigator === "undefined" ||
      /jsdom/i.test(navigator.userAgent)
    ) {
      return;
    }
    let rafId = 0;
    let lastTs = performance.now();
    const tick = (now: number) => {
      const dt = Math.min(48, now - lastTs);
      lastTs = now;
      if (!snakePaused && !snakeHovering && !snakeDragRef.current.active) {
        setSnakeOffset((prev) => {
          const w = snakeLoopWidth > 0 ? snakeLoopWidth : 1140;
          const next = prev + dt * 0.042;
          return ((next % w) + w) % w;
        });
      }
      rafId = window.requestAnimationFrame(tick);
    };
    rafId = window.requestAnimationFrame(tick);
    return () => window.cancelAnimationFrame(rafId);
  }, [snakePaused, snakeHovering, snakeLoopWidth]);

  function shiftSnakeBy(deltaPx: number) {
    const w = snakeLoopWidth > 0 ? snakeLoopWidth : 1140;
    setSnakeOffset((prev) => (((prev + deltaPx) % w) + w) % w);
  }

  function handleSnakeWheel(event: WheelEvent<HTMLDivElement>, rowDir: 1 | -1) {
    if (Math.abs(event.deltaX) <= Math.abs(event.deltaY)) return;
    event.preventDefault();
    shiftSnakeBy(event.deltaX * rowDir);
  }

  function handleSnakePointerDown(
    event: PointerEvent<HTMLDivElement>,
    rowDir: 1 | -1
  ) {
    snakeDragRef.current = {
      active: true,
      startX: event.clientX,
      startOffset: snakeOffset,
      dir: rowDir,
    };
    setSnakeDragging(true);
    event.currentTarget.setPointerCapture?.(event.pointerId);
  }

  function handleSnakePointerMove(event: PointerEvent<HTMLDivElement>) {
    if (!snakeDragRef.current.active) return;
    const dx = event.clientX - snakeDragRef.current.startX;
    const w = snakeLoopWidth > 0 ? snakeLoopWidth : 1140;
    const raw = snakeDragRef.current.startOffset + dx * snakeDragRef.current.dir;
    setSnakeOffset(((raw % w) + w) % w);
  }

  function handleSnakePointerEnd(event: PointerEvent<HTMLDivElement>) {
    if (!snakeDragRef.current.active) return;
    snakeDragRef.current.active = false;
    setSnakeDragging(false);
    try {
      event.currentTarget.releasePointerCapture?.(event.pointerId);
    } catch {
      // Ignore if pointer capture already released
    }
  }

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

  const deckCards: HeroDeckCard[] = [
    {
      id: "card-autopilot",
      tag: "01 / 05 · Career Autopilot",
      title: "From Raw Resume to Applied & Interview-Ready in One Flow",
      description:
        "Save your qualifications once. X Hiring auto-matches opportunities, generates tailored resumes, updates your tracker, and builds interview confidence.",
      gradient: "linear-gradient(135deg, #4318a8 0%, #6d28d9 55%, #7c3aed 100%)",
      textColor: "#ffffff",
      mutedColor: "#e2e8f0",
      primaryCta: { label: "Start Career Autopilot", tab: "copilot", bg: "#facc15", color: "#0f172a" },
      secondaryCta: { label: "Inspect F1 Lab", tab: "lab" },
      visualType: "autopilot",
    },
    {
      id: "card-resume",
      tag: "02 / 05 · Tailored Resume Engine",
      title: "Custom Professional Resumes Designed Truthfully Per Company",
      description:
        "Never exaggerate skills. For every matching job, X Hiring generates a clean A4 resume highlighting verified matches and your real project impact.",
      gradient: "linear-gradient(135deg, #be185d 0%, #ec4899 58%, #f43f5e 100%)",
      textColor: "#ffffff",
      mutedColor: "#fce7f3",
      primaryCta: { label: "Preview Tailored Resumes", tab: "copilot", bg: "#ffffff", color: "#9d174d" },
      secondaryCta: { label: "Upload PDF Resume", tab: "analyzer" },
      visualType: "resume",
    },
    {
      id: "card-coach",
      tag: "03 / 05 · Interview & Confidence Coach",
      title: "Click Any Applied Company for Technical Prep & STAR Confidence",
      description:
        "Practice company-specific technical questions, close knowledge gaps, and track your live Session Confidence Progress bar before interviews.",
      gradient: "linear-gradient(135deg, #f59e0b 0%, #facc15 60%, #fde047 100%)",
      textColor: "#0f172a",
      mutedColor: "#334155",
      primaryCta: { label: "Open Interview Coach", tab: "coach", bg: "#0f172a", color: "#ffffff" },
      secondaryCta: { label: "Applied Companies", tab: "tracker" },
      visualType: "coach",
    },
    {
      id: "card-matcher",
      tag: "04 / 05 · Weighted Skill Coverage",
      title: "Deterministic Standard & Weighted Skill Math — Zero Guesswork",
      description:
        "Assign weights like python:5 and sql:3 to see exact contribution percentages, or rank 13+ roles transparently with filters.",
      gradient: "linear-gradient(135deg, #ea580c 0%, #ff6b2c 58%, #fb923c 100%)",
      textColor: "#ffffff",
      mutedColor: "#ffedd5",
      primaryCta: { label: "Analyze Resume Skills", tab: "analyzer", bg: "#ffffff", color: "#9a3412" },
      secondaryCta: { label: "Explore Opportunities", tab: "explorer" },
      visualType: "matcher",
    },
    {
      id: "card-lab",
      tag: "05 / 05 · Bounded Agents & Lab",
      title: `5-Role Mission Control & ${contextF1} Context-Aware Micro F1`,
      description:
        "Bounded multi-agent tools require explicit human approval before writes, while Intelligence Lab evaluates 28 dev and held-out cases.",
      gradient: "linear-gradient(135deg, #1e1b4b 0%, #3730a3 60%, #4f46e5 100%)",
      textColor: "#ffffff",
      mutedColor: "#e0e7ff",
      primaryCta: { label: "Launch Mission Control", tab: "mission", bg: "#facc15", color: "#0f172a" },
      secondaryCta: { label: "View Evaluation Lab", tab: "lab" },
      visualType: "lab",
    },
  ];

  const currentCard = deckCards[activeCardIdx];
  const nextCard = deckCards[(activeCardIdx + 1) % deckCards.length];
  const thirdCard = deckCards[(activeCardIdx + 2) % deckCards.length];

  function handleFlipNext() {
    setActiveCardIdx((prev) => (prev + 1) % deckCards.length);
    setFlipTick((t) => t + 1);
  }

  function handleSelectCard(index: number) {
    if (index === activeCardIdx) {
      handleFlipNext();
      return;
    }
    setActiveCardIdx(index);
    setFlipTick((t) => t + 1);
  }

  function renderDeckVisual(type: HeroDeckCard["visualType"]) {
    if (type === "resume") {
      return (
        <svg viewBox="0 0 360 230" width="100%" style={{ maxWidth: "360px" }} role="img" aria-label="Tailored resume preview graphic">
          <rect x="34" y="18" width="210" height="194" rx="16" fill="#ffffff" />
          <rect x="52" y="36" width="105" height="12" rx="6" fill="#be185d" />
          <rect x="52" y="56" width="160" height="8" rx="4" fill="#cbd5e1" />
          <rect x="52" y="78" width="174" height="44" rx="10" fill="#fdf2f8" />
          <rect x="64" y="90" width="142" height="7" rx="3.5" fill="#db2777" />
          <rect x="64" y="104" width="110" height="7" rx="3.5" fill="#f472b6" />
          <rect x="52" y="134" width="66" height="24" rx="12" fill="#10b981" />
          <text x="85" y="150" textAnchor="middle" fill="#ffffff" fontSize="10" fontWeight="700">Python</text>
          <rect x="124" y="134" width="56" height="24" rx="12" fill="#6d28d9" />
          <text x="152" y="150" textAnchor="middle" fill="#ffffff" fontSize="10" fontWeight="700">FastAPI</text>
          <rect x="52" y="170" width="174" height="26" rx="13" fill="#0f172a" />
          <text x="139" y="187" textAnchor="middle" fill="#ffffff" fontSize="10" fontWeight="700">A4 PDF-Ready Sheet</text>
          <circle cx="290" cy="96" r="44" fill="#facc15" />
          <text x="290" y="92" textAnchor="middle" fill="#0f172a" fontSize="17" fontWeight="800">100%</text>
          <text x="290" y="108" textAnchor="middle" fill="#4318a8" fontSize="9" fontWeight="800">TRUTHFUL</text>
        </svg>
      );
    }
    if (type === "coach") {
      return (
        <svg viewBox="0 0 360 230" width="100%" style={{ maxWidth: "360px" }} role="img" aria-label="Interview confidence coach graphic">
          <rect x="24" y="24" width="312" height="182" rx="18" fill="#0f172a" />
          <text x="46" y="54" fill="#facc15" fontSize="12" fontWeight="800">SESSION CONFIDENCE PROGRESS</text>
          <rect x="46" y="68" width="268" height="14" rx="7" fill="#1e293b" />
          <rect x="46" y="68" width="208" height="14" rx="7" fill="#10b981" />
          <rect x="46" y="98" width="128" height="84" rx="12" fill="#1e293b" />
          <text x="60" y="124" fill="#ffffff" fontSize="11" fontWeight="700">Tech Questions</text>
          <text x="60" y="144" fill="#94a3b8" fontSize="10">Matched + Gaps</text>
          <rect x="60" y="156" width="84" height="16" rx="8" fill="#6d28d9" />
          <text x="102" y="168" textAnchor="middle" fill="#ffffff" fontSize="9" fontWeight="700">Key Points</text>
          <rect x="186" y="98" width="128" height="84" rx="12" fill="#1e293b" />
          <text x="200" y="124" fill="#f472b6" fontSize="11" fontWeight="700">STAR Framing</text>
          <text x="200" y="144" fill="#94a3b8" fontSize="10">Calm Pacing</text>
          <rect x="200" y="156" width="88" height="16" rx="8" fill="#facc15" />
          <text x="244" y="168" textAnchor="middle" fill="#0f172a" fontSize="9" fontWeight="800">78% Ready</text>
        </svg>
      );
    }
    if (type === "matcher") {
      return (
        <svg viewBox="0 0 360 230" width="100%" style={{ maxWidth: "360px" }} role="img" aria-label="Weighted skill matching graphic">
          <rect x="26" y="24" width="308" height="182" rx="18" fill="#431407" />
          <text x="48" y="54" fill="#ffedd5" fontSize="12" fontWeight="800">WEIGHTED COVERAGE MATH</text>
          <text x="48" y="84" fill="#ffffff" fontSize="11" fontWeight="700">Python (5x)</text>
          <rect x="140" y="72" width="166" height="14" rx="7" fill="#10b981" />
          <text x="48" y="116" fill="#ffffff" fontSize="11" fontWeight="700">SQL (3x)</text>
          <rect x="140" y="104" width="110" height="14" rx="7" fill="#facc15" />
          <text x="48" y="148" fill="#fed7aa" fontSize="11" fontWeight="700">Excel (2x)</text>
          <rect x="140" y="136" width="66" height="14" rx="7" fill="rgba(255,255,255,0.28)" />
          <rect x="48" y="168" width="258" height="24" rx="12" fill="#ffffff" />
          <text x="177" y="184" textAnchor="middle" fill="#9a3412" fontSize="11" fontWeight="800">
            5+3 / 10 = 80.0% Deterministic Coverage
          </text>
        </svg>
      );
    }
    if (type === "lab") {
      return (
        <svg viewBox="0 0 360 230" width="100%" style={{ maxWidth: "360px" }} role="img" aria-label="Mission control and evaluation lab graphic">
          <rect x="24" y="24" width="312" height="182" rx="18" fill="#0f172a" />
          <text x="46" y="54" fill="#a5b4fc" fontSize="12" fontWeight="800">INTELLIGENCE LAB BENCHMARK</text>
          <rect x="46" y="72" width="124" height="58" rx="12" fill="#1e293b" />
          <text x="108" y="96" textAnchor="middle" fill="#94a3b8" fontSize="10">Baseline F1</text>
          <text x="108" y="118" textAnchor="middle" fill="#f472b6" fontSize="18" fontWeight="800">{baselineF1}</text>
          <rect x="188" y="72" width="126" height="58" rx="12" fill="#312e81" />
          <text x="251" y="96" textAnchor="middle" fill="#e0e7ff" fontSize="10">Context-Aware</text>
          <text x="251" y="118" textAnchor="middle" fill="#facc15" fontSize="18" fontWeight="800">{contextF1}</text>
          <rect x="46" y="144" width="268" height="42" rx="12" fill="#1e293b" />
          <text x="180" y="169" textAnchor="middle" fill="#a7f3d0" fontSize="11" fontWeight="700">
            5 Bounded Agent Roles · Human-Approved Writes
          </text>
        </svg>
      );
    }
    return (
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
    );
  }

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

        {/* Interactive Flippable 5-Card Layered Deck */}
        <div className="hero-stage-wrap">
          <div className="hero-deck-container">
            <button
              type="button"
              className="hero-deck-back hero-deck-back-3"
              style={{ background: thirdCard.gradient }}
              aria-label={`Jump to card ${thirdCard.tag}`}
              onClick={() =>
                handleSelectCard((activeCardIdx + 2) % deckCards.length)
              }
            />
            <button
              type="button"
              className="hero-deck-back hero-deck-back-2"
              style={{ background: nextCard.gradient }}
              aria-label={`Flip to next card: ${nextCard.tag}`}
              onClick={handleFlipNext}
            />

            <div
              key={`${currentCard.id}-${flipTick}`}
              role="region"
              aria-label={`Featured highlight card ${currentCard.tag}`}
              className="hero-deck-front is-flipping"
              style={{
                background: currentCard.gradient,
                color: currentCard.textColor,
              }}
              onClick={handleFlipNext}
            >
              <div style={{ textAlign: "left" }}>
                <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginBottom: "1rem" }}>
                  <span
                    className="pill"
                    style={{
                      background:
                        currentCard.textColor === "#0f172a"
                          ? "rgba(15,23,42,0.12)"
                          : "rgba(255,255,255,0.18)",
                      color: currentCard.textColor,
                      borderColor: "transparent",
                    }}
                  >
                    {currentCard.tag}
                  </span>
                  <span
                    className="pill"
                    style={{
                      background:
                        healthStatus === "OK"
                          ? "rgba(16,185,129,0.26)"
                          : "rgba(239,68,68,0.28)",
                      color: currentCard.textColor,
                      borderColor: "transparent",
                    }}
                  >
                    API: {healthStatus}
                  </span>
                  <span
                    className="pill"
                    style={{
                      background:
                        currentCard.textColor === "#0f172a"
                          ? "rgba(15,23,42,0.1)"
                          : "rgba(255,255,255,0.16)",
                      color: currentCard.textColor,
                      borderColor: "transparent",
                    }}
                  >
                    {aiStatus}
                  </span>
                </div>

                <h3 style={{ fontSize: "1.75rem", margin: "0 0 0.65rem", lineHeight: 1.2 }}>
                  {currentCard.title}
                </h3>
                <p style={{ color: currentCard.mutedColor, margin: "0 0 1.25rem", fontSize: "0.96rem" }}>
                  {currentCard.description}
                </p>

                <div style={{ display: "flex", gap: "0.65rem", flexWrap: "wrap", alignItems: "center" }}>
                  <button
                    type="button"
                    className="btn"
                    style={{
                      background: currentCard.primaryCta.bg,
                      color: currentCard.primaryCta.color,
                    }}
                    onClick={(e) => {
                      e.stopPropagation();
                      onNavigate(currentCard.primaryCta.tab);
                    }}
                  >
                    {currentCard.primaryCta.label}
                  </button>
                  <button
                    type="button"
                    className="btn"
                    style={{
                      background:
                        currentCard.textColor === "#0f172a"
                          ? "rgba(15,23,42,0.12)"
                          : "rgba(255,255,255,0.16)",
                      color: currentCard.textColor,
                    }}
                    onClick={(e) => {
                      e.stopPropagation();
                      onNavigate(currentCard.secondaryCta.tab);
                    }}
                  >
                    {currentCard.secondaryCta.label}
                  </button>
                  <button
                    type="button"
                    className="btn"
                    style={{
                      background: "transparent",
                      color: currentCard.textColor,
                      border: `1px solid ${
                        currentCard.textColor === "#0f172a"
                          ? "rgba(15,23,42,0.3)"
                          : "rgba(255,255,255,0.35)"
                      }`,
                    }}
                    onClick={(e) => {
                      e.stopPropagation();
                      handleFlipNext();
                    }}
                  >
                    Flip Card →
                  </button>
                </div>
              </div>

              <div style={{ display: "flex", justifyContent: "center" }}>
                {renderDeckVisual(currentCard.visualType)}
              </div>
            </div>
          </div>

          <div className="deck-controls" aria-label="Hero card stack navigation">
            <span className="muted" style={{ fontSize: "0.82rem" }}>
              Click card or dots to flip ({activeCardIdx + 1} / {deckCards.length}):
            </span>
            {deckCards.map((card, idx) => (
              <button
                key={card.id}
                type="button"
                className="deck-dot"
                aria-label={`Show card ${idx + 1}: ${card.tag}`}
                aria-current={idx === activeCardIdx ? "true" : undefined}
                onClick={() => handleSelectCard(idx)}
              />
            ))}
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
          {/* Box 1: Individual 3D Flippable Skill Coverage Card */}
          <div
            className="flip-box-scene"
            data-testid="insights-flip-card-1"
            role="button"
            tabIndex={0}
            aria-pressed={skillCardFlipped}
            aria-label="Flip Skill Coverage & Readiness card"
            onClick={() => setSkillCardFlipped((prev) => !prev)}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                setSkillCardFlipped((prev) => !prev);
              }
            }}
          >
            <div className={`flip-box-inner${skillCardFlipped ? " is-flipped" : ""}`}>
              <div className="card flip-box-face flip-box-front">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "0.5rem", flexWrap: "wrap" }}>
                  <h4 style={{ margin: 0, fontSize: "1.1rem" }}>
                    {analyticsTab === "skills" ? "Skill Coverage & Readiness" : "Tracked Pipeline Metrics"}
                  </h4>
                  <div style={{ display: "flex", gap: "0.35rem", alignItems: "center", flexWrap: "wrap" }}>
                    <button
                      type="button"
                      className="nav-tab"
                      style={{
                        background: analyticsTab === "skills" ? "var(--primary)" : "var(--surface-muted)",
                        color: analyticsTab === "skills" ? "#ffffff" : "var(--text-muted)",
                      }}
                      onClick={(e) => {
                        e.stopPropagation();
                        setAnalyticsTab("skills");
                      }}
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
                      onClick={(e) => {
                        e.stopPropagation();
                        setAnalyticsTab("pipeline");
                      }}
                    >
                      Pipeline
                    </button>
                    <span className="flip-hint-pill">Flip ↻</span>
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

              <div className="card flip-box-face flip-box-back">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "0.5rem" }}>
                  <h4 style={{ margin: 0, fontSize: "1.1rem" }}>Transparent Match Scoring</h4>
                  <span className="flip-hint-pill">Flip Back ↺</span>
                </div>
                <p className="muted" style={{ margin: "0.35rem 0 0.9rem", fontSize: "0.84rem" }}>
                  Exact skill coverage computed deterministically — zero fabricated scores.
                </p>
                <div className="flip-minimal-list">
                  <div className="flip-minimal-row">
                    <span className="flip-minimal-dot" style={{ background: "#6d28d9" }} />
                    <div>
                      <strong>Weighted Skill Priority</strong>
                      <p className="muted">See which missing skills impact your shortlist chances most.</p>
                    </div>
                  </div>
                  <div className="flip-minimal-row">
                    <span className="flip-minimal-dot" style={{ background: "#f43f8e" }} />
                    <div>
                      <strong>Honest Gap Detection</strong>
                      <p className="muted">Unclear job descriptions flag insufficient info instead of guessing.</p>
                    </div>
                  </div>
                  <div className="flip-minimal-row">
                    <span className="flip-minimal-dot" style={{ background: "#facc15" }} />
                    <div>
                      <strong>Instant PDF &amp; Text Sync</strong>
                      <p className="muted">Test any resume draft against target roles in seconds.</p>
                    </div>
                  </div>
                </div>
                <div style={{ marginTop: "auto", paddingTop: "0.95rem" }}>
                  <button
                    type="button"
                    className="btn"
                    onClick={(e) => {
                      e.stopPropagation();
                      onNavigate("analyzer");
                    }}
                  >
                    Open Resume Analyzer &rarr;
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Box 2: Individual 3D Flippable Hiring Readiness Card */}
          <div
            className="flip-box-scene"
            data-testid="insights-flip-card-2"
            role="button"
            tabIndex={0}
            aria-pressed={readinessCardFlipped}
            aria-label="Flip Optimizing Hiring Readiness card"
            onClick={() => setReadinessCardFlipped((prev) => !prev)}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                setReadinessCardFlipped((prev) => !prev);
              }
            }}
          >
            <div className={`flip-box-inner${readinessCardFlipped ? " is-flipped" : ""}`}>
              <div className="card flip-box-face flip-box-front">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "0.5rem", flexWrap: "wrap" }}>
                  <h4 style={{ margin: 0, fontSize: "1.1rem" }}>Optimizing Hiring Readiness</h4>
                  <div style={{ display: "flex", gap: "0.35rem", alignItems: "center" }}>
                    <span className="pill pill-accent">Live Metrics</span>
                    <span className="flip-hint-pill">Flip ↻</span>
                  </div>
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

              <div className="card flip-box-face flip-box-back">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "0.5rem" }}>
                  <h4 style={{ margin: 0, fontSize: "1.1rem" }}>End-to-End Hiring Autopilot</h4>
                  <span className="flip-hint-pill">Flip Back ↺</span>
                </div>
                <p className="muted" style={{ margin: "0.35rem 0 0.9rem", fontSize: "0.84rem" }}>
                  Save your qualifications once — X Hiring handles matching, tailored resumes, and interview prep.
                </p>

                <div className="metric-pair" style={{ margin: "0 0 0.9rem" }}>
                  <div className="flip-soft-box flip-soft-yellow">
                    <strong>Tailored Resumes</strong>
                    <p>Clean ATS-ready drafts built strictly from your verified skills.</p>
                  </div>
                  <div className="flip-soft-box flip-soft-pink">
                    <strong>Interview Coach</strong>
                    <p>Company-specific technical Q&amp;A, STAR scripts, and confidence prep.</p>
                  </div>
                </div>

                <div className="flip-minimal-row" style={{ marginBottom: "0.4rem" }}>
                  <span className="flip-minimal-dot" style={{ background: "#10b981" }} />
                  <div>
                    <strong>Context-Aware Accuracy ({contextF1} F1)</strong>
                    <p className="muted">Filters out negated skills cleanly while tracking every application.</p>
                  </div>
                </div>

                <div style={{ marginTop: "auto", paddingTop: "0.85rem", display: "flex", gap: "0.6rem", flexWrap: "wrap" }}>
                  <button
                    type="button"
                    className="btn"
                    onClick={(e) => {
                      e.stopPropagation();
                      onNavigate("copilot");
                    }}
                  >
                    Launch Autopilot &rarr;
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={(e) => {
                      e.stopPropagation();
                      onNavigate("lab");
                    }}
                  >
                    Inspect F1 Lab
                  </button>
                </div>
              </div>
            </div>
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

      {/* Testimonials — Coupled Endless Snake Loop */}
      <section aria-labelledby="quotes-heading">
        <div className="section-head">
          <h3 id="quotes-heading">Built for Everyone Looking for Their Next Role</h3>
          <p>
            Designed for freshers, career switchers, and experienced professionals alike. Scroll or drag either row to move both rows together in an endless snake loop.
          </p>
        </div>

        <div className="snake-controls" aria-label="Testimonials snake scroll controls">
          <button
            type="button"
            className="btn btn-secondary"
            style={{ padding: "0.38rem 0.9rem", fontSize: "0.82rem" }}
            aria-label="Scroll snake backward"
            onClick={() => shiftSnakeBy(-260)}
          >
            &lsaquo; Scroll Left
          </button>
          <span className="pill">
            Endless Snake Loop &middot; Top &larr; &harr; &rarr; Bottom
          </span>
          <button
            type="button"
            className="btn btn-secondary"
            style={{ padding: "0.38rem 0.9rem", fontSize: "0.82rem" }}
            aria-label={snakePaused ? "Resume snake loop" : "Pause snake loop"}
            onClick={() => setSnakePaused((prev) => !prev)}
          >
            {snakePaused ? "Resume Loop" : "Pause Loop"}
          </button>
          <button
            type="button"
            className="btn btn-secondary"
            style={{ padding: "0.38rem 0.9rem", fontSize: "0.82rem" }}
            aria-label="Scroll snake forward"
            onClick={() => shiftSnakeBy(260)}
          >
            Scroll Right &rsaquo;
          </button>
        </div>

        <div
          className={`snake-marquee-stage${snakeDragging ? " is-dragging" : ""}`}
          onMouseEnter={() => setSnakeHovering(true)}
          onMouseLeave={() => setSnakeHovering(false)}
        >
          {/* Top Snake Row (glides Left as offset increases) */}
          <div
            className="snake-row-viewport"
            onWheel={(e) => handleSnakeWheel(e, 1)}
            onPointerDown={(e) => handleSnakePointerDown(e, -1)}
            onPointerMove={handleSnakePointerMove}
            onPointerUp={handleSnakePointerEnd}
            onPointerCancel={handleSnakePointerEnd}
          >
            <div
              ref={topTrackRef}
              className="snake-row-track"
              data-testid="snake-row-top"
              style={{
                transform: `translate3d(-${snakeOffset}px, 0, 0)`,
              }}
            >
              {[0, 1, 2].map((copyIdx) =>
                TESTIMONIALS.slice(0, 3).map((item) => (
                  <article
                    key={`top-${copyIdx}-${item.author}`}
                    className="quote-card snake-quote-card"
                    aria-hidden={copyIdx !== 0 ? true : undefined}
                  >
                    <div>
                      <div className="quote-mark" aria-hidden="true">&ldquo;</div>
                      <p style={{ margin: "0.35rem 0 0", fontSize: "0.92rem" }}>{item.quote}</p>
                    </div>
                    <div>
                      <strong style={{ display: "block", fontSize: "0.9rem" }}>{item.author}</strong>
                      <span className="muted" style={{ fontSize: "0.8rem" }}>{item.role}</span>
                    </div>
                  </article>
                ))
              )}
            </div>
          </div>

          {/* Bottom Snake Row (coupled opposite direction — glides Right as offset increases) */}
          <div
            className="snake-row-viewport"
            onWheel={(e) => handleSnakeWheel(e, -1)}
            onPointerDown={(e) => handleSnakePointerDown(e, 1)}
            onPointerMove={handleSnakePointerMove}
            onPointerUp={handleSnakePointerEnd}
            onPointerCancel={handleSnakePointerEnd}
          >
            <div
              className="snake-row-track"
              data-testid="snake-row-bottom"
              style={{
                transform: `translate3d(-${Math.max(0, snakeLoopWidth - snakeOffset)}px, 0, 0)`,
              }}
            >
              {[0, 1, 2].map((copyIdx) =>
                TESTIMONIALS.slice(3, 6).map((item) => (
                  <article
                    key={`bottom-${copyIdx}-${item.author}`}
                    className="quote-card snake-quote-card"
                    aria-hidden={copyIdx !== 0 ? true : undefined}
                  >
                    <div>
                      <div className="quote-mark" aria-hidden="true">&ldquo;</div>
                      <p style={{ margin: "0.35rem 0 0", fontSize: "0.92rem" }}>{item.quote}</p>
                    </div>
                    <div>
                      <strong style={{ display: "block", fontSize: "0.9rem" }}>{item.author}</strong>
                      <span className="muted" style={{ fontSize: "0.8rem" }}>{item.role}</span>
                    </div>
                  </article>
                ))
              )}
            </div>
          </div>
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
