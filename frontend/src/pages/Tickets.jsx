import React, { useEffect, useState } from "react";
import { api } from "../api.js";
import StatBadge from "../components/StatBadge.jsx";
import TicketCard from "../components/TicketCard.jsx";

export default function Tickets() {
  const [status, setStatus] = useState("open");
  const [channel, setChannel] = useState("all");
  const [searchText, setSearchText] = useState("");
  const [multiOnly, setMultiOnly] = useState(false);
  const [tickets, setTickets] = useState([]);
  const [multiCustomers, setMultiCustomers] = useState([]);
  const [toast, setToast] = useState("");
  const [error, setError] = useState("");

  const loadData = async (selectedStatus = status) => {
    setError("");
    try {
      const [tList, mList] = await Promise.all([
        api.getTickets(selectedStatus),
        api.getMultiTicketCustomers(),
      ]);
      setTickets(tList);
      setMultiCustomers(mList);
    } catch (err) {
      setError(err.message);
    }
  };

  useEffect(() => {
    loadData(status);
  }, [status]);

  const handleSave = async (ticketId, draft, newStatus) => {
    await api.saveTicketDraft(ticketId, draft, newStatus);
    setToast(
      newStatus === "closed"
        ? `Ticket ${ticketId} marked closed.`
        : `Draft saved for ${ticketId}.`
    );
    setTimeout(() => setToast(""), 2500);
    await loadData(status);
  };

  const q = searchText.trim().toLowerCase();
  const visibleTickets = tickets.filter((t) => {
    if (multiOnly && t.open_ticket_count <= 1) return false;
    if (channel !== "all" && t.channel !== channel) return false;
    if (
      q &&
      !t.ticket_id.toLowerCase().includes(q) &&
      !t.customer_phone.toLowerCase().includes(q) &&
      !t.message.toLowerCase().includes(q)
    ) {
      return false;
    }
    return true;
  });

  const delayedCount = visibleTickets.filter((t) => t.is_delayed).length;

  return (
    <div>
      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">Visible Tickets</div>
          <div className="kpi-value">{visibleTickets.length}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Delayed Orders (&gt;7d)</div>
          <div className="kpi-value">{delayedCount}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Multi-Ticket Customers</div>
          <div className="kpi-value">{multiCustomers.length}</div>
        </div>
      </div>

      <div className="card">
        <div className="row" style={{ justifyContent: "space-between", marginBottom: 10 }}>
          <h2 style={{ margin: 0 }}>Support Tickets ({visibleTickets.length})</h2>
          <div className="row">
            <select value={status} onChange={(e) => setStatus(e.target.value)}>
              <option value="open">Open</option>
              <option value="closed">Closed</option>
              <option value="all">All</option>
            </select>
            <select value={channel} onChange={(e) => setChannel(e.target.value)}>
              <option value="all">All Channels</option>
              <option value="whatsapp">WhatsApp</option>
              <option value="email">Email</option>
              <option value="chat">Chat</option>
            </select>
            <label className="row" style={{ gap: 6, cursor: "pointer" }}>
              <input
                type="checkbox"
                checked={multiOnly}
                onChange={(e) => setMultiOnly(e.target.checked)}
              />
              <span>Multi-ticket only</span>
            </label>
          </div>
        </div>

        <div className="row">
          <input
            type="text"
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            placeholder="Filter by Ticket ID (T501), phone, or message..."
          />
          {toast && <span className="toast">{toast}</span>}
        </div>
        {error && <p className="error-text">{error}</p>}
      </div>

      {visibleTickets.map((item) => (
        <TicketCard key={item.ticket_id} item={item} onSave={handleSave} />
      ))}
    </div>
  );
}
