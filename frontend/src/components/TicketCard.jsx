import React, { useState } from "react";
import StatBadge from "./StatBadge.jsx";

export default function TicketCard({ item, onSave }) {
  const [draft, setDraft] = useState(item.reply_draft || item.suggested_reply || "");
  const [saving, setSaving] = useState(false);
  const [copied, setCopied] = useState(false);

  const handleSave = async (newStatus = null) => {
    setSaving(true);
    try {
      await onSave(item.ticket_id, draft, newStatus);
    } finally {
      setSaving(false);
    }
  };

  const handleCopy = async () => {
    await navigator.clipboard.writeText(draft);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  const o = item.latest_order;

  return (
    <div className="card">
      <div className="row" style={{ justifyContent: "space-between" }}>
        <div>
          <strong>{item.ticket_id}</strong>{" "}
          <span className="muted">
            • {item.channel} • {item.customer_phone} • {item.created_at}
          </span>
        </div>
        <div className="row">
          {item.is_delayed && <StatBadge label="Delayed >7d" tone="danger" />}
          {item.open_ticket_count > 1 && (
            <StatBadge label={`Multi-Ticket (${item.open_ticket_count})`} tone="warn" />
          )}
          <StatBadge label={item.status} tone={item.status === "open" ? "warn" : "ok"} />
        </div>
      </div>

      <p style={{ margin: "10px 0" }}>
        <strong>Customer:</strong> {item.message}
      </p>

      {o ? (
        <p className="muted" style={{ margin: "4px 0" }}>
          <strong>Latest Order:</strong> {o.order_id} | {o.status} | {o.items} (₹{o.total}) |{" "}
          {o.courier || "Not dispatched"}
          {o.awb ? ` • AWB: ${o.awb}` : ""}
        </p>
      ) : (
        <p className="muted" style={{ margin: "4px 0" }}>
          <strong>Latest Order:</strong> No orders found for this phone.
        </p>
      )}

      <textarea value={draft} onChange={(e) => setDraft(e.target.value)} />

      <div className="row">
        <button className="btn-secondary" disabled={saving} onClick={() => handleSave(null)}>
          {saving ? "Saving..." : "Save Draft"}
        </button>
        <button className="btn-primary" disabled={saving} onClick={() => handleSave("closed")}>
          Mark Closed
        </button>
        <button className="btn-chip" type="button" onClick={handleCopy}>
          {copied ? "Copied!" : "Copy Reply"}
        </button>
      </div>
    </div>
  );
}
