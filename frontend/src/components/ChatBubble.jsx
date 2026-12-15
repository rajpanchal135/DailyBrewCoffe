import React from "react";
import StatBadge from "./StatBadge.jsx";

export default function ChatBubble({ item }) {
  if (item.role === "user") {
    return (
      <div className="bubble bubble-user">
        <div>{item.text}</div>
      </div>
    );
  }

  const routeTone =
    item.route_used === "cached" || item.route_used === "skipped"
      ? "ok"
      : item.route_used === "big"
      ? "warn"
      : "muted";

  return (
    <div className="bubble bubble-bot">
      <div>{item.text}</div>
      <div className="bubble-meta">
        <StatBadge label={`route: ${item.route_used}`} tone={routeTone} />
        {item.model && <span>{item.model}</span>}
        <span>in: {item.input_tokens} tok</span>
        <span>out: {item.output_tokens} tok</span>
        <span>{item.latency_s}s</span>
        <span>₹{Number(item.cost_inr || 0).toFixed(4)}</span>
        {item.retrieved_ids &&
          item.retrieved_ids.map((id) => (
            <StatBadge key={id} label={id} tone="muted" />
          ))}
      </div>
    </div>
  );
}
