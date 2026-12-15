import React, { useEffect, useState } from "react";
import { api } from "../api.js";
import OrderTable from "../components/OrderTable.jsx";
import StatBadge from "../components/StatBadge.jsx";

const SAMPLE_LOOKUPS = ["+91 98765-00011", "DB10231", "DL883201", "DB10234"];

export default function Orders() {
  const [query, setQuery] = useState("");
  const [searchData, setSearchData] = useState(null);
  const [delayed, setDelayed] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api.getDelayedOrders().then(setDelayed).catch((e) => setError(e.message));
  }, []);

  const runSearch = async (qVal) => {
    const target = (qVal ?? query).trim();
    setError("");
    setQuery(target);
    try {
      const data = await api.searchOrders(target);
      setSearchData(data);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div>
      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">Delayed Shipments (&gt;7d)</div>
          <div className="kpi-value">{delayed.length}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Customer Orders Found</div>
          <div className="kpi-value">{searchData ? searchData.orders.length : "—"}</div>
        </div>
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0 }}>Unified Order Lookup</h2>
        <div className="row" style={{ marginBottom: 10 }}>
          {SAMPLE_LOOKUPS.map((sample) => (
            <button
              key={sample}
              type="button"
              className="btn-chip"
              onClick={() => runSearch(sample)}
            >
              Try: {sample}
            </button>
          ))}
        </div>
        <form
          className="row"
          onSubmit={(e) => {
            e.preventDefault();
            runSearch();
          }}
        >
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search by Phone (+91 / 10 digits), Order ID (DB10231), or AWB (DL883201)..."
          />
          <button className="btn-primary" type="submit">
            Search
          </button>
        </form>
        {error && <p className="error-text">{error}</p>}

        {searchData && (
          <div style={{ marginTop: 14 }}>
            <div className="row" style={{ marginBottom: 8 }}>
              <span className="muted">Matched by: {searchData.matched_by || "none"}</span>
              {searchData.open_ticket_count > 1 && (
                <StatBadge
                  label={`Multi-Ticket Customer (${searchData.open_ticket_count} open)`}
                  tone="warn"
                />
              )}
            </div>
            <OrderTable
              orders={searchData.orders}
              matchedOrderId={searchData.matched_order_id}
              delayedIds={searchData.delayed_order_ids}
            />
          </div>
        )}
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0 }}>Delayed Shipments (&gt;7 Days) — {delayed.length}</h2>
        <OrderTable orders={delayed} />
      </div>
    </div>
  );
}
