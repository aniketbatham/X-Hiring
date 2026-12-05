import { useEffect, useState } from "react";
import { fetchEvaluationResults } from "../api";
import type { EvaluationResponse } from "../types";

export function IntelligenceLab() {
  const [data, setData] = useState<EvaluationResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [splitFilter, setSplitFilter] = useState<"all" | "development" | "held_out">("all");
  const [failuresOnly, setFailuresOnly] = useState(false);

  async function loadResults() {
    setError(null);
    setLoading(true);
    try {
      const resp = await fetchEvaluationResults();
      setData(resp);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load evaluation metrics."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadResults();
  }, []);

  if (loading) {
    return (
      <section className="card">
        <h2>Intelligence Lab</h2>
        <p className="muted">Running benchmark evaluation...</p>
      </section>
    );
  }

  if (error || !data) {
    return (
      <section className="card">
        <h2>Intelligence Lab</h2>
        <div role="alert" className="alert alert-error">
          {error ?? "Evaluation results unavailable."}
        </div>
      </section>
    );
  }

  const filteredExamples = data.examples.filter((ex) => {
    if (splitFilter !== "all" && ex.split !== splitFilter) return false;
    if (failuresOnly && ex.context_is_exact_match) return false;
    return true;
  });

  return (
    <div>
      <section className="card" aria-labelledby="lab-heading">
        <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}>
          <h2 id="lab-heading" style={{ margin: 0 }}>
            Intelligence Lab &amp; Evaluation
          </h2>
          <span className="pill">{data.dataset_version}</span>
        </div>
        <p className="muted" style={{ marginTop: "0.4rem" }}>
          {data.proficiency_note}
        </p>

        <div className="stats-grid" style={{ marginTop: "0.75rem" }}>
          <div className="stat-box">
            <span className="stat-label">Total Synthetic Cases</span>
            <strong className="stat-value">{data.total_examples}</strong>
          </div>
          <div className="stat-box">
            <span className="stat-label">Development Split</span>
            <strong className="stat-value">{data.development_count}</strong>
          </div>
          <div className="stat-box">
            <span className="stat-label">Held-Out Split</span>
            <strong className="stat-value">{data.held_out_count}</strong>
          </div>
          <div className="stat-box">
            <span className="stat-label">Context Failure Cases</span>
            <strong className="stat-value">{data.failure_cases.length}</strong>
          </div>
        </div>
      </section>

      <section className="card" aria-labelledby="metrics-table-heading">
        <h3 id="metrics-table-heading">Keyword Baseline vs Context-Aware Rules</h3>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Split</th>
                <th>Cases</th>
                <th>Method</th>
                <th>TP / FP / FN</th>
                <th>Precision</th>
                <th>Recall</th>
                <th>Micro F1</th>
              </tr>
            </thead>
            <tbody>
              {data.splits.flatMap((s) => [
                <tr key={`${s.split}-base`}>
                  <td>{s.split}</td>
                  <td>{s.example_count}</td>
                  <td>Keyword Baseline</td>
                  <td>
                    {s.baseline.tp} / {s.baseline.fp} / {s.baseline.fn}
                  </td>
                  <td>{s.baseline.precision}%</td>
                  <td>{s.baseline.recall}%</td>
                  <td>{s.baseline.f1}%</td>
                </tr>,
                <tr key={`${s.split}-ctx`}>
                  <td>{s.split}</td>
                  <td>{s.example_count}</td>
                  <td><strong>Context-Aware</strong></td>
                  <td>
                    {s.context_aware.tp} / {s.context_aware.fp} / {s.context_aware.fn}
                  </td>
                  <td>{s.context_aware.precision}%</td>
                  <td>{s.context_aware.recall}%</td>
                  <td><strong>{s.context_aware.f1}%</strong></td>
                </tr>,
              ])}
            </tbody>
          </table>
        </div>

        <h4 style={{ marginTop: "1rem", marginBottom: "0.4rem" }}>Documented Limitations</h4>
        <ul>
          {data.limitations.map((lim) => (
            <li key={lim} className="muted">
              {lim}
            </li>
          ))}
        </ul>
      </section>

      <section className="card" aria-labelledby="inspector-heading">
        <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.75rem", alignItems: "center" }}>
          <h3 id="inspector-heading" style={{ margin: 0 }}>
            Case Inspector ({filteredExamples.length})
          </h3>
          <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap", alignItems: "center" }}>
            <select
              aria-label="Filter by split"
              value={splitFilter}
              onChange={(e) =>
                setSplitFilter(e.target.value as "all" | "development" | "held_out")
              }
              style={{ width: "auto" }}
            >
              <option value="all">All Splits</option>
              <option value="development">Development Only</option>
              <option value="held_out">Held-Out Only</option>
            </select>
            <label style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem", margin: 0 }}>
              <input
                type="checkbox"
                style={{ width: "auto" }}
                checked={failuresOnly}
                onChange={(e) => setFailuresOnly(e.target.checked)}
              />
              Failures Only
            </label>
          </div>
        </div>

        <div style={{ display: "grid", gap: "0.85rem", marginTop: "1rem" }}>
          {filteredExamples.map((ex) => (
            <article
              key={ex.example_id}
              style={{
                border: "1px solid var(--border)",
                borderRadius: "10px",
                padding: "0.9rem",
                background: "var(--surface-muted)",
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}>
                <strong>
                  {ex.example_id} ({ex.split} · {ex.category})
                </strong>
                <span className={`pill ${ex.context_is_exact_match ? "pill-matched" : "pill-missing"}`}>
                  {ex.context_is_exact_match ? "Exact Match" : "Failure Case"}
                </span>
              </div>
              <p style={{ margin: "0.4rem 0" }}>{ex.text}</p>
              <div className="muted" style={{ fontSize: "0.85rem" }}>
                Expected: {ex.expected_skills.join(", ") || "none"} | Baseline:{" "}
                {ex.baseline_predicted.join(", ") || "none"} | Context-Aware:{" "}
                {ex.context_predicted.join(", ") || "none"}
              </div>
              {ex.evidence.length > 0 && (
                <ul className="pill-list" style={{ marginTop: "0.5rem" }}>
                  {ex.evidence.map((ev, idx) => (
                    <li
                      key={`${ex.example_id}-${ev.skill}-${idx}`}
                      className={`pill ${ev.supported ? "pill-matched" : "pill-missing"}`}
                    >
                      {ev.skill} [{ev.label}]
                    </li>
                  ))}
                </ul>
              )}
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}
