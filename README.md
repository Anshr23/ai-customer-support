# Harbor & Pine — AI Customer Support Automation

An end-to-end, full-stack AI customer support system that monitors a Gmail inbox, triages incoming threads, retrieves grounded answers from a Postgres-backed knowledge base, enforces deterministic business rules, and provides a protected React + FastAPI operations dashboard for human-in-the-loop review.

> **Demo:** Record/embed your local walkthrough video or GIF here (inbox -> poller -> AI reply/escalation -> dashboard).

---

## Screenshots

### Operations Dashboard — Tickets & Threads
<!-- Replace with your screenshot after recording -->
<!-- ![Tickets Dashboard](./docs/tickets.png) -->

### Knowledge Base & Event Audit Log
<!-- Replace with your screenshot after recording -->
<!-- ![Knowledge Base & Events](./docs/kb-events.png) -->

---

## Key Features

### AI Email Pipeline ("Models Propose, Python Decides")
* **Two-Stage Triage & Resolution:** A classifier agent detects language, categorizes the thread (`paddle-boards`, `shelving`, `returns-and-warranty`, `shipping`, `other`), and flags immediate human escalations before a tool-using support agent drafts a grounded reply.
* **Tool-Grounded Knowledge Base:** The support agent dynamically queries `list_sections` and `get_section` from Supabase (`knowledge_base` table) and enforces brand voice, plain-text formatting, and output validation (`check_reply`).
* **Deterministic Business Rules:** Pure Python state-machine rules (`app/ai/rules.py` & `app/ai/decide.py`) override the LLM on attachments, refund/angry triggers, promised actions, and 7 product issue workflows (`ship-part`, `valve-check`, `new-board`, `patch-kit`, `ship-hardware-kit`, `ship-panels`, `full-replacement`, `exchange`).
* **Multi-LLM Fallback Engine:** Configurable comma-separated `FallbackModel` routing via Pydantic AI across **Groq** (`openai/gpt-oss-20b`, `openai/gpt-oss-120b`, `qwen`) and **Google Gemini** (`gemini-3.5-flash-lite`) to prevent free-tier `429`/`503` outages.

### Email Polling & Loop Protection
* **Idempotent Gmail Poller:** Polls `in:inbox -label:ai-processed` on a configurable interval, claims messages atomically in Postgres (`events` table) with retry tracking (`MAX_ATTEMPTS = 3`), and replies in-thread (`In-Reply-To`, `References`, `threadId`).
* **Anti-Loop & Escalation Guards:** Automatically skips `SENT` mail, messages from the support address itself, `Auto-Submitted` responders, `bulk`/`list`/`junk` mail, and threads already labeled `needs-human`.

### Operations Dashboard
* **Protected Access:** HTTP Basic Auth (`secrets.compare_digest`) protecting all `/api/*` routes.
* **Tickets & Thread Viewer:** Inspect customer tickets, status (`open`, `answered`, `escalated`), `proposed_action`s, full inbound/outbound message history, and trigger an on-demand inbox poll.
* **Event Audit Log:** Track every processed, skipped, and failed Gmail message with attempt counts, errors, and JSON results.
* **Live Knowledge Base Editor:** View and update knowledge base entries directly in Supabase without re-seeding.

### Automated Evaluations
* **Golden Email Suite (`pydantic-evals`):** 18 end-to-end test cases covering multi-language replies (English/German), valve-check flows, missing/cracked parts, prompt injection, and unknown topics — achieving **94.4% assertion accuracy (34/36)**.

---

## Architecture

```
Gmail Inbox ──► [Poller & Loop Guards] ──► [Supabase: events / tickets / messages]
                         │
                         ▼
             [Stage 1: Classifier Agent] ──(needs_human / attachments)──► [Escalate + Label: needs-human]
                         │
                         ▼
             [Stage 2: Support Agent + KB Tools] ──► [Deterministic Rules Engine]
                         │                                      │
                         ▼                                      ▼
               [Reply in Gmail Thread]              [Escalate with proposed_action]
                         │                                      │
                         └──────────────► [FastAPI + React Dashboard] ◄─────────────┘
```

