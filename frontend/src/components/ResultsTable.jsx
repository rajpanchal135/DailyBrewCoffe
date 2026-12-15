import React from "react";

export default function ResultsTable({ summary }) {
  if (!summary) return null;

  const rows = [
    { label: "Baseline (Full KB + BIG)", data: summary.baseline },
    { label: "Optimized (Cache + BM25 + Skip + Router)", data: summary.optimized },
  ];

  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Version</th>
            <th>Avg input tokens</th>
            <th>Avg output tokens</th>
            <th>Est. cost / 1,000 Qs (₹)</th>
            <th>Avg latency (s)</th>
            <th>Good answers (out of {summary.baseline?.total || 15})</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.label}>
              <td><strong>{r.label}</strong></td>
              <td>{r.data.avg_input_tokens}</td>
              <td>{r.data.avg_output_tokens}</td>
              <td>₹{r.data.est_cost_per_1000_inr}</td>
              <td>{r.data.avg_latency_s}s</td>
              <td>{r.data.good_answers} / {r.data.total}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
