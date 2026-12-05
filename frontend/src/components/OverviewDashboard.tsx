import { useEffect, useState } from "react";
import {
  fetchApplications,
  fetchCopilotNotifications,
  fetchEvaluationResults,
  fetchHealth,
} from "../api";

interface OverviewDashboardProps {
  onNavigate: (
    tab:
      | "overview"
      | "analyzer"
      | "explorer"
      | "tracker"
      | "mission"
      | "lab"
      | "copilot"
      | "coach"
  ) => void;
  onUnreadCountChange?: (count: number) => void;
}

export function OverviewDashboard({
  onNavigate,
  onUnreadCountChange,
}: OverviewDashboardProps) {
  const [healthStatus, setHealthStatus] = useState<string>("Checking...");
  const [aiStatus, setAiStatus] = useState<string>("Offline");
  const [totalApps, setTotalApps] = useState<number>(0);
  const [unreadAlerts, setUnreadAlerts] = useState<number>(0);
  const [contextF1, setContextF1] = useState<string>("—");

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
        setAiStatus(hRes.value.ai_enabled ? "Gemini Enabled" : "Offline Deterministic");
      } else {
        setHealthStatus("Backend Offline");
      }
      if (aRes.status === "fulfilled") {
        setTotalApps(aRes.value.analytics.total);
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
      }
    }
    void loadSummary();
    return () => {
      active = false;
    };
  }, []);

  return (
    <div>
      <section className="card hero-card" aria-labelledby="overview-heading">
        <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "1rem", alignItems: "center" }}>
          <div>
            <h2 id="overview-heading" style={{ margin: 0 }}>
              Career Intelligence Overview
            </h2>
            <p className="muted" style={{ margin: "0.35rem 0 0" }}>
              Deterministic skill matching, auto-tailored application copilot, multi-agent missions, and confidence-building interview prep.
            </p>
          </div>
          <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
            <span className={`pill ${healthStatus === "OK" ? "pill-matched" : "pill-missing"}`}>
              API: {healthStatus}
            </span>
            <span className="pill">{aiStatus}</span>
          </div>
        </div>

        <div className="stats-grid" style={{ marginTop: "1.1rem" }}>
          <div className="stat-box">
            <span className="stat-label">Tracked Applications</span>
            <strong className="stat-value">{totalApps}</strong>
          </div>
          <div className="stat-box">
            <span className="stat-label">Copilot Match Alerts</span>
            <strong className="stat-value">{unreadAlerts}</strong>
          </div>
          <div className="stat-box">
            <span className="stat-label">Extractor Micro F1</span>
            <strong className="stat-value">{contextF1}</strong>
          </div>
          <div className="stat-box">
            <span className="stat-label">Scoring Integrity</span>
            <strong className="stat-value">100% Deterministic</strong>
          </div>
        </div>
      </section>

      <div className="grid-cards-2">
        <section className="card">
          <h3>1. Resume &amp; Gap Analyzer</h3>
          <p className="muted">
            Upload a text PDF or paste your resume to calculate standard or weighted job coverage and get career advice.
          </p>
          <button
            type="button"
            className="btn"
            onClick={() => onNavigate("analyzer")}
          >
            Open Resume Analyzer
          </button>
        </section>

        <section className="card">
          <h3>2. Qualification Copilot &amp; Auto-Tailor</h3>
          <p className="muted">
            Save your qualifications, scan new opportunities, review auto-tailored resume drafts, and apply in 1 click.
          </p>
          <button
            type="button"
            className="btn"
            onClick={() => onNavigate("copilot")}
          >
            Open Smart Copilot {unreadAlerts > 0 ? `(${unreadAlerts} new)` : ""}
          </button>
        </section>

        <section className="card">
          <h3>3. Interview &amp; Confidence Coach</h3>
          <p className="muted">
            Practice company-specific technical questions, boost core knowledge, and sharpen communication confidence.
          </p>
          <button
            type="button"
            className="btn"
            onClick={() => onNavigate("coach")}
          >
            Open Interview Coach
          </button>
        </section>

        <section className="card">
          <h3>4. Mission Control &amp; Intelligence Lab</h3>
          <p className="muted">
            Launch bounded 5-role missions with explicit approval or inspect baseline vs context-aware F1 benchmarks.
          </p>
          <div style={{ display: "flex", gap: "0.6rem", flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn"
              onClick={() => onNavigate("mission")}
            >
              Mission Control
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => onNavigate("lab")}
            >
              Intelligence Lab
            </button>
          </div>
        </section>
      </div>
    </div>
  );
}
