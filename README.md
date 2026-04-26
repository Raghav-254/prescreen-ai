# prescreen-ai

AI recruiter-screen for SWE hiring. A voice agent runs structured 5–7 minute pre-screens, returns scored, structured candidate JSON, and only the candidates who clear the basics surface to the recruiter.

> **Built for the Bolna Full-Stack Engineer take-home assignment.**
> Full design rationale — problem statement, NFRs, architecture decisions, data model, agent prompts, evaluation, open risks — lives in [`design_doc.md`](./design_doc.md).

---

## Live links

| Resource | URL |
|---|---|
| **GitHub repo** | https://github.com/Raghav-254/prescreen-ai |
| **Frontend (Vercel)** | https://prescreen-ai-frontend-ceesdgbc8-raghav-254s-projects.vercel.app |
| **Backend (HF Spaces)** | https://rmittal-254-prescreen-ai-backend.hf.space |
| **OpenAPI docs** | https://rmittal-254-prescreen-ai-backend.hf.space/docs |
| **Health check** | https://rmittal-254-prescreen-ai-backend.hf.space/api/health |
| Design doc | [`design_doc.md`](./design_doc.md) |
| Diagrams | [`diagrams/`](./diagrams/) (HLD + data model `.excalidraw` files) |

---

## What it does

A recruiter creates a **campaign** for an open role with concrete must-haves — stack and years of experience, comp band, notice ceiling, location, work authorization, and up to two custom questions. They add candidates by name + phone (single form or CSV upload). One click triggers a real outbound phone call where an AI agent runs a structured 5–7 minute screen. After the candidate hangs up, the system extracts structured data via OpenAI, scores fit deterministically against the campaign requirements, and the dashboard updates within one poll cycle. The recruiter reviews the transcript + score breakdown and clicks **Advance** or **Reject** with a note.

---

## Architecture (HLD)

End-to-end candidate screening flow, **five stages**:

![HLD: 5-stage end-to-end screening flow](./diagrams/hld.png)

> Source for the diagram: [`diagrams/hld_5_stage_flow.excalidraw`](./diagrams/hld_5_stage_flow.excalidraw) — open and edit in Excalidraw.

### Stage-by-stage

