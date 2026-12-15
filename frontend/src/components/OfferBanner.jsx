import React, { useState } from "react";

export default function OfferBanner({ offer, currentDate }) {
  const [copied, setCopied] = useState(false);

  if (!offer || !offer.enabled) return null;

  const todayStr = currentDate || new Date().toISOString().slice(0, 10);
  if (todayStr < offer.start_date || todayStr > offer.end_date) {
    return null;
  }

  const handleCopy = async () => {
    if (offer.code && navigator.clipboard) {
      await navigator.clipboard.writeText(offer.code);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    }
  };

  return (
    <div className="offer-banner" role="region" aria-label="Active promotional offer">
      <div className="offer-banner-text">
        <span className="offer-pill">{offer.title}</span>
        <span>{offer.text}</span>
        <span className="offer-dates">
          Valid {offer.start_date} to {offer.end_date}
        </span>
      </div>
      {offer.code && (
        <button type="button" className="offer-code-btn" onClick={handleCopy}>
          {copied ? "Copied!" : `Copy ${offer.code}`}
        </button>
      )}
    </div>
  );
}
