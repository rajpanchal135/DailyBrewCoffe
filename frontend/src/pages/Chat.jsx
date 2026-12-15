import React, { useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import ChatBubble from "../components/ChatBubble.jsx";

const QUICK_CHIPS = [
  "cold brew kitne din chalega?",
  "Where is my order DB10231?",
  "I am pregnant, is cold brew safe?",
  "Do you sell decaf coffee?",
  "Who won yesterday's IPL match?",
];

export default function Chat() {
  const [mode, setMode] = useState("optimized");
  const [country, setCountry] = useState("IN");
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [cacheCount, setCacheCount] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const boxRef = useRef(null);

  const refreshCacheStats = () => {
    api.getCacheStats().then((d) => setCacheCount(d.total_entries || 0)).catch(() => {});
  };

  useEffect(() => {
    refreshCacheStats();
  }, []);

  useEffect(() => {
    if (boxRef.current) {
      boxRef.current.scrollTop = boxRef.current.scrollHeight;
    }
  }, [messages, loading]);

  const botMessages = messages.filter((m) => m.role === "bot");
  const totalTokens = botMessages.reduce(
    (sum, m) => sum + (m.input_tokens || 0) + (m.output_tokens || 0),
    0
  );
  const totalCostInr = botMessages.reduce((sum, m) => sum + Number(m.cost_inr || 0), 0);

  const sendQuestion = async (qText) => {
    const q = (qText ?? question).trim();
    if (!q || loading) return;
    setError("");
    setMessages((prev) => [...prev, { role: "user", text: q }]);
    setQuestion("");
    setLoading(true);
    try {
      const res =
        mode === "baseline"
          ? await api.chatBaseline(q)
          : await api.chatOptimized(q, country);
      setMessages((prev) => [
        ...prev,
        {
          role: "bot",
          text: res.answer,
          route_used: res.route_used,
          model: res.model,
          retrieved_ids: res.retrieved_ids || [],
          input_tokens: res.input_tokens,
          output_tokens: res.output_tokens,
          latency_s: res.latency_s,
          cost_inr: res.cost_inr,
        },
      ]);
      refreshCacheStats();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">Active Pipeline</div>
          <div className="kpi-value">{mode === "optimized" ? `Optimized (${country})` : "Baseline"}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Session Queries</div>
          <div className="kpi-value">{botMessages.length}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Session Tokens</div>
          <div className="kpi-value">{totalTokens.toLocaleString()}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Est. Session Cost</div>
          <div className="kpi-value">₹{totalCostInr.toFixed(4)}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Cached Answers</div>
          <div className="kpi-value">{cacheCount}</div>
        </div>
      </div>

      <div className="card">
        <div className="row" style={{ justifyContent: "space-between", marginBottom: 12 }}>
          <h2 style={{ margin: 0 }}>Brew Buddy Chat</h2>
          <div className="row">
            <div className="segmented">
              <button
                type="button"
                className={mode === "optimized" ? "active" : ""}
                onClick={() => setMode("optimized")}
              >
                Optimized
              </button>
              <button
                type="button"
                className={mode === "baseline" ? "active" : ""}
                onClick={() => setMode("baseline")}
              >
                Baseline
              </button>
            </div>
            {mode === "optimized" && (
              <div className="segmented">
                <button
                  type="button"
                  className={country === "IN" ? "active" : ""}
                  onClick={() => setCountry("IN")}
                >
                  IN (₹)
                </button>
                <button
                  type="button"
                  className={country === "AE" ? "active" : ""}
                  onClick={() => setCountry("AE")}
                >
                  AE (AED)
                </button>
              </div>
            )}
            {cacheCount > 0 && (
              <button
                type="button"
                className="btn-secondary"
                onClick={async () => {
                  await api.clearCache();
                  refreshCacheStats();
                }}
              >
                Clear Cache ({cacheCount})
              </button>
            )}
            {messages.length > 0 && (
              <button
                type="button"
                className="btn-secondary"
                onClick={() => setMessages([])}
              >
                Clear
              </button>
            )}
          </div>
        </div>

        <div className="row" style={{ marginBottom: 10 }}>
          {QUICK_CHIPS.map((chip) => (
            <button
              key={chip}
              type="button"
              className="btn-chip"
              onClick={() => sendQuestion(chip)}
              disabled={loading}
            >
              {chip}
            </button>
          ))}
        </div>

        <div className="chat-box" ref={boxRef}>
          {messages.length === 0 && (
            <p className="muted" style={{ margin: "auto", textAlign: "center" }}>
              Ask a coffee, medical-safety, Hinglish, or order-status question — or click a chip above.
            </p>
          )}
          {messages.map((m, idx) => (
            <ChatBubble key={idx} item={m} />
          ))}
          {loading && (
            <div className="bubble bubble-bot">
              <div className="typing-dots">
                <span />
                <span />
                <span />
              </div>
            </div>
          )}
        </div>

        {error && <p className="error-text">{error}</p>}

        <form
          className="row"
          onSubmit={(e) => {
            e.preventDefault();
            sendQuestion();
          }}
        >
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask about brewing, storage, caffeine, or order ID (e.g. DB10231)..."
          />
          <button className="btn-primary" type="submit" disabled={loading}>
            {loading ? "Thinking..." : "Send"}
          </button>
        </form>
      </div>
    </div>
  );
}