---

## Tech Stack

### Backend & AI
* **Framework:** [FastAPI](https://fastapi.tiangolo.com/) (Python 3.13, `uv`)
* **AI & Evals:** [Pydantic AI](https://ai.pydantic.dev/) (`FallbackModel`, `pydantic-evals`)
* **LLM Providers:** [Groq](https://console.groq.com/) & [Google Gemini](https://aistudio.google.com/)
* **Email Integration:** Gmail API (`google-api-python-client`, OAuth2 refresh token)
* **Database:** [Supabase](https://supabase.com/) (PostgreSQL + `psycopg`)

### Frontend (`dashboard/`)
* **Framework:** [React 19](https://react.dev/) with [TypeScript](https://www.typescriptlang.org/) & [Vite](https://vitejs.dev/)
* **Styling & UI:** [Tailwind CSS v4](https://tailwindcss.com/), [Shadcn/ui](https://ui.shadcn.com/) (Radix UI + Lucide React)

---

## Getting Started

### Prerequisites
* Python 3.13+ and [uv](https://docs.astral.sh/uv/)
* Node.js 18+ and npm
* A Supabase (PostgreSQL) database
* Google Cloud OAuth credentials (`credentials.json`) for Gmail API access
* API keys for Google Gemini (`GOOGLE_API_KEY`) and/or Groq (`GROQ_API_KEY`)

### Installation

1. **Clone the repository and install dependencies:**
   ```bash
   git clone https://github.com/Anshr23/ai-customer-support.git
   cd ai-customer-support
   uv sync
   npm install --prefix dashboard
   ```

2. **Configure environment variables:**
   Copy `.env.example` to `.env` and fill in your credentials:
   ```env
   GOOGLE_CLIENT_ID=
   GOOGLE_CLIENT_SECRET=
   GOOGLE_REFRESH_TOKEN=
   DATABASE_URL=
   GOOGLE_API_KEY=
   GROQ_API_KEY=
   CLASSIFIER_MODEL=groq:openai/gpt-oss-20b,groq:qwen/qwen3-32b,google:gemini-3.5-flash-lite
   AGENT_MODEL=groq:openai/gpt-oss-120b,groq:qwen/qwen3-32b,google:gemini-3.5-flash-lite
   POLL_INTERVAL_SECONDS=30
   DASHBOARD_USERNAME=admin
   DASHBOARD_PASSWORD=your_dashboard_password
   PYDANTIC_AI_NO_BANNER=1
   ```
   *(Run `uv run python scripts/get_refresh_token.py` once to generate `GOOGLE_REFRESH_TOKEN`.)*

3. **Apply database schema and seed the knowledge base:**
   ```bash
   supabase db push
   uv run python -m scripts.seed_knowledge_base
   ```

4. **Run locally (3 terminals):**
   ```bash
   # Terminal 1: FastAPI backend
   uv run fastapi dev app/main.py

   # Terminal 2: Gmail poller
   uv run python -m app.poller

   # Terminal 3: React dashboard
   npm run dev --prefix dashboard
   ```
   *(Or build the frontend once with `npm run build --prefix dashboard` so FastAPI serves `dashboard/dist` directly.)*

5. **Run evaluations:**
   ```bash
   uv run python -m evals.run_evals
   ```

---

## API Endpoints

* `GET /health` — Service health check
* `GET /api/login` — Verify HTTP Basic Auth credentials
* `GET /api/tickets` — List all support tickets with status and `proposed_action`
* `GET /api/tickets/{ticket_id}/messages` — Fetch full inbound/outbound thread messages
* `GET /api/events` — List Gmail ingestion events (`processing`, `processed`, `skipped`, `failed`)
* `GET /api/knowledge-base` — List all knowledge base entries
* `PUT /api/knowledge-base/{entry_id}` — Update a knowledge base entry
* `POST /api/poll` — Trigger an immediate inbox poll cycle

---

## License

Distributed under the MIT License.
