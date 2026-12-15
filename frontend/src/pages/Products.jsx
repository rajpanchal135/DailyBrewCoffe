import React, { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import classicProduct from "../data/classic-cold-brew.json";
import hazelnutProduct from "../data/hazelnut-cold-brew.json";
import offerConfig from "../data/offers.json";
import OfferBanner from "../components/OfferBanner.jsx";
import ProductChatWidget from "../components/ProductChatWidget.jsx";
import StatBadge from "../components/StatBadge.jsx";

const PRODUCTS = [classicProduct, hazelnutProduct];

function ProductBottleArt({ accentColor }) {
  return (
    <svg width="110" height="130" viewBox="0 0 110 130" aria-hidden="true">
      <rect x="36" y="8" width="38" height="14" rx="4" fill="#1e293b" />
      <path
        d="M39 22h32l10 18v72a10 10 0 0 1-10 10H39a10 10 0 0 1-10-10V40l10-18z"
        fill={accentColor || "#4f46e5"}
      />
      <rect x="33" y="48" width="44" height="42" rx="6" fill="#ffffff" fillOpacity="0.94" />
      <text x="55" y="67" textAnchor="middle" fontSize="10" fontWeight="700" fill="#0f172a">
        DAILY BREW
      </text>
      <text x="55" y="80" textAnchor="middle" fontSize="8" fontWeight="600" fill="#64748b">
        200 ml × 6
      </text>
    </svg>
  );
}

export default function Products() {
  const [selectedSlug, setSelectedSlug] = useState(PRODUCTS[0].slug);
  const [previewDate, setPreviewDate] = useState(new Date().toISOString().slice(0, 10));
  const [qty, setQty] = useState(1);
  const [openFaq, setOpenFaq] = useState(0);

  // Real checkout state
  const [showCheckout, setShowCheckout] = useState(false);
  const [customerName, setCustomerName] = useState("");
  const [customerPhone, setCustomerPhone] = useState("");
  const [pincode, setPincode] = useState("");
  const [promoCode, setPromoCode] = useState(offerConfig.code || "");
  const [placing, setPlacing] = useState(false);
  const [checkoutError, setCheckoutError] = useState("");
  const [confirmedOrder, setConfirmedOrder] = useState(null);

  // Inline Brew Buddy widget state
  const [chatOpen, setChatOpen] = useState(false);
  const [externalQ, setExternalQ] = useState("");

  const product = PRODUCTS.find((p) => p.slug === selectedSlug) || PRODUCTS[0];
  const discountPct = Math.round(((product.mrp - product.price) / product.mrp) * 100);
  const subtotal = product.price * qty;
  const promoDiscount =
    promoCode.trim().toUpperCase() === "BREW15" ? Math.round(subtotal * 0.15) : 0;

  const handleCheckout = async (e) => {
    e.preventDefault();
    setPlacing(true);
    setCheckoutError("");
    try {
      const res = await api.checkoutOrder({
        customer_name: customerName,
        customer_phone: customerPhone,
        pincode,
        product_name: product.name,
        unit_price: product.price,
        quantity: qty,
        promo_code: promoCode,
      });
      setConfirmedOrder(res);
      setShowCheckout(false);
    } catch (err) {
      setCheckoutError(err.message);
    } finally {
      setPlacing(false);
    }
  };

  return (
    <div>
      <OfferBanner offer={offerConfig} currentDate={previewDate} />

      <div className="card">
        <div className="row" style={{ justifyContent: "space-between", gap: 12 }}>
          <div className="segmented">
            {PRODUCTS.map((p) => (
              <button
                key={p.slug}
                type="button"
                className={p.slug === selectedSlug ? "active" : ""}
                onClick={() => {
                  setSelectedSlug(p.slug);
                  setOpenFaq(0);
                }}
              >
                {p.name.replace("Daily Brew ", "")}
              </button>
            ))}
          </div>

          <div className="row" style={{ gap: 6 }}>
            <span className="muted" style={{ fontSize: "0.78rem" }}>Offer date test:</span>
            <button
              type="button"
              className="btn-chip"
              onClick={() => setPreviewDate(new Date().toISOString().slice(0, 10))}
            >
              Today
            </button>
            <button
              type="button"
              className="btn-chip"
              onClick={() => setPreviewDate("2027-01-15")}
            >
              Expired (Hides Banner)
            </button>
          </div>
        </div>
      </div>

      <section className="card product-hero">
        <div className="product-art">
          <ProductBottleArt accentColor={product.accentColor} />
        </div>
        <div className="product-info">
          <div className="row">
            <StatBadge label={product.badge} tone="ok" />
            <span className="muted">{product.caffeinePerBottle}</span>
          </div>
          <h1 className="product-title">{product.name}</h1>
          <p className="muted" style={{ marginTop: 2 }}>{product.subtitle}</p>

          <div className="price-row">
            <span className="price-now">{product.currency}{product.price}</span>
            <span className="price-mrp">{product.currency}{product.mrp}</span>
            <StatBadge label={`${discountPct}% OFF`} tone="warn" />
          </div>

          <p className="muted" style={{ fontSize: "0.82rem" }}>{product.shelfLife}</p>

          <div className="row" style={{ marginTop: 12 }}>
            <div className="segmented">
              <button type="button" onClick={() => setQty((q) => Math.max(1, q - 1))}>-</button>
              <span style={{ padding: "6px 12px", fontWeight: 700 }}>{qty}</span>
              <button type="button" onClick={() => setQty((q) => q + 1)}>+</button>
            </div>
            <button
              type="button"
              className="btn-primary"
              onClick={() => {
                setShowCheckout((s) => !s);
                setConfirmedOrder(null);
              }}
            >
              Buy Now • {product.currency}{subtotal}
            </button>
          </div>
        </div>
      </section>

      {showCheckout && (
        <section className="card">
          <h3 style={{ marginTop: 0 }}>Express Checkout — {product.name} × {qty}</h3>
          <form onSubmit={handleCheckout} className="product-two-col">
            <input
              type="text"
              required
              value={customerName}
              onChange={(e) => setCustomerName(e.target.value)}
              placeholder="Full Name (e.g. Aarav S)"
            />
            <input
              type="text"
              required
              value={customerPhone}
              onChange={(e) => setCustomerPhone(e.target.value)}
              placeholder="10-digit Phone (e.g. 9876543210)"
            />
            <input
              type="text"
              required
              value={pincode}
              onChange={(e) => setPincode(e.target.value)}
              placeholder="Delivery Pincode (e.g. 560034)"
            />
            <input
              type="text"
              value={promoCode}
              onChange={(e) => setPromoCode(e.target.value)}
              placeholder="Promo Code (optional, e.g. BREW15)"
            />
            <div className="row" style={{ gridColumn: "1 / -1", justifyContent: "space-between" }}>
              <span className="muted">
                Total: <strong>{product.currency}{subtotal - promoDiscount}</strong>
                {promoDiscount > 0 && ` (saved ${product.currency}${promoDiscount} with BREW15)`}
              </span>
              <button type="submit" className="btn-primary" disabled={placing}>
                {placing ? "Placing Order..." : "Confirm Order"}
              </button>
            </div>
          </form>
          {checkoutError && <p className="error-text">{checkoutError}</p>}
        </section>
      )}

      {confirmedOrder && (
        <section className="card" style={{ borderColor: "#10b981" }}>
          <div className="row" style={{ justifyContent: "space-between" }}>
            <div>
              <StatBadge label="Order Confirmed" tone="ok" />{" "}
              <strong>{confirmedOrder.order.order_id}</strong>
              <p className="muted" style={{ margin: "6px 0 0" }}>
                {confirmedOrder.order.items} • Total Paid: ₹{confirmedOrder.order.total} • Status:{" "}
                <strong>{confirmedOrder.order.status}</strong>
              </p>
            </div>
            <div className="row">
              <button
                type="button"
                className="btn-primary"
                onClick={() => {
                  setChatOpen(true);
                  setExternalQ(`Where is my order ${confirmedOrder.order.order_id}?`);
                }}
              >
                Track in Brew Buddy
              </button>
              <Link to="/orders" className="btn-secondary" style={{ textDecoration: "none", padding: "9px 15px", borderRadius: 10, fontWeight: 600 }}>
                View in Orders
              </Link>
            </div>
          </div>
        </section>
      )}

      <section className="kpi-grid">
        {product.benefits.map((b) => (
          <div key={b.title} className="kpi-card">
            <div className="kpi-label">Benefit</div>
            <div style={{ fontWeight: 700, margin: "4px 0" }}>{b.title}</div>
            <div className="muted" style={{ fontSize: "0.84rem" }}>{b.detail}</div>
          </div>
        ))}
      </section>

      <div className="product-two-col">
        <section className="card">
          <h3 style={{ marginTop: 0 }}>Ingredients</h3>
          <ul className="clean-list">
            {product.ingredients.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </section>

        <section className="card">
          <h3 style={{ marginTop: 0 }}>How to Serve</h3>
          <ol className="clean-list">
            {product.howToServe.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
        </section>
      </div>

      <section className="card">
        <h3 style={{ marginTop: 0 }}>Frequently Asked Questions</h3>
        {product.faqs.map((faq, idx) => (
          <div key={faq.q} className="faq-item">
            <button
              type="button"
              className="faq-trigger"
              onClick={() => setOpenFaq(openFaq === idx ? -1 : idx)}
            >
              <span>{faq.q}</span>
              <span>{openFaq === idx ? "−" : "+"}</span>
            </button>
            {openFaq === idx && <p className="muted" style={{ margin: "6px 0 8px" }}>{faq.a}</p>}
          </div>
        ))}
      </section>

      <section className="card">
        <div className="row" style={{ justifyContent: "space-between", marginBottom: 12 }}>
          <h3 style={{ margin: 0 }}>Customer Reviews</h3>
          <StatBadge
            label={`★ ${product.reviews.average} (${product.reviews.count} reviews)`}
            tone="ok"
          />
        </div>
        <div className="kpi-grid" style={{ marginBottom: 0 }}>
          {product.reviews.items.map((rev) => (
            <div key={rev.author} className="kpi-card">
              <div className="row" style={{ justifyContent: "space-between" }}>
                <strong>{rev.author}</strong>
                <span style={{ color: "#d97706", fontWeight: 700 }}>
                  {"★".repeat(rev.rating)}
                </span>
              </div>
              <p className="muted" style={{ margin: "6px 0 0", fontSize: "0.84rem" }}>
                {rev.comment}
              </p>
            </div>
          ))}
        </div>
      </section>

      <ProductChatWidget
        isOpen={chatOpen}
        onToggle={() => setChatOpen((o) => !o)}
        externalQuestion={externalQ}
        onClearExternal={() => setExternalQ("")}
        lastOrderId={confirmedOrder?.order?.order_id}
      />
    </div>
  );
}
