import React from "react";

export default function StatBadge({ label, tone = "muted" }) {
  return <span className={`badge badge-${tone}`}>{label}</span>;
}
