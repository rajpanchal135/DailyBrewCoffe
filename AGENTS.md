# AGENTS.md — Daily Brew Support Suite

## Project Overview
Full-stack AI Customer Support, Storefront & Order Operations Suite for **Daily Brew**:
- **Backend (`backend/`):** Python 3.11+, FastAPI, Uvicorn, Pydantic v2, SQLite (`sqlite3` with `WAL` mode), `rank-bm25` (`BM25Plus`), `httpx`, `pytest`.
- **Frontend (`frontend/`):** React 18, React Router v6, Vite 5, plain CSS (no Tailwind, no TypeScript, no paid UI libraries).

## Repo Structure
- `backend/app/main.py` — FastAPI app, CORS (`ALLOWED_ORIGINS`), security headers, lifespan `init_db()`.
- `backend/app/db.py` — SQLite schema (`orders`, `tickets`, `answer_cache`, `chat_logs`) and B-Tree indexes.
- `backend/app/brewbuddy/` — `llm.py`, `kb_loader.py`, `retriever.py`, `router.py`, `safety.py`, `cache.py`, `cost.py`, `baseline.py`, `optimized.py`.
- `backend/app/support/` — `search.py`, `flags.py`, `replies.py`.
- `backend/kb/` & `backend/kb_ae/` — Base KB JSONs (`kb-001`..`kb-017`) and Dubai (`AE`) overlay.
- `backend/eval/` — `questions.txt`, `expected.md`, `run_eval.py`, `judge.py`.
- `backend/scripts/` — `generate_data.py`, `seed_db.py`, `benchmark_search.py`.
- `backend/tests/` — Offline unit & security tests (mock `llm.call_llm`, never spend live tokens in `pytest`).
- `frontend/src/` — Pages (`Products.jsx`, `Chat.jsx`, `Eval.jsx`, `Orders.jsx`, `Tickets.jsx`) and JSON storefront data (`src/data/`).

## Hard Rules & Conventions
1. **Never hardcode or commit API keys** (`backend/.env` and `frontend/.env` are gitignored). Pass Gemini keys via `x-goog-api-key` header, never URL query params.
2. **Never make live LLM API calls in `pytest`** — always mock `app.brewbuddy.llm.call_llm`.
3. **Never fabricate** token counts, latencies, benchmark timings, or manual eval scores.
4. **Always parameterize SQL (`?`)** — never build SQL with f-strings or string concatenation. Store missing `courier`/`awb` as SQL `NULL`, never `""`.
5. **Safety first:** Always inject `kb-003` (`health-safety`) and run `enforce_medical_safety()`; never skip the LLM on medical, policy, damaged-order, or compound questions; never promise automatic refunds.

## How to Run & Verify
```bash
# Backend tests (offline)
cd backend && python -m pytest tests/ -v

# Backend server
cd backend && uvicorn app.main:app --port 8000 --reload

# Frontend dev & build
cd frontend && npm run dev
cd frontend && npm run build
```

---

## Key Engineering Prompts Used to Direct the AI

*(Curated from the full session log in `ai-logs/session_transcript.jsonl`, removing routine approvals and terminal troubleshooting.)*

### 1. Architecture & Core Build
- **Blueprint & Stack:** *"Build the complete Daily Brew Support Suite (100% free stack: FastAPI + SQLite + rank-bm25 + React/Vite) by refactoring into `backend/` and `frontend/` with full KB, Dubai (`AE`) overlay, WISMO order/ticket operations, and offline pytest coverage."*
- **Pre-Submission Root-Cause Audit:** *"Run a root-cause audit across filename casing, latency pacing, pricing/synonyms, manual vs. LLM-judge scoring, and Part C edge cases without fabricating any metrics."*

### 2. Brew Buddy Accuracy & Eval Performance
- **Eval Speed & Reliability:** *"The 15-question evaluation button takes 3–4 minutes; optimize it to finish much faster and add a Refresh button."* → Led to `ThreadPoolExecutor(max_workers=5)`, `Run Optimized (~5s)` mode, `_EVAL_LOCK`, and `Auto-Judge (AI)`.
- **Answer Quality & Grounding:** *"Enhance Brew Buddy chat to deliver more accurate answers to user questions."* → Led to `BM25Plus`, expanded Hinglish/domain synonyms, `top_k=4` + mandatory `kb-003`, and stricter compound-query protection.

### 3. Storefront (Part A) & End-to-End Integration
- **JSON Product Page & Offer Banner:** *"Add Part A: JSON-driven product page template (`Classic Cold Brew`, `Hazelnut Cold Brew`), date-gated offer banner (`BREW15`), mobile-first `375px` layout, and safe-release notes."*
- **End-to-End Checkout & Tracking:** *"Make the shopper flow end-to-end: user buys coffee with checkout/promo code → order persists in SQLite → user tracks and queries it in Brew Buddy."*
- **Database Telemetry Verification:** *"Verify all records and per-query metrics (input tokens, output tokens, latency, cost, route) are persisted in SQLite."* → Led to `chat_logs` table + `GET /api/chat/logs`.

### 4. UI/UX, Security & QA Sign-Off
- **Modern UI Direction:** *"Upgrade the frontend with a modern, trendy theme, custom SVG icon, interactive controls, and remove the top-right `API Ready` badge."*
- **Principal Architecture & Security Review:** *"Act as a senior principal architecture engineer: find root-cause architectural/security issues, harden against attacks, and make it deployment-ready."* → Fixed Gemini header auth (`x-goog-api-key`), sanitized error responses, restricted CORS, added security headers + `Cache-Control: no-store`, SQLite `WAL` mode, and `test_security.py`.
- **Full QA Verification & Submission Docs:** *"Act as a senior QA manager and test every module, API, security check, and build; then produce a GitHub-ready `README.md`, `AI_NOTES.md`, `AGENTS.md`, and `/ai-logs`."*
