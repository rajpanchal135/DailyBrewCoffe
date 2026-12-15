const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `Request failed: ${res.status}`);
  }
  return res.json();
}

export const api = {
  health: () => request("/api/health"),
  chatBaseline: (question) =>
    request("/api/chat/baseline", {
      method: "POST",
      body: JSON.stringify({ question }),
    }),
  chatOptimized: (question, country = "IN") =>
    request("/api/chat/optimized", {
      method: "POST",
      body: JSON.stringify({ question, country }),
    }),
  getCacheStats: () => request("/api/chat/cache"),
  clearCache: () => request("/api/chat/cache", { method: "DELETE" }),
  searchOrders: (q) => request(`/api/orders/search?q=${encodeURIComponent(q)}`),
  checkoutOrder: (payload) =>
    request("/api/orders/checkout", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getDelayedOrders: () => request("/api/flags/delayed"),
  getMultiTicketCustomers: () => request("/api/flags/multi-ticket"),
  getTickets: (status = "open") => request(`/api/tickets?status=${encodeURIComponent(status)}`),
  saveTicketDraft: (ticketId, replyDraft, status = null) =>
    request(`/api/tickets/${encodeURIComponent(ticketId)}/draft`, {
      method: "PUT",
      body: JSON.stringify({ reply_draft: replyDraft, status }),
    }),
  runEval: async (mode = "all") => {
    const controller = new AbortController();
    const timeoutMs = mode === "optimized" ? 65000 : 140000;
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
      return await request(`/api/eval/run?mode=${encodeURIComponent(mode)}`, {
        method: "POST",
        signal: controller.signal,
      });
    } catch (err) {
      if (err.name === "AbortError") {
        throw new Error(
          "Evaluation timed out (free-tier rate limit or old backend process). Restart uvicorn with --reload and try again."
        );
      }
      throw err;
    } finally {
      clearTimeout(timer);
    }
  },
  getEvalSummary: () => request("/api/eval/summary"),
  judgeEval: () => request("/api/eval/judge", { method: "POST" }),
  scoreEval: (index, version, good) =>
    request("/api/eval/score", {
      method: "PATCH",
      body: JSON.stringify({ index, version, good }),
    }),
};