1. **Recruiter (browser)** — opens a Vite + React + TypeScript SPA on Vercel. The dashboard polls the backend over REST every 3 seconds for state changes (chosen over websockets for MVP simplicity; documented in `design_doc.md` AD-5).
2. **Web app → Backend** — clicking *Start screens* POSTs to the FastAPI backend on Hugging Face Spaces. The backend persists a `Call` row, packs the campaign's must-haves as Bolna `user_data` variables, and POSTs to `https://api.bolna.ai/call`, storing the returned `execution_id` as the idempotency key.
3. **Voice agent** — Bolna dials the candidate over a Twilio outbound number. The agent runs the structured screen using the system prompt from `app/prompts/recruiter_screen.py`; campaign variables are substituted at call time via Bolna's `{var}` template syntax.
4. **Webhook return** — when the call ends, Bolna POSTs back to `/api/webhooks/bolna`. Our handler verifies HMAC if signed, dedupes on `execution_id`, ignores non-terminal statuses (`ringing`, `in-progress`, `call-disconnected`). For terminal `completed` status, we send the transcript through OpenAI gpt-4o-mini in JSON mode against our 6-field schema. (Why server-side re-extraction instead of Bolna's native: their extraction wraps output in a `subjective`/`objective`/`confidence` envelope, not the JSON our scoring engine consumes — see `design_doc.md` AD-3b.)
5. **Score → dashboard** — a deterministic scoring function (pure function over `extraction × requirements`) emits a 0–100 fit score, a hard-disqualifier flag, and a per-requirement breakdown with reasons. The next 3-second poll catches it; the candidate row flips from `calling` to `screen_complete`.

---

## Tech stack

| Layer | Choice | Why |
|---|---|---|
| Frontend | **Vite + React 18 + TypeScript + Tailwind** | Fast dev loop, polished SPA in hours not days |
| Backend | **FastAPI + Python 3.12 + SQLModel + Pydantic v2** | One model definition powers request validation, extraction validation, OpenAPI schema |
| Database | **SQLite (MVP)** → Postgres on Supabase (v1) | Zero infra; HF Spaces ephemeral disk is fine for demo, Supabase is the documented v1 swap |
| Voice | **Bolna agent + Twilio outbound number** | Bolna for AI conversation + extraction; Twilio for PSTN dialing |
| LLM (extraction) | **OpenAI gpt-4o-mini, JSON mode** | Cheap (~$0.0005/call), guaranteed-valid JSON via `response_format` |
| Logging | **structlog** | JSON output, correlation IDs (`campaign_id` + `bolna_call_id`) on every line |
| Deploy — frontend | **Vercel** (free tier, no card) | Static SPA, instant deploy from CLI or GitHub connect |
| Deploy — backend | **Hugging Face Spaces (Docker SDK, CPU basic)** | Free, no card, always-on; Dockerfile + `fly.toml` also committed for Fly.io alternative |

---

## Data model

Four tables. SQLite for MVP (Postgres-compatible — swap `DATABASE_URL` to migrate). Visual version at [`diagrams/data_model.excalidraw`](./diagrams/data_model.excalidraw).

```
┌──────────────────┐    ┌────────────────────────┐    ┌──────────────────┐    ┌──────────────────┐
│   campaigns      │    │      candidates        │    │      calls       │    │   extractions    │
├──────────────────┤    ├────────────────────────┤    ├──────────────────┤    ├──────────────────┤
│ id        UUID PK│    │ id          UUID PK    │    │ id        UUID PK│    │ id        UUID PK│
│ role_title       │    │ campaign_id FK ────────┼──┐ │ candidate_id FK ─┼──┐ │ call_id    FK ───┼──┐
│ stack_reqs JSONB │1──N│ name                   │  │ │ bolna_call_id    │  │ │ current_comp     │  │
│ comp_band  JSONB │    │ phone (E.164)          │  │ │   str UNIQUE     │  │ │ expected_comp    │  │
│ max_notice_days  │    │ resume_link?           │  │ │ state  enum      │  │ │ notice_period_d  │  │
│ location_req JSONB    │ state         enum     │  │ │ started_at       │1─┘ │ location_pref    │  │
│ work_auth_req    │    │ ┌─ score (inlined ───┐ │  │ │ ended_at         │    │ work_auth        │  │
│ custom_questions │    │ │   per DD-3) ──────┐│ │  │ │ transcript_text  │1───┤ stack_experience │  │
│ created_at       │    │ │ fit_score   int   ││ │1─┘ │ recording_url    │    │ interest_level   │  │
│ updated_at       │    │ │ hard_dq_flag bool ││ │    │ created_at       │    │ custom_answers   │  │
└──────────────────┘    │ │ score_breakdown   ││ │    │ updated_at       │    │ raw_json         │  │
                        │ └───────────────────┘│ │    └──────────────────┘    │ extracted_at     │  │
                        │ recruiter_decision?  │ │                            └──────────────────┘  │
                        │ recruiter_note?      │ │                                                   │
                        │ decision_at?         │ │                                                   │
                        │ created_at           │ │                                                   │
                        │ updated_at           │ │                                                   │
                        └──────────────────────┘ │                                                   │
                                                 └───────────────────────────────────────────────────┘
                                                  campaigns 1—N candidates · candidates 1—1 calls · calls 1—1 extractions
```

**Key decisions** (full rationale in `design_doc.md` section 5.4):

- **Fit score + breakdown inlined on `candidates`** (DD-3) — no separate `scores` table. Re-scoring isn't an MVP flow; the dashboard list view stays O(1) per row.
- **`bolna_call_id` UNIQUE on `calls`** (DD-5) — webhook idempotency enforced at the DB level, not just in the handler. Bolna can retry as much as it wants.
- **JSONB columns for semi-structured fields** (DD-2) — `stack_requirements`, `comp_band`, `location_requirement`, `score_breakdown` all evolve over time; column-per-field would thrash the schema.
- **Out of scope (MVP):** no separate `scores` table, no `recruiters`/`organizations`/`teams`, no `audit_log`, no Alembic migrations (schema regenerated from SQLModel on startup), no soft-deletes. Each deferral has an explicit v1 trigger documented in `design_doc.md` section 5.7.

---

## API reference

FastAPI auto-generates the full OpenAPI schema at `/docs` (Swagger UI). What follows is the abridged surface.

### Endpoints

```
GET    /api/health                                  — liveness + bolna_configured flag
POST   /api/campaigns                               — create a campaign
GET    /api/campaigns                               — list campaigns (with candidate counts)
GET    /api/campaigns/{id}                          — campaign detail
POST   /api/campaigns/{id}/candidates               — add a single candidate (JSON body)
POST   /api/campaigns/{id}/candidates/csv           — bulk upload candidates (multipart CSV)
GET    /api/campaigns/{id}/candidates               — list candidates (?state= filter, masked phone)
GET    /api/candidates/{id}                         — candidate detail (joined: campaign + call + extraction)
POST   /api/candidates/{id}/call                    — trigger Bolna outbound call (returns 202)
PATCH  /api/candidates/{id}/decision                — record advance/reject decision
POST   /api/webhooks/bolna                          — Bolna webhook receiver (HMAC-verified, idempotent)
```

### Conventions

- All `application/json` except CSV upload (`multipart/form-data`).
- IDs are UUID v4 in canonical string form.
- Money is integer **rupees** (₹32 lakhs = `3200000`), not paise.
- Timestamps are ISO 8601 UTC.
- No application-level auth on recruiter endpoints in MVP — see `design_doc.md` section 3.1 + section 3.4 for threat model.
- Webhook handler verifies `X-Bolna-Signature` (HMAC-SHA256) when present; accepts unsigned with a warning otherwise (Bolna does not currently document a signing scheme).
- Uniform error shape on non-2xx:
  ```json
  { "error": { "code": "validation_error", "message": "...", "details": {...} } }
  ```

### Sample requests

**Create a campaign:**
```bash
curl -X POST https://rmittal-254-prescreen-ai-backend.hf.space/api/campaigns \
  -H "Content-Type: application/json" \
  -d '{
    "role_title": "Senior Backend Engineer — Payments",
    "stack_requirements": [{"stack": "Go", "min_yoe": 3}, {"stack": "Kafka", "min_yoe": 2}],
    "comp_band": {"fixed_min": 2500000, "fixed_max": 4500000, "currency": "INR"},
    "max_notice_days": 60,
    "location_requirement": {"mode": "hybrid", "city": "Bangalore"},
    "work_auth_requirement": "india_citizen",
    "custom_questions": ["Comfortable with on-call rotation, ~1 week per month?"]
  }'
```

**Trigger a screen:**
```bash
curl -X POST https://<host>/api/candidates/<candidate_id>/call \
  -H "Content-Type: application/json" -d '{}'
# → 202 { "call_id": "...", "bolna_call_id": "...", "state": "initiated" }
```

**Webhook contract** (Bolna → us, verified against Bolna's docs 2026-04-24):

| Top-level field | Used for |
|---|---|
| `id` | Execution id; idempotency dedup key |
| `status` | `completed` / `failed` / `in-progress` / `queued` — non-terminal statuses logged + ignored |
| `transcript` | Plain-text conversation → `calls.transcript_text` |
| `extracted_data` | Bolna's wrapped output; we re-extract via OpenAI for our schema |
| `answered_by_voice_mail` | `true` → `calls.state = no_answer` |
| `telephony_data.recording_url` | → `calls.recording_url` |

---

## Scripts

### `scripts/process_bolna_call.py`

Bolna's chat / browser tester sometimes lands its post-call data via a different lifecycle than real PSTN calls (we hit one of these mismatches during development — see `design_doc.md` section 10.1). This script lets you take any Bolna execution and force-process it through the same pipeline as the live webhook handler — fetch transcript → OpenAI extract → deterministic score → persist → mark candidate as `screen_complete`.

**Two input modes:**

```bash
# (1) Fetch live from Bolna's API (uses BOLNA_API_KEY from .env):
cd backend
.venv/bin/python -m scripts.process_bolna_call <candidate_id> --execution-id <bolna-execution-id>

# (2) Read from a saved JSON file (e.g., paste from Bolna's call-detail UI):
.venv/bin/python -m scripts.process_bolna_call <candidate_id> --json-file ./call.json
```

Both modes do the same thing internally: GET Bolna's call data → `find_bolna_subjective()` to extract the prose summary → OpenAI gpt-4o-mini → `score_candidate()` → persist. Output ends with:

```
DONE — Rahul Mittal scored 88/100
Hard DQ: False
Refresh dashboard: http://localhost:5173/candidates/<uuid>
```

**Why this exists** — operational recovery. If a webhook is missed (cloudflared dies, HF Space is rebooting, Bolna's delivery flakes), the data is still on Bolna's side. This script bridges it back.

---

## Local development

### Prerequisites

- Python 3.12+ (use `python3.12 -m venv` explicitly — system `python3` on macOS is often 3.9)
- Node.js 20+ and `npm`
- Bolna account with a configured outbound agent (see `design_doc.md` section 6 for system prompt + extraction prompt content; `app/prompts/recruiter_screen.py` is the source of truth — `python -m app.prompts.recruiter_screen` prints all three blocks ready to paste into the Bolna UI)
- Twilio trial number wired into Bolna's Providers section
- Cloudflare Tunnel or ngrok for local webhook exposure (only needed if testing against the local backend instead of the deployed one)

### Setup

```bash
# Backend
cd backend
cp .env.example .env
# Edit .env — fill in BOLNA_API_KEY, BOLNA_AGENT_ID, OPENAI_API_KEY

python3.12 -m venv .venv
source .venv/bin/activate
pip install -e .

# Frontend
cd ../frontend
cp .env.example .env   # default VITE_API_BASE points at localhost — fine for dev
npm install
```

### Run

```bash
# Terminal 1 — backend
cd backend
.venv/bin/uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
# → http://localhost:8000  · OpenAPI docs at /docs

# Terminal 2 — frontend
cd frontend
npm run dev
# → http://localhost:5173

# Terminal 3 — webhook tunnel (only if testing against localhost)
cloudflared tunnel --url http://localhost:8000
# Copy the https://*.trycloudflare.com URL into Bolna's Analytics tab as the webhook URL
```

### End-to-end smoke test

1. Open `http://localhost:5173` → click **+ New role**.
2. Fill in role + stack reqs + comp band + location + 1 custom question. Save.
3. Add a candidate with **your verified phone** in E.164 format.
4. Click **▶ Start screens**. Phone rings within ~15 s.
5. Answer, run through the structured screen, hang up.
6. Within ~30 s, dashboard updates: `screen_complete` + score + breakdown.
7. Click the candidate → review transcript / recording / extracted fields. **Advance** or **Reject** with a note.

If the webhook doesn't arrive (tunnel dropped, Bolna delivery delayed) — use `scripts/process_bolna_call.py` to force-process the call manually.

---

## Deployment

**Backend** runs on **Hugging Face Spaces** (Docker SDK, free tier, no card required, always-on CPU).
**Frontend** runs on **Vercel** as a static SPA (free tier, no card).
See `design_doc.md` section 10.5 for the deployment-decision rationale (why HF over Fly.io after Fly's late-2024 pricing change).

A `Dockerfile` + `fly.toml` are also committed for Fly.io as an alternative.

### Backend → Hugging Face Spaces

```bash
# 1. Create a new Space at https://huggingface.co/new-space
#      SDK: Docker → Blank · Hardware: CPU basic · Visibility: Public

# 2. Add the new Space as a git remote in the backend dir
cd backend
git init      # if not already
git remote add hf https://huggingface.co/spaces/<your-hf-username>/prescreen-ai-backend

# 3. Push
git add .
git commit -m "deploy backend to HF Spaces"
git push hf main:main
# (HF defaults to `main`; first push prompts for username + access token from huggingface.co/settings/tokens)

# 4. Set Space secrets via the HF UI (Space → Settings → Variables and secrets):
#      OPENAI_API_KEY, BOLNA_API_KEY, BOLNA_AGENT_ID
#      CORS_ORIGINS = https://<vercel-url>,http://localhost:5173

# 5. Verify
curl https://<hf-username>-prescreen-ai-backend.hf.space/api/health
# Expected: {"status":"ok","bolna_configured":true}
```

### Frontend → Vercel

```bash
cd frontend
npm i -g vercel
vercel login

vercel                                          # first deploy — accept defaults
vercel env add VITE_API_BASE production         # paste: https://<hf-username>-prescreen-ai-backend.hf.space/api
vercel --prod
```

After the production deploy returns the Vercel URL, go back and update `CORS_ORIGINS` on the HF Space to include it (Space restarts automatically).

### Post-deploy: point Bolna at the deployed webhook

In Bolna agent UI → **Analytics tab** → **Push Execution Data to Webhook** → paste:
```
https://<hf-username>-prescreen-ai-backend.hf.space/api/webhooks/bolna
```

### Known limitation: ephemeral disk

HF Spaces' free tier has ephemeral filesystem — SQLite data is wiped on rebuild/restart. For demo, acceptable (recreate role + candidate via the dashboard in 30 s). For production, swap `DATABASE_URL` (set as a Space secret) to a Supabase Postgres connection string — also free, no card.

### Cleanup

- HF Space: Space settings → bottom of page → **Delete this space**
- Vercel: `vercel projects rm <project-name>`

---

## Key design decisions

Three decisions a reviewer typically asks about. Full set with tradeoffs and revisit-triggers in `design_doc.md` section 4.4 and section 10.

1. **No application-level auth in MVP.** Threat model documented in `design_doc.md` section 3.1: short-lived demo URL + unguessable UUIDv4 IDs + Bolna's account-level rate limits cap realistic abuse. HMAC on the webhook covers the only publicly-reachable mutation endpoint that actually matters. Per-user JWT auth is the first v1 commitment (section 3.2 N21).

2. **Server-side OpenAI re-extraction is the production path, not the fallback.** Bolna's "Free Text" post-call extraction wraps output in a `subjective`/`objective`/`confidence` envelope, not arbitrary JSON. "Pre-defined" mode emits categoricals only. Reconciling per-field rules requires ~12 separate UI configurations. One server-side gpt-4o-mini call (JSON mode, ~$0.0005/call) gives us a schema we control, with one place to evolve. Implementation in `app/services/openai_extraction.py`.

3. **Deterministic scoring, not LLM-judged.** A pure function over `(extraction_json, campaign_requirements)` produces score + per-requirement breakdown. Why: a recruiter has to defend the score to a hiring manager, and *"the LLM said 73"* is not defensible. Each point is traceable to a requirement. Implementation in `app/services/scoring.py` (pure, trivially unit-testable).

---

## What's out of scope (MVP)

Full deferral list with v1 triggers in `design_doc.md` section 2.5, section 3.4, section 5.7, section 8.5, section 9.5. Headlines:

- No application-level auth, no multi-tenancy, no RBAC
- No retry queue / backoff (failed calls re-triggered manually for now)
- No evaluation harness (golden set, regression gates) — `design_doc.md` section 7 has the methodology
- No Alembic migrations — SQLModel `metadata.create_all()` on startup
- No real-time websocket dashboard updates — REST polling at 3 s
- No SMS consent opt-in — demo uses pre-consented candidate (the operator's own phone)
- No automatic recording retention / TTL — operator-managed for MVP

---

## Project layout

```
prescreen-ai/
├── README.md                       — this file
├── design_doc.md                   — full design rationale (1200+ lines)
├── diagrams/
│   ├── hld_5_stage_flow.excalidraw — visual version of the HLD above
│   ├── data_model.excalidraw       — visual version of the data model above
│   └── _generate.py                — script that builds them (reproducible)
├── backend/
│   ├── pyproject.toml
│   ├── Dockerfile                  — for HF Spaces / Fly.io / any container host
│   ├── fly.toml                    — Fly.io alternative deploy config
│   ├── README.md                   — HF Spaces frontmatter (sdk: docker, app_port: 8000)
│   ├── .env.example
│   ├── app/
│   │   ├── main.py                 — FastAPI app, CORS, lifespan
│   │   ├── config.py               — Pydantic settings
│   │   ├── database.py             — SQLModel engine + session
│   │   ├── models.py               — Campaign, Candidate, Call, Extraction
│   │   ├── schemas.py              — Pydantic API contracts
│   │   ├── logging.py              — structlog config + PII masking
│   │   ├── prompts/
│   │   │   └── recruiter_screen.py — single source of truth for agent prompts
│   │   ├── routes/
│   │   │   ├── campaigns.py
│   │   │   ├── candidates.py
│   │   │   ├── calls.py
│   │   │   ├── webhooks.py         — HMAC + idempotent + status-aware
│   │   │   └── health.py
│   │   ├── services/
│   │   │   ├── bolna.py            — thin Bolna HTTP client, VoiceProvider protocol
│   │   │   ├── agent_context.py    — composes Bolna user_data payload from campaign
│   │   │   ├── openai_extraction.py — gpt-4o-mini extraction (JSON mode)
│   │   │   └── scoring.py          — deterministic fit-score engine (pure function)
│   │   └── utils/
│   │       └── hmac_verify.py
│   ├── scripts/
│   │   └── process_bolna_call.py   — manual pipeline trigger for missed webhooks
│   └── tests/                      — 23 passing tests (prompts, extraction, scoring)
└── frontend/
    ├── package.json
    ├── vite.config.ts
    ├── vercel.json
    └── src/
        ├── App.tsx
        ├── lib/api.ts              — typed fetch client
        ├── pages/
        │   ├── CampaignsList.tsx
        │   ├── CampaignDetail.tsx
        │   └── CandidateDetail.tsx
        └── components/
            ├── CreateCampaignModal.tsx
            ├── AddCandidateForm.tsx
            ├── ScoreRing.tsx
            └── StateBadge.tsx
```

