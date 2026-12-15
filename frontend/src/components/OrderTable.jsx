import React from "react";
import StatBadge from "./StatBadge.jsx";

export default function OrderTable({ orders, matchedOrderId = null, delayedIds = [] }) {
  if (!orders || orders.length === 0) {
    return <p className="muted">No orders to display.</p>;
  }

  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Order ID</th>
            <th>Customer</th>
            <th>Created</th>
            <th>Status</th>
            <th>Courier / AWB</th>
            <th>Items</th>
            <th>Total</th>
          </tr>
        </thead>
        <tbody>
          {orders.map((o) => {
            const isMatched = matchedOrderId && o.order_id === matchedOrderId;
            const isDelayed = delayedIds.includes(o.order_id) || o.days_since_order > 7;
            return (
              <tr key={o.order_id} className={isMatched ? "matched-row" : ""}>
                <td>
                  <strong>{o.order_id}</strong>{" "}
                  {isDelayed && <StatBadge label="Delayed >7d" tone="danger" />}
                </td>
                <td>
                  {o.customer_name} ({o.customer_phone})
                </td>
                <td>{o.created_at}</td>
                <td>{o.status}</td>
                <td>
                  {o.courier || "—"}
                  {o.awb ? ` / ${o.awb}` : ""}
                </td>
                <td>{o.items}</td>
                <td>₹{o.total}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
