# ☕ Daily Brew Support Suite

A 100% free-stack, end-to-end **AI Customer Support, Storefront & Order Operations Suite** for **Daily Brew**, built with **FastAPI + SQLite + `rank-bm25`** on the backend and **React 18 + Vite + Plain CSS** on the frontend.

It brings together all three parts of the Daily Brew platform in one unified application:
- **Part A (`/products`)**: JSON-driven Product Page Template, Date-Gated Offer Banner (`BREW15`), Express Checkout (`POST /api/orders/checkout`), and a floating **Ask Brew Buddy** widget.
- **Part B (`/chat`, `/eval`)**: **Brew Buddy AI** cost & quality optimization (`BM25Plus` retrieval + Hinglish synonyms + SQLite cache + Skip-LLM + DB order lookup + medical safety guard + `chat_logs` telemetry + concurrent 15-question Eval & Auto-Judge).
- **Part C (`/orders`, `/tickets`)**: **WISMO ("Where is my order?")** internal operations console with sub-millisecond indexed search, `>7d` delayed shipment & multi-open-ticket flags, and persistent ticket draft/close workflows.

---

## Table of Contents
1. [Architecture Overview](#1-architecture-overview)
2. [Request & Data Flows](#2-request--data-flows)
3. [Quick Setup (< 5 Minutes)](#3-quick-setup--5-minutes)
4. [Part A — JSON-Driven Storefront & Safe Release](#4-part-a--json-driven-storefront--safe-release)
5. [Part B — Brew Buddy Optimization & Evaluation](#5-part-b--brew-buddy-optimization--evaluation)
6. [Part C — WISMO Operations & 1-Lakh Scaling](#6-part-c--wismo-operations--1-lakh-scaling)
7. [Security & Production Hardening](#7-security--production-hardening)
8. [API Reference](#8-api-reference)
9. [Project Structure & Tests](#9-project-structure--tests)

---

## 1. Architecture Overview

```mermaid
flowchart LR
    U["Shopper / Support Agent (React + Vite UI)"] --> P["/products (Part A)"]
    U --> C["/chat & /eval (Part B)"]
    U --> W["/orders & /tickets (Part C)"]

    P --> API["FastAPI Backend (app/main.py)"]
    C --> API
    W --> API

    API --> BB["Brew Buddy Engine (BM25Plus, Cache, Router, Safety)"]
    API --> SUP["Support Ops (Search, Flags, Replies)"]
    BB --> DB["SQLite WAL (orders, tickets, answer_cache, chat_logs)"]
    SUP --> DB
    BB --> LLM["Provider-Agnostic httpx Wrapper (Gemini / Groq / OpenAI / Claude)"]
```

---

## 2. Request & Data Flows

### Brew Buddy Optimized Pipeline (`/api/chat/optimized`)

```mermaid
flowchart TD
    Q["User Question + Country (IN / AE)"] --> E{"Empty / Whitespace?"}
    E -- Yes --> S1["Return Friendly Prompt (0 tokens)"]
    E -- No --> CA{"SQLite answer_cache Hit?"}
    CA -- Yes --> S2["Return Cached Answer (0 tokens, route=cached)"]
    CA -- No --> ENT{"Contains DB.../AWB/Phone & Not Medical?"}
    ENT -- Yes --> DBQ["Query SQLite orders + build_suggested_reply (0 tokens)"]
    ENT -- No --> SK{"Routine Order-Status Only?"}
    SK -- Yes --> S3["Return Handover Message (0 tokens, route=skipped)"]
    SK -- No --> RET["BM25Plus Top-4 + Hinglish Expansion + Mandatory kb-003"]
    RET --> RTR{"Medical, Angry, or Low Confidence?"}
    RTR -- Yes --> BIG["BIG_MODEL (route=big)"]
    RTR -- No --> SML["SMALL_MODEL (route=small)"]
    BIG --> SAF["enforce_medical_safety + Cache Write + chat_logs"]
    SML --> SAF
```

### End-to-End Shopper Flow (`Buy Coffee → Brew Buddy → WISMO`)

```mermaid
sequenceDiagram
    participant User as Shopper (/products)
    participant API as FastAPI (/api/orders & /api/chat)
    participant DB as SQLite (dailybrew.db)

    User->>API: POST /api/orders/checkout (product, phone, BREW15)
    API->>DB: INSERT INTO orders (DB10235, status='packed', total=459.0)
    API-->>User: Confirmed Order ID (DB10235)
    User->>API: POST /api/chat/optimized ("Where is my order DB10235?")
    API->>DB: SELECT FROM orders WHERE order_id = 'DB10235'
    API-->>User: Real status reply (0 LLM tokens, route=skipped)
    API->>DB: INSERT INTO chat_logs (tokens, latency, cost, route)
```

---

## 3. Quick Setup (< 5 Minutes)

### Prerequisites
- Python **3.11+**
- Node.js **18+** & `npm`
- A free-tier **Google Gemini AI Studio** or **Groq** API key

### 1. Backend Setup & Seeding
```bash
cd backend
python -m venv .venv

# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env   # Windows: copy .env.example .env
```

Edit `backend/.env` and set your API key:
```env
LLM_PROVIDER=gemini
LLM_API_KEY=your_free_gemini_api_key_here
SMALL_MODEL=gemini-3.5-flash-lite
BIG_MODEL=gemini-3.5-flash-lite
USD_INR_RATE=84.0
TODAY_OVERRIDE=2026-11-27
DB_PATH=data/dailybrew.db
```

Generate synthetic data, seed SQLite, and run the offline test suite (`0` API spend):
```bash
python scripts/generate_data.py
python scripts/seed_db.py
python -m pytest tests/ -v
```

Start the FastAPI server:
```bash
uvicorn app.main:app --port 8000 --reload
```

### 2. Frontend Setup & Start (New Terminal)
```bash
cd frontend
cp .env.example .env   # Windows: copy .env.example .env
npm install
npm run dev
```

Open **http://localhost:5173** in your browser:
- `/products` — Storefront, Offer Banner, Checkout & Floating Brew Buddy
- `/chat` — Brew Buddy Chat (Optimized vs. Baseline, `IN` / `AE` markets, KB source pills, Cache controls)
- `/eval` — 15-Question Eval Runner, Auto-Judge (AI) & Manual Scoring
- `/orders` — Unified WISMO Order Search & Delayed Shipments (`>7d`)
- `/tickets` — Open Tickets Queue, Multi-Ticket Filter, Drafts & Status Updates

---

## 4. Part A — JSON-Driven Storefront & Safe Release

- **Zero Hardcoded Product Copy:** [`frontend/src/pages/Products.jsx`](frontend/src/pages/Products.jsx) renders [`classic-cold-brew.json`](frontend/src/data/classic-cold-brew.json) (*Daily Brew Classic Cold Brew, 200 ml × 6 pack*, `₹540` / MRP `₹600`) and [`hazelnut-cold-brew.json`](frontend/src/data/hazelnut-cold-brew.json) (*Daily Brew Hazelnut Cold Brew*, `₹580` / MRP `₹640`) using one shared template (3 benefits, ingredients, how to serve, 4 FAQ accordions, customer reviews).
- **Date-Gated Offer Banner:** [`OfferBanner.jsx`](frontend/src/components/OfferBanner.jsx) reads [`offers.json`](frontend/src/data/offers.json) (`BREW15`, `start_date`..`end_date`) and hides automatically outside the active date window.
- **Mobile-First (`375px`):** Flex/grid cards, responsive hero, and adaptive floating chat widget in [`styles.css`](frontend/src/styles.css).
- **Safe Live Store Release:** Preview behind a staging URL/feature flag, run automated JSON schema + `375px` viewport + checkout smoke checks, and undo in seconds by toggling `enabled: false` in `offers.json` or reverting the deployment tag without touching database state.

---

## 5. Part B — Brew Buddy Optimization & Evaluation

### Measured 15-Question Benchmark (`gemini-3.5-flash-lite`, `USD_INR_RATE=84.0`)

| Version | Avg Input Tokens | Avg Output Tokens | Est. Cost / 1,000 Qs (₹) | Avg Latency (s) |
|---|---:|---:|---:|---:|
| **Baseline** (Full 17-entry KB) | `923.5` | `28.5` | `₹29.25` | `2.511s` |
| **Optimized** (`BM25Plus` + Skip-LLM, uncached eval) | `244.4` | `26.4` | `₹11.70` | `1.256s` *(5.7s total concurrent)* |

- **Input Token Reduction:** **−73.5%** (`923.5` → `244.4`)
- **Cost Reduction per 1,000 Qs:** **−60.0%** (`₹29.25` → `₹11.70`), and **`₹0.00`** on cached repeat FAQs, direct DB order lookups, and routine order-status handovers.
- **Cost Formula** (from [`backend/config/pricing.json`](backend/config/pricing.json)):

$$\text{Est. Cost / 1,000 Qs (₹)} = \left(\frac{\text{Avg Input Tokens} \times 1000}{10^6} \times \text{Input USD/1M} + \frac{\text{Avg Output Tokens} \times 1000}{10^6} \times \text{Output USD/1M}\right) \times \text{USD\_INR\_RATE}$$

### Multi-Country Support (`IN` vs. `AE` Dubai Overlay)
[`backend/config/countries.json`](backend/config/countries.json) + `backend/kb_ae/` (`kb-004.json`, `kb-013.json`, `kb-015.json`) override only Dubai-specific shipping SLAs (`1–2 business days`), currency (`AED 100` free delivery), and support channels (`dubai-support@dailybrew.in`, English/Arabic) while sharing all base product/brewing/safety KB entries.

### Chat Telemetry (`chat_logs` in SQLite)
Every call to `/api/chat/baseline` and `/api/chat/optimized` records `question`, `answer`, `route_used`, `model`, `country`, `input_tokens`, `output_tokens`, `latency_s`, `cost_inr`, `retrieved_ids`, and `created_at` in SQLite (`GET /api/chat/logs`).

---

## 6. Part C — WISMO Operations & 1-Lakh Scaling

- **Unified Search (`app/support/search.py`):** Auto-detects Order ID (`DB10231`), AWB (`DL883201`), or Phone (`+91 98765-00011` normalized to last 10 digits) and returns **all** orders for that customer newest-first (`ORDER BY created_at DESC`). Missing courier/AWB values are stored as SQL `NULL`, never `""`.
- **Operational Flags (`app/support/flags.py`):**
  - `Delayed (>7d)`: `status == 'shipped'` and `(TODAY_OVERRIDE - order_date).days > 7` (`2026-11-27`).
  - `Multi-Ticket`: `GROUP BY customer_phone HAVING COUNT(*) > 1` on `status = 'open'`.
- **100,000-Row Scaling Benchmark (`python backend/scripts/benchmark_search.py`):**

| Lookup Type (100k Rows, 100 Queries Avg) | Before B-Tree Indexes (`SCAN`) | After B-Tree Indexes (`SEARCH USING INDEX`) | Speedup |
|---|---:|---:|---:|
| **Customer Phone** (`idx_orders_customer_phone`) | `45.087 ms` | **`1.255 ms`** | **35.9×** |
| **AWB Tracking** (`idx_orders_awb`) | `70.357 ms` | **`1.182 ms`** | **59.5×** |
| **Order ID** (`sqlite_autoindex_orders_1`) | `1.118 ms` | **`1.053 ms`** | PK Index |

See [`docs/SCALING.md`](docs/SCALING.md) for the full `EXPLAIN QUERY PLAN` output.

---

## 7. Security & Production Hardening

- **API Key Hygiene:** Gemini key is sent in the `x-goog-api-key` HTTP header (never in URL query params), `.env` files are gitignored, and HTTP error responses sanitize upstream exception strings.
- **SQL Injection Prevention:** 100% parameterized `?` queries across `search.py`, `flags.py`, `cache.py`, `tickets.py`, and `orders.py`.
- **XSS & PII Protection:** React JSX auto-escapes all rendered content; `Cache-Control: no-store` is enforced on `/api/orders/*` and `/api/tickets/*`; `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy` headers are set on every response.
- **Strict CORS & Input Bounds:** CORS allows configured `ALLOWED_ORIGINS` (no `*` with credentials); Pydantic enforces `max_length` bounds (`1000` on chat questions, `2000` on ticket drafts, `100` on search queries).
- **Concurrency:** SQLite `WAL` journal mode + `busy_timeout=5000` + `_EVAL_LOCK` preventing overlapping eval/judge runs.

---

## 8. API Reference

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Backend health & `TODAY_OVERRIDE` |
| `POST` | `/api/chat/baseline` | Full-KB `BIG_MODEL` chat (logged to `chat_logs`) |
| `POST` | `/api/chat/optimized` | Cache → DB Lookup → Skip-LLM → `BM25Plus` → Router → Safety |
| `GET` / `DELETE` | `/api/chat/cache` | Inspect or clear SQLite `answer_cache` |
| `GET` | `/api/chat/logs` | Query persisted `chat_logs` & aggregate token/cost totals |
| `GET` | `/api/orders/search?q=` | Search by Phone, Order ID, or AWB |
| `POST` | `/api/orders/checkout` | Place order with `BREW15` promo calculation |
| `GET` | `/api/flags/delayed` | List shipments delayed `>7` days |
| `GET` | `/api/flags/multi-ticket` | List customers with `>1` open ticket |
| `GET` | `/api/tickets?status=` | List `open` / `closed` / `all` tickets with suggested replies |
| `PUT` | `/api/tickets/{id}/draft` | Save `reply_draft` or close ticket |
| `POST` | `/api/eval/run?mode=all\|optimized` | Run 15-question evaluation concurrently |
| `POST` | `/api/eval/judge` | Run concurrent LLM-as-a-judge scoring |
| `GET` / `PATCH` | `/api/eval/summary`, `/api/eval/score` | View summary or update manual Good/Bad scores |

---

## 9. Project Structure & Tests

- **Backend tests (`22 / 22 passing`, `0` live API calls):**
  ```bash
  cd backend
  python -m pytest tests/ -v
  ```
- **Frontend production build:**
  ```bash
  cd frontend
  npm run build
  ```

### UI Screenshots (Add Before Pushing if Desired)
To include screenshots in GitHub, capture them from `http://localhost:5173` into `docs/screenshots/` (`products.png`, `chat.png`, `eval.png`, `orders.png`, `tickets.png`) and reference them as `![Products](docs/screenshots/products.png)`.

---

## 10. What I'd Do Next With Another Week
1. **Authentication & RBAC:** Put `/orders`, `/tickets`, `/eval`, and `/api/chat/logs` behind agent SSO/JWT auth and an HTTPS reverse proxy, leaving only `/products` and `/api/chat/optimized` public.
2. **Per-IP Rate Limiting & Observability:** Add Redis/gateway rate limiting on `/api/chat/*` and a dashboard page in React for `GET /api/chat/logs` to monitor live token spend and cache hit rates.
3. **Hybrid / Fuzzy Retrieval & `shipped_at` Tracking:** Add typo-tolerant fuzzy/semantic fallback to `BM25Plus` for unseen Hinglish slang, and add an explicit `shipped_at` timestamp column in `orders` so courier transit delays are measured separately from warehouse packing time.
