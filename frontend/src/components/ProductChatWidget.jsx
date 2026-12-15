import React, { useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import ChatBubble from "./ChatBubble.jsx";

export default function ProductChatWidget({
  isOpen,
  onToggle,
  externalQuestion,
  onClearExternal,
  lastOrderId,
}) {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const boxRef = useRef(null);

  const sendMessage = async (text) => {
    const q = (text ?? question).trim();
    if (!q || loading) return;
    setError("");
    setMessages((prev) => [...prev, { role: "user", text: q }]);
    setQuestion("");
    setLoading(true);
    try {
      const res = await api.chatOptimized(q, "IN");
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
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (externalQuestion) {
      sendMessage(externalQuestion);
      onClearExternal();
    }
  }, [externalQuestion]);

  useEffect(() => {
    if (boxRef.current) {
      boxRef.current.scrollTop = boxRef.current.scrollHeight;
    }
  }, [messages, loading, isOpen]);

  const chips = [
    "Does Classic Cold Brew have dairy or sugar?",
    "cold brew kitne din chalega?",
    ...(lastOrderId ? [`Where is my order ${lastOrderId}?`] : []),
  ];

  return (
    <div className="widget-anchor">
      {isOpen && (
        <div className="widget-panel" role="dialog" aria-label="Brew Buddy Product Assistant">
          <div className="widget-header">
            <strong>Brew Buddy Assistant</strong>
            <button type="button" className="btn-secondary" style={{ padding: "4px 10px" }} onClick={onToggle}>
              Close
            </button>
          </div>
          <div className="row" style={{ padding: "8px 12px 0", gap: 6 }}>
            {chips.map((c) => (
              <button
                key={c}
                type="button"
                className="btn-chip"
                onClick={() => sendMessage(c)}
                disabled={loading}
              >
                {c}
              </button>
            ))}
          </div>
          <div className="widget-messages" ref={boxRef}>
            {messages.length === 0 && (
              <p className="muted" style={{ margin: "auto", textAlign: "center", fontSize: "0.82rem" }}>
                Ask about caffeine, storage, ingredients, or your order!
              </p>
            )}
            {messages.map((m, idx) => (
              <ChatBubble key={idx} item={m} />
            ))}
            {loading && (
              <div className="bubble bubble-bot">
                <div className="typing-dots"><span /><span /><span /></div>
              </div>
            )}
          </div>
          {error && <p className="error-text" style={{ padding: "0 12px", margin: 0 }}>{error}</p>}
          <form
            className="row"
            style={{ padding: 10 }}
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
          >
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask Brew Buddy..."
              style={{ minWidth: 0 }}
            />
            <button type="submit" className="btn-primary" disabled={loading}>
              Send
            </button>
          </form>
        </div>
      )}
      <button type="button" className="btn-primary widget-fab" onClick={onToggle}>
        {isOpen ? "Hide Brew Buddy" : "Ask Brew Buddy"}
      </button>
    </div>
  );
}
