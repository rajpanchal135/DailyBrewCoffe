import React, { useEffect, useState } from "react";
import { api } from "../api.js";
import ResultsTable from "../components/ResultsTable.jsx";

export default function Eval() {
  const [summary, setSummary] = useState(null);
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [judging, setJudging] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [toast, setToast] = useState("");
  const [error, setError] = useState("");

  const loadSummary = async (showToast = false) => {
    setRefreshing(true);
    setError("");
    try {
      const data = await api.getEvalSummary();
      setSummary(data.summary);
      setResults(data.results || []);
      if (showToast) {
        setToast("Results refreshed.");
        setTimeout(() => setToast(""), 2500);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadSummary(false);
  }, []);

  const handleRunEval = async (mode = "all") => {
    setLoading(true);
    setError("");
    setToast("");
    try {
      const data = await api.runEval(mode);
      setSummary(data.summary);
      setResults(data.results || []);
      setToast(
        mode === "optimized"
          ? "Optimized 15-question evaluation completed."
          : "Full 15-question evaluation completed."
      );
      setTimeout(() => setToast(""), 3000);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleScore = async (index, version, good) => {
    try {
      const data = await api.scoreEval(index, version, good);
      setSummary(data.summary);
      setResults(data.results || []);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleAutoJudge = async () => {
    setJudging(true);
    setError("");
    setToast("");
    try {
      const data = await api.judgeEval();
      setSummary(data.summary);
      setResults(data.results || []);
      setToast("Auto-Judge completed for all 15 questions.");
      setTimeout(() => setToast(""), 3000);
    } catch (err) {
      setError(err.message);
    } finally {
      setJudging(false);
    }
  };

  const tokenSavingsPct =
    summary?.baseline?.avg_input_tokens > 0
      ? Math.round(
          ((summary.baseline.avg_input_tokens - summary.optimized.avg_input_tokens) /
            summary.baseline.avg_input_tokens) *
            100
        )
      : null;

  const costSavingsPct =
    summary?.baseline?.est_cost_per_1000_inr > 0
      ? Math.round(
          ((summary.baseline.est_cost_per_1000_inr - summary.optimized.est_cost_per_1000_inr) /
            summary.baseline.est_cost_per_1000_inr) *
            100
        )
      : null;

  return (
    <div>
      {summary && (
        <div className="kpi-grid">
          <div className="kpi-card">
            <div className="kpi-label">Input Token Savings</div>
            <div className="kpi-value">{tokenSavingsPct !== null ? `${tokenSavingsPct}%` : "—"}</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Cost Savings / 1k Qs</div>
            <div className="kpi-value">{costSavingsPct !== null ? `${costSavingsPct}%` : "—"}</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Optimized Avg Latency</div>
            <div className="kpi-value">{summary.optimized.avg_latency_s}s</div>
          </div>
        </div>
      )}

      <div className="card">
        <div className="row" style={{ justifyContent: "space-between" }}>
          <h2 style={{ margin: 0 }}>15-Question Evaluation</h2>
          <div className="row">
            <button
              type="button"
              className="btn-secondary"
              onClick={() => loadSummary(true)}
              disabled={refreshing || loading}
            >
              {refreshing ? "Refreshing..." : "Refresh"}
            </button>
            <button
              type="button"
              className="btn-secondary"
              onClick={() => handleRunEval("optimized")}
              disabled={loading}
              title="Re-runs Optimized only (~3-5s)"
            >
              {loading ? "Running..." : "Run Optimized (~5s)"}
            </button>
            <button
              type="button"
              className="btn-secondary"
              onClick={handleAutoJudge}
              disabled={judging || loading || results.length === 0}
              title="Score all 15 answers automatically using SMALL_MODEL"
            >
              {judging ? "Judging..." : "Auto-Judge (AI)"}
            </button>
            <button
              type="button"
              className="btn-primary"
              onClick={() => handleRunEval("all")}
              disabled={loading}
            >
              {loading ? "Running 15 Questions..." : "Run Full Eval"}
            </button>
          </div>
        </div>

        {loading && (
          <p className="muted" style={{ marginTop: 10 }}>
            Running evaluation concurrently (Optimized ~5s; Full Eval ~45–60s on free tier). Please wait...
          </p>
        )}
        {toast && (
          <div style={{ marginTop: 10 }}>
            <span className="toast">{toast}</span>
          </div>
        )}
        {error && <p className="error-text">{error}</p>}

        <div style={{ marginTop: 14 }}>
          {summary ? (
            <ResultsTable summary={summary} />
          ) : (
            <p className="muted">No evaluation run yet. Click &quot;Run Evaluation&quot; or run `backend/eval/run_eval.py`.</p>
          )}
        </div>
      </div>

      {results.map((row) => (
        <div key={row.index} className="card">
          <strong>Q{row.index + 1}: {row.question}</strong>
          <p className="muted" style={{ margin: "4px 0 10px" }}>
            <strong>Expected:</strong> {row.expected}
          </p>
          <div className="row" style={{ alignItems: "stretch" }}>
            <div style={{ flex: 1, minWidth: 260 }}>
              <div className="muted">
                Baseline ({row.baseline.input_tokens} in / {row.baseline.output_tokens} out / {row.baseline.latency_s}s)
              </div>
              <p>{row.baseline.answer}</p>
              {row.baseline.judge_reason && (
                <p className="muted" style={{ fontSize: "0.8rem" }}>{row.baseline.judge_reason}</p>
              )}
              <div className="row">
                <button
                  className={row.baseline.good === true ? "btn-primary" : "btn-secondary"}
                  onClick={() => handleScore(row.index, "baseline", true)}
                >
                  Good
                </button>
                <button
                  className={row.baseline.good === false ? "btn-primary" : "btn-secondary"}
                  onClick={() => handleScore(row.index, "baseline", false)}
                >
                  Bad
                </button>
              </div>
            </div>
            <div style={{ flex: 1, minWidth: 260 }}>
              <div className="muted">
                Optimized [{row.optimized.route_used}] ({row.optimized.input_tokens} in / {row.optimized.output_tokens} out / {row.optimized.latency_s}s)
              </div>
              <p>{row.optimized.answer}</p>
              {row.optimized.judge_reason && (
                <p className="muted" style={{ fontSize: "0.8rem" }}>{row.optimized.judge_reason}</p>
              )}
              <div className="row">
                <button
                  className={row.optimized.good === true ? "btn-primary" : "btn-secondary"}
                  onClick={() => handleScore(row.index, "optimized", true)}
                >
                  Good
                </button>
                <button
                  className={row.optimized.good === false ? "btn-primary" : "btn-secondary"}
                  onClick={() => handleScore(row.index, "optimized", false)}
                >
                  Bad
                </button>
              </div>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
