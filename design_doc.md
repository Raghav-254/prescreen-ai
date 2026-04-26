# Design Doc: AI Recruiter-Screen for SWE Hiring

**Assignment:** Bolna Full-Stack Engineer take-home
**Author:** Rahul Mittal (rmittal@linkedin.com)
**Status:** Draft — in progress
**Last updated:** 2026-04-24

---

## 1. Problem Statement

### 1.1 Context
Every SWE hire — from junior to staff — begins with a **recruiter screen**: a 15–25 minute phone call that happens *before* any technical round. The purpose of this call is almost entirely structured data collection, not technical evaluation. The recruiter confirms that the candidate clears a set of non-negotiable filters (comp, notice, location, visa, stack depth) and captures context that the hiring manager and interview loop will need downstream.

This call is high-volume, low-variance, and repetitive. It is also the single largest consumer of recruiter time in the SWE hiring funnel.

### 1.2 The Pain
For a typical tech recruiter managing 3–5 open SWE reqs:

- **40–60% of candidates are disqualified on basics** (comp mismatch, notice period too long, wrong location, visa constraint, insufficient YOE on required stack). The recruiter only learns this *during* the call — after already spending 15–25 minutes.
- **Recruiter throughput is capped by calendar availability**, not by the size of the candidate pipeline. Good candidates sit in the queue for days waiting for a screen slot, and drop off to competing offers.
- **Extracted data is inconsistent** — free-text notes in an ATS, never normalized. Hiring managers can't filter "show me everyone with 3+ years of production Go experience expecting under ₹60L fixed" because that data was never captured in a structured field.
- **Scheduling overhead is enormous** — back-and-forth emails to book a 20-minute call that will disqualify the candidate in the first 5 minutes.

### 1.3 Who Feels the Pain
| Persona | Pain |
|---|---|
| **Tech recruiter** | Burns hours on calls that end in rejection; can't scale pipeline without adding headcount |
| **Hiring manager** | Slow time-to-first-interview; inconsistent / incomplete candidate context at handoff |
| **Candidate** | Waits days for a recruiter slot; repeats the same basic info to every company |
| **TA leadership** | Cannot report on funnel quality because screen-stage data is unstructured |

### 1.4 Why Existing Solutions Fall Short
- **HackerRank / CoderPad / Karat** address *technical* screening — a different, later stage. They do not replace the recruiter screen.
- **ATS-native chatbots** (Paradox, Eightfold) work via chat/SMS, which has low completion rates for passive senior candidates and cannot handle nuanced comp/notice negotiations.
- **Human BPO screening services** scale cost linearly with volume and introduce quality variance.
- **Internal "screening questionnaires" in ATSs** are form-fill, suffer drop-off, and cannot probe follow-ups (e.g. "you said 3 years of Go — was that primary language or supporting?").

A **voice AI agent** is the right primitive here because: (a) voice has higher completion rates than forms for senior candidates, (b) the agent can probe follow-ups dynamically, (c) structured extraction from transcripts is a task LLMs now do reliably, and (d) the per-call marginal cost is ~₹20–₹50 vs ~₹500–₹1,500 of loaded recruiter time.

### 1.5 Proposed Solution (one-liner)
A web app where a recruiter uploads a JD and a list of candidates, and a Bolna-powered voice agent conducts JD-aware recruiter screens at scale, returning structured candidate data, a transcript, and a fit score — so the recruiter only spends time on candidates who have already cleared the basics.

### 1.6 Outcome Metric
**Primary:** Recruiter hours saved per 100 candidates screened.
> Target: reduce from ~35 hrs (100 × 21 min avg) to ~5 hrs (recruiter only reviews qualified handoffs + edge cases). **~85% reduction.**

**Secondary (quality guardrails — to ensure we don't just move fast and break things):**
- % of AI-qualified candidates who clear the subsequent *technical* screen (proxy for handoff quality — should match or beat the human-screened baseline).
- Candidate CSAT on the screening experience (NPS-style, single question at call end).
- Extraction accuracy on the 6 critical fields (comp, notice, location, visa, YOE-on-stack, interest level) — measured against a golden set of 20–30 recruiter-verified transcripts.

---

## 2. Functional Requirements

Two lists: what ships in the 6-hour MVP, and what's deliberately not in scope.

### 2.1 Actors

- **Recruiter** — primary user. Creates campaigns, adds candidates, reviews results, advances or rejects.
- **Candidate** — receives the outbound call. No direct app interaction.
- **System / Voice Agent** — places the call, runs the structured screen, extracts and scores.

### 2.2 MVP Capabilities

**M1 · Create a campaign** — one row per open role, capturing role title, stack requirements (with minimum YOE per stack), comp band (fixed min-max in INR), max notice days, location requirement (onsite city / hybrid / remote), work-authorization requirement, and up to 2 custom must-confirm questions.

**M2 · Add candidates** — single-candidate form (name, phone in E.164, optional resume link) and CSV bulk upload. Phone format validation; per-campaign dedupe.

**M3 · Trigger a screen** — per-candidate "Start screen" + batch "Start all pending." Backend dispatches via Bolna API with JD as dynamic variables. Candidate state moves `pending → calling → screen_complete | failed | no_answer`.

**M4 · Conduct the call** — agent opens with consent + AI disclosure, runs the structured flow (current role, stack depth per required stack, comp current + expected, notice, location, work auth, interest level, custom questions), handles one follow-up probe per ambiguous answer, hard-caps at 10 min.

**M5 · Capture call artifacts** — webhook delivers status, transcript, recording URL, extraction. Backend persists all against the candidate record.

**M6 · Score candidate fit** — deterministic, server-side. Returns 0-100 fit score, hard-disqualifier flag, per-requirement breakdown (pass / soft / fail) with one-line reasons.

**M7 · Review dashboard** — campaign-scoped candidate list with state, score, DQ flag. Filter by state; sort by score.

**M8 · Per-candidate detail view** — extracted fields rendered cleanly, transcript collapsible, recording inline, per-requirement breakdown with reasons, advance/reject buttons with a note (rejection requires a note).

**M9 · End-to-end demo flow** — campaign → candidate → real outbound call → call completes → score appears → recruiter advances. Live, on the deployed app.

### 2.3 Out of Scope for MVP

Everything below is deliberately not in the 6-hour build. Each row is documented so the reviewer sees scope discipline, not oversight. None are technically hard; they're cut to keep the build focused.

| Deferred | Why deferred | Where it lives in the roadmap |
|---|---|---|
| Application-level auth (login, JWT, RBAC, multi-tenant) | Demo URL obscurity + UUIDv4 IDs + Bolna trial restrictions cap the realistic abuse vector for a 1-week evaluation window | First v1 commitment |
| SMS/email candidate consent + opt-out | Demo uses a pre-consented candidate (operator's own phone) | v1 (DPDP alignment) |
| ATS integration (Greenhouse / Lever) | CSV in + JSON-shaped state out proves the data shape; live ATS sync is engineering-heavy, not differentiating | v1 |
| Recruiter analytics + reporting | Single-recruiter MVP doesn't have the data volume to warrant it | v1 |
| Hiring-manager + admin roles | Recruiter role alone demonstrates the value | v1 |
| Custom question library + reusable templates | Up to 2 ad-hoc questions per campaign is enough for the screen | v1 |
| Audit log table | Structured stdout logs cover state-change traceability for the demo | v1 (compliance / dispute) |
| Notifications (Slack, email on completion) | Dashboard polling at 3 s is the notification channel for MVP | v1 |
| Retry / backoff on call failure | Failed calls re-triggered manually | v1 |
| Scheduled / time-window calls | All calls dispatched immediately; no candidate-timezone awareness | v1 |
| Recruiter-editable agent prompts | Prompts live in `app/prompts/recruiter_screen.py`; reviewer-friendly, source-of-truth | v1 (UI editor) |
| Real-time live-call transcript | Post-call transcript is sufficient to prove the feature | Roadmap |
| Multi-language (Hindi, Tamil, etc.) | English-only for the SWE-screening niche | Roadmap |
| Inbound sourcing (LinkedIn Recruiter, Naukri pulls) | CSV upload covers the input channel | Roadmap |
| Candidate-initiated reschedule | Outbound-only in MVP | Roadmap |
| Sentiment / interest LLM-scoring | Self-reported interest level is the MVP signal | Roadmap |
| Calibration mode (shadow recruiter on first N calls) | Requires deployed product with real recruiters | Roadmap |
| Natural-language hiring-manager search | Filter + sort is enough at MVP scale | Roadmap |
| Golden-set regression pipeline | Methodology described in §7; structure ships in v1 | v1 |
| Fairness / bias audit tooling | Sketched in §3.2 out-of-scope; needs production volume to be meaningful | Roadmap |
| Full DPDP compliance tooling (retention, right-to-delete, PII redaction) | Mentioned in §3.2 out-of-scope | v1 (legal-driven) |

## 3. Non-Functional Requirements

Two lists: what the MVP must hit, and what's deliberately deferred. Every MVP item is non-negotiable — if broken, the demo fails. The deferred list is the v1 + roadmap consolidated.

### 3.1 MVP Targets

| # | Concern | Target |
|---|---|---|
| N1 | Reliability | Single triggered call completes end-to-end: trigger → ring → screen → webhook → artifacts persisted. The demo. |
| N2 | Reliability | Webhook idempotency — dedupe by `bolna_call_id` so retries don't double-score |
| N3 | Security | Webhook signature verification — HMAC-SHA256 when present; unsigned accepted with a warning (Bolna doesn't currently sign) |
| N4 | Privacy | Consent + recording disclosure on the agent's opening line; candidate can decline |
| N5 | Security | Secret hygiene — all keys via env vars; `.env` gitignored, `.env.example` checked in |
| N6 | Quality | Extraction spot-check — 6 critical fields (comp, notice, location, work auth, stack YOE, interest) extract correctly on ≥ 3 manual demo calls |
| N7 | Observability | Structured JSON logs at every decision point; `campaign_id` + `bolna_call_id` correlation on every line |
| N8 | Reliability | Graceful failure UI — failed / no-answer / timed-out calls surface clearly; never a blank row or crashed page |
| N9 | Performance | Loose targets — call connect < 15 s, webhook → dashboard visibility < 10 s, dashboard page load < 2 s |

**No user-facing auth in MVP.** Threat model: short-lived demo URL + unguessable UUIDv4 IDs + Bolna's verified-numbers gate cap the realistic abuse vector for the assignment evaluation window. Webhook authenticity is preserved via HMAC (N3). Per-user auth is the first v1 commitment.

### 3.2 Out of Scope for MVP

Consolidated list of v1 + roadmap items, with the deferral reason. Each row is intentional, not an oversight.

| Concern | Deferred capability | Why deferred |
|---|---|---|
| Performance | Tightened p95 latency targets (connect < 10 s, webhook → UI < 5 s) | Loose MVP targets are enough; tightening needs production traffic to validate |
| Performance | Concurrency for 100+ calls (job queue, rate-limit-aware dispatch) | Single sequential demo call proves the flow |
| Performance | Real-time websocket dashboard (replace 3 s polling) | Polling at 3 s is adequate; websockets add infra and don't change the story |
| Reliability | Call success rate ≥ 99.5%, retry/backoff, graceful degradation when Bolna unreachable | Manual re-trigger in MVP |
| Reliability | Multi-region HA, DR + backup, voice-provider circuit breaker | Single-region single-node is fine for the demo |
| Quality (AI) | Extraction accuracy ≥ 95% on a golden set; <10% recruiter-override rate; <2% false-negative DQ; <1% hallucination on numerics | Methodology in §7; needs production data |
| Quality (AI) | Fairness slicing, accent/language robustness | Roadmap; needs production volume |
| Security | Application-level auth (per-user JWT, RBAC, multi-tenant) | Threat model in §3.1 holds for the demo window |
| Security | PII masking in logs, column-level at-rest encryption | TLS in transit + ephemeral demo data is sufficient |
| Privacy | SMS consent opt-in, right-to-delete, data residency, retention policies | Pre-consented demo candidate; full DPDP compliance is v1 work |
| Observability | Metrics pipeline (Prometheus-style counters/histograms), alerting on quality regressions | stdout JSON logs cover live-demo debugging |
| Observability | On-call runbook + SLO dashboard | No on-call rotation in MVP |
| Accessibility | WCAG 2.1 AA audit | Semantic HTML + keyboard nav is the MVP floor |
| Accessibility | Hearing-impaired alternate text-based screen | Roadmap; voice-only product limitation |
| Cost | Per-call cost ceiling enforced at runtime (< ₹50/call) | Design principle, not a runtime gate |
| Extensibility | `VoiceProvider` interface for Vapi/Retell adapters; LLM provider abstraction | Single-provider hardcoded for MVP; both are documented architectural intents |
| Extensibility | Scoring rules as external config (JSON/YAML) | Rules live in code for MVP; configurable in v1 |
| Extensibility | Alembic migrations | SQLModel `metadata.create_all()` on startup; Alembic earns its keep when live data can't be nuked |

**Notes on the targets:**
- Cost numbers (₹50/call, ₹400+ loaded recruiter cost) are assumptions; the unit-economics story holds even if Bolna pricing is materially higher.
- Quality numbers (95% accuracy, <10% override, etc.) are defensible starting points, not measured baselines. The first v1 launch will replace these with measurements.
- **Recruiter-override rate is the production north-star** — if the agent regresses, this is the first metric to move (§7).

---

## 4. System Architecture

### 4.1 High-Level View

The system is a **thin-orchestration, two-tier web app**. Our code owns the recruiter-facing React SPA, the FastAPI backend, and the glue that talks to Bolna; Bolna owns everything voice-related (telephony, STT/TTS, the LLM conversation, post-call extraction); Supabase owns Postgres hosting. We stay deliberately thin because the hard problems (voice quality, latency, call reliability, DB HA) are problems Bolna and Supabase have already solved — re-solving them is how this project misses its 6-hour budget.

```
     ┌────────────┐
     │  Recruiter │
     │  (browser) │
     └─────┬──────┘
           │ HTTPS
           ▼
┌─────────────────────┐        ┌──────────────────────────────┐        ┌──────────────┐
│  React SPA          │──CORS─▶│  FastAPI Backend             │──SQL──▶│  Supabase    │
│  (Vite build,       │  JSON  │  (Python 3.11, Pydantic)     │        │  Postgres    │
│   served by Vercel  │        │                              │        │  (free tier) │
│   static hosting)   │        │  /api/campaigns              │        └──────────────┘
│                     │        │  /api/candidates             │
│  React 18 + TS      │        │  /api/calls                  │
│  Tailwind +         │        │  /api/webhooks/bolna ◀───────┼────────┐
│  shadcn/ui          │        │  /api/score (internal)       │        │ webhook
└─────────────────────┘        │                              │        │ (HMAC-signed)
                               │  Runs as:                    │        │
                               │  - local uvicorn + ngrok     │        │
                               │    (demo topology)           │        │
                               │  - Vercel Python             │        │
                               │    serverless functions      │        │
                               │    (production deploy)       │        │
                               └──────────────┬───────────────┘        │
                                              │ POST /v1/calls         │
                                              ▼                        │
                                      ┌───────────────────┐            │
                                      │  Bolna platform   │────────────┘
                                      │  (voice agent,    │
                                      │  STT, TTS, LLM,   │
                                      │  extraction,      │
                                      │  recording host)  │
                                      └─────────┬─────────┘
                                                │ PSTN call
                                                ▼
                                      ┌───────────────────┐
                                      │  Candidate phone  │
                                      └───────────────────┘
```

The backend has two runtime targets: (a) **local uvicorn + ngrok** for the demo, and (b) **Vercel Python serverless functions** for the deployed artifact. Both consume the same FastAPI app code. The demo uses the local path because Vercel's serverless cold starts (1–3 s on Python) add live-demo risk that ngrok + always-hot uvicorn removes for free.

### 4.2 Component Responsibilities

| Component | Owns | Does NOT own |
|---|---|---|
| **React SPA (frontend)** | Recruiter UX: campaign creation form, candidate list, detail view, transcript playback, advance/reject actions, polling loop | Business logic, data persistence, any secret |
| **FastAPI backend** | Orchestration: campaign/candidate CRUD, call dispatch to Bolna, webhook reception, HMAC verification, score computation, state transitions, all secret handling | Voice, STT/TTS, LLM turn-taking, UI rendering |
| **Supabase Postgres** | All persistence: campaigns, candidates, calls, transcripts (text), extractions (JSONB), scores, audit trail | Recording binary storage (URLs only; Bolna hosts audio) |
| **Bolna** | Voice agent runtime: telephony, STT/TTS, LLM turn-taking, post-call structured extraction, recording hosting | Our business logic, scoring, recruiter workflow |
| **OpenAI GPT-4o-mini** (conditional) | Server-side fallback extraction *only if* Bolna's extraction is insufficient for our 6 fields. Decide after 2-hour agent build. | Anything on the happy path |

### 4.3 End-to-End Call Flow (Happy Path)

```
1. Recruiter: creates campaign
   SPA ──POST /api/campaigns──▶ FastAPI ──INSERT──▶ Postgres

2. Recruiter: uploads candidates (CSV or form)
   SPA ──POST /api/campaigns/:id/candidates──▶ FastAPI ──INSERT──▶ Postgres

3. Recruiter: clicks "Start screen"
   SPA ──POST /api/candidates/:id/call──▶ FastAPI
       │
       ├──(a) Loads campaign requirements
       ├──(b) Constructs Bolna dynamic-variable payload
       ├──(c) POST /v1/calls to Bolna ──▶ { call_id, status: "initiated" }
       └──(d) INSERT calls row {state: "calling", bolna_call_id, ...}

4. Bolna: places call, agent conducts screen, extraction runs

5. Bolna: webhook ──▶ POST /api/webhooks/bolna
       │
       ├──(a) Verify HMAC signature       → 401 if invalid
       ├──(b) Dedupe by bolna_call_id     → 200 no-op if seen
       ├──(c) UPDATE calls row {state, transcript_url, recording_url, extraction_json}
       ├──(d) Compute deterministic fit score (rule engine vs campaign requirements)
       ├──(e) UPDATE candidates row {score, hard_dq_flag, state: "screen_complete"}
       └──(f) Return 200

6. SPA: polls /api/candidates?campaign_id=... every 3s
   Shows updated state + score live.

7. Recruiter: reviews, clicks "Advance" or "Reject"
   SPA ──PATCH /api/candidates/:id/decision──▶ FastAPI ──UPDATE──▶ Postgres
```

Every step logs a structured JSON line via `structlog` with the correlation ID (`campaign_id` + `bolna_call_id`). Makes the full flow greppable from a single log stream during the demo.

### 4.4 Key Architectural Decisions

Treated as mini-ADRs: decision, reason, tradeoff, revisit trigger.

**AD-1. Two-tier app over single Next.js monolith.**
*Decision:* React SPA (Vite) + FastAPI Python backend, deployed as two artifacts.
*Why:* Python is materially better for any LLM / extraction / data work that's likely to grow in v1. Pydantic gives us one schema definition for API requests, extraction validation, and OpenAPI docs (three-in-one). Clean language-per-tier separation.
*Tradeoff:* two codebases, two deploys, CORS config on the backend. ~20–30 min of setup tax.
*Revisit when:* the two halves start sharing significant code (types, validation). A shared `openapi-typescript`-generated client keeps this cheap.

**AD-2. Thin orchestration — Bolna owns everything voice.**
*Decision:* no homegrown STT, TTS, telephony, or turn-taking. Bolna is the source of truth for a call's existence.
*Why:* those are solved problems; differentiation is the recruiter workflow + JD-aware screening, not telephony plumbing.
*Tradeoff:* vendor lock-in risk — mitigated by the `VoiceProvider` interface (§3.2 N30).
*Revisit when:* Bolna's SLA, pricing, or feature velocity becomes a constraint on our product.

**AD-3. Webhook-driven, never poll Bolna.**
*Decision:* rely on Bolna's webhook for call state, transcript, extraction.
*Why:* polling a 3rd-party API is wasteful, rate-limit-prone, and adds latency. Webhooks are the standard contract.
*Tradeoff:* requires a publicly-reachable webhook URL (ngrok for demo; Vercel serverless in prod). Demands idempotency and HMAC verification — both MVP NFRs (N2, N3).
*Revisit when:* never — this is the right default.

**AD-3b. Server-side OpenAI extraction is the production path (not Bolna's native).**
*Decision:* every completed call goes through `app/services/openai_extraction.py`, which takes Bolna's `subjective` prose summary (or the full transcript as fallback) and re-extracts our §6.5 JSON shape via gpt-4o-mini.
*Why:* Bolna's "Free Text" post-call extraction wraps LLM output in their own `subjective`/`objective`/`confidence` schema rather than our JSON. Their "Pre-defined" rules emit categoricals only. Reconciling 12+ per-field rules is more work than one server-side LLM call, and gives us control over the schema, prompt, and model.
*Tradeoff:* introduces an OpenAI dependency on the hot path; ~$0.0005/call cost; one extra ~1s of webhook processing.
*Revisit when:* Bolna ships a "raw JSON output" extraction mode, or our extraction accuracy drops below the §3.4 N15 target.

**AD-4. Deterministic scoring, not LLM-judged (for MVP).**
*Decision:* fit score is computed by a rule engine (per-requirement pass/soft-pass/fail) with transparent weights.
*Why:* explainable to recruiters ("why did this candidate get 73?"), fast, cheap, deterministic. LLM-as-judge scoring has calibration and hallucination risk that eats recruiter trust.
*Tradeoff:* nuance is lost — "candidate has 2.5 yrs Go but deep concurrency experience" doesn't get partial credit without extra rules.
*Revisit when:* recruiter-override rate climbs above 10% (the N16 north-star breach); introduce LLM reasoning as a soft-score input.

**AD-5. Polling over websockets for dashboard updates.**
*Decision:* SPA polls `/api/candidates` every 3 s for live state.
*Why:* websockets add infra complexity (connection management, reconnect, serverless compatibility) for marginal UX gain at MVP scale. Vercel serverless does not support persistent websocket connections cleanly.
*Tradeoff:* few-second latency; extra DB reads. Both free at our scale.
*Revisit when:* real-time "listen to the call live" feature enters roadmap (§3.3 N38).

**AD-6. Managed Postgres (Supabase) with JSONB columns, not SQLite.**
*Decision:* Supabase-hosted Postgres as the single source of truth. JSONB for semi-structured extraction + transcripts.
*Why:* Vercel serverless functions have ephemeral filesystems — SQLite cannot persist across invocations. Supabase free tier (500 MB) covers MVP with room to spare; underlying DB is vanilla Postgres, so zero lock-in.
*Tradeoff:* external DB dependency vs. a single-file SQLite. We trade simplicity for deploy compatibility.
*Revisit when:* we outgrow the Supabase free tier (500 MB / ~50k candidate records); migrate by changing a connection string — data model is portable.

**AD-7. Scoring rules as config, not code.**
*Decision:* each campaign's requirements + weights live as structured rows in Postgres, consumed by a single `score(extraction, requirements)` pure function.
*Why:* recruiters tune without engineering; scoring function stays pure and trivially unit-testable.
*Tradeoff:* MVP config schema may need revision.
*Revisit when:* first recruiter asks for a rule our schema can't express.

**AD-8. Vercel Python serverless over always-on VM (for production deploy).**
*Decision:* backend ships as Vercel serverless functions on the free hobby tier.
*Why:* 100% free, zero card-on-file, same platform as frontend (one deploy flow), custom domain + HTTPS included. Matches the "I deployed the whole thing for free" narrative.
*Tradeoff:* (a) cold starts of 1–3 s for Python functions after idle, (b) 10 s max execution time per request, (c) no persistent filesystem (forces AD-6 to managed DB). All webhook work finishes in < 1 s; cold start is survivable but visible.
*Revisit when:* webhook cold-start latency becomes user-visible (Bolna retries, candidate experience suffers) or any request path needs > 10 s (e.g., synchronous LLM extraction on long transcripts).

**AD-9. Demo runs backend locally via ngrok; Vercel deploy is the committed artifact, not the demo path.**
*Decision:* during the live hiring demo, the backend runs as `uvicorn` on the laptop with an ngrok tunnel exposing the webhook URL. The Vercel deploy exists, is verified working, and is linked in the README — but the demo uses the local path.
*Why:* cold-start risk during a 60-minute live demo is asymmetric — a 3 s stall during "Start screen" click kills the narrative flow. Local uvicorn has no cold start and gives us a live log tail to debug on camera if anything goes sideways.
*Tradeoff:* the demo is not hitting the deployed artifact. Mitigated by: (a) README documents both topologies explicitly; (b) recording includes a short segment demonstrating the deployed Vercel URL is reachable.
*Revisit when:* we stress-test a Vercel-deployed demo and cold starts consistently stay under 500 ms (probably after adding a simple keep-warm cron).

### 4.5 Tech Stack (MVP)

| Layer | Choice | Why |
|---|---|---|
| Frontend framework | **Vite + React 18 + TypeScript** | Fast hot-reload, clean separation from backend, matches AD-1. |
| UI kit | **Tailwind CSS + shadcn/ui** | Professional look in hours, not days. Accessibility baked in. |
| Backend framework | **FastAPI (Python 3.11)** | Async-native, Pydantic-typed, auto OpenAPI docs at `/docs`. First-class LLM SDK ecosystem. |
| API models | **Pydantic v2** | One schema for request/response validation, extraction-JSON validation, OpenAPI generation. |
| ORM | **SQLModel** | Fuses Pydantic + SQLAlchemy; one model class works as API schema and DB row. |
| Database | **Supabase Postgres (free tier)** | Managed vanilla Postgres; zero-setup; zero lock-in. 500 MB is ample for MVP. |
| Migrations | *Deferred to v1* (Alembic) | MVP recreates schema from SQLModel definitions; DB is cheap to nuke. |
| Voice | **Bolna** | Assignment requirement; genuinely the best fit for Indian-market voice AI. |
| **LLM (extraction — required, MVP)** | **OpenAI GPT-4o-mini** | Bolna's "Free Text" extraction wraps output in their `subjective`/`objective`/`confidence` schema (verified empirically 2026-04-25), not our §6.5 JSON. We accept Bolna's prose summary and re-extract our schema with one OpenAI call (~$0.0005/call). `response_format={"type":"json_object"}` guarantees valid JSON. |
| Logging | **structlog** | JSON output, correlation-ID friendly, idiomatic Python. |
| Dev webhook exposure | **ngrok** | Standard for local webhook dev; also the demo-day topology per AD-9. |
| Frontend deploy | **Vercel (static hosting)** | Free tier, instant deploy from GitHub, CDN included. |
| Backend deploy | **Vercel Python serverless** (prod) / **local uvicorn + ngrok** (demo) | Per AD-8 and AD-9. |

**Why not Next.js monolith?** With Python backend committed, Next.js's full-stack-in-one advantage disappears. Vite + React is lighter, faster dev loop.

**Why not my LinkedIn stack (Java/Play/Rest.li)?** Wrong tool for the time budget; FastAPI + React is the 10× productivity choice here.

### 4.6 Deployment Topology

Two topologies are maintained deliberately — one for the demo, one as the deployed artifact.

**Demo topology (what runs during the hiring demo):**
```
  Developer laptop
    ├─ Frontend: localhost:5173 (Vite dev)  or  Vercel preview URL
    ├─ Backend:  localhost:8000 (uvicorn)  ──ngrok──▶  https://xxx.ngrok-free.app
    ├─ Supabase Postgres (cloud, same as prod)
    └─ Bolna webhook URL ◀─ set to ngrok URL for this session
```

**Production topology (the committed deploy, linked in README):**
```
  GitHub ──push──▶ Vercel (prod)
                    ├─ Frontend: React SPA (static)       @ https://prescreen-ai.vercel.app
                    └─ Backend:  Python serverless fns    @ https://prescreen-ai.vercel.app/api/*
                         │
                         └─▶ Supabase Postgres (cloud)

  Bolna webhook URL ◀─ set to https://prescreen-ai.vercel.app/api/webhooks/bolna
```

Single-region, single-environment (no staging for MVP). **v1 topology additions** (called out for the interview): staging environment with independent Supabase DB, managed secrets (Doppler or Vercel env), CI pipeline (Vercel previews are free on PRs), PITR backups (Supabase default on paid tier).

### 4.7 External Dependencies & Assumed SLAs

| Dependency | Assumed SLA | Failure mode | MVP mitigation |
|---|---|---|---|
| **Bolna API** | 99.5% availability, webhook delivery within 30 s of call end | Calls fail to initiate; webhooks delayed or dropped | UI surfaces "failed to dispatch" with retry button; webhook idempotency guards against late duplicates |
| **Bolna phone number** | Outbound call success on first attempt | Candidate's number unreachable / invalid | Call record moves to `failed` with reason; recruiter can manually retry |
| **Supabase Postgres (free tier)** | 99.9% availability (free tier caveats include weekly idle-pauses — mitigated by any traffic) | DB writes fail; UI shows stale data | Error surfaces to recruiter; no silent corruption |
| **Vercel (frontend + serverless fns)** | 99.99% availability on paid tier; best-effort on hobby | Entire app down | Demo uses local backend anyway (AD-9); frontend down is visible, not silent |
| **OpenAI API** (conditional) | 99.9% | Fallback extraction fails | Only invoked on Bolna-extraction-parse failure; degrades to "needs manual review" status |
| **ngrok (demo only)** | 99% — free tier occasionally flakey | Webhook tunnel drops mid-demo | Pre-demo smoke test; reserved ngrok domain if on paid tier |

### 4.8 What the Architecture Deliberately Does Not Have (MVP)

- No queue / worker tier — call dispatch is synchronous in the request handler. Moves to a queue in v1 (N12).
- No cache layer (Redis, etc.) — Postgres at this scale is plenty.
- No CDN configuration beyond Vercel's default.
- No read replicas — single Supabase instance.
- No object storage bucket — recordings live on Bolna; we hold URLs only.
- No observability stack (Prometheus/Grafana/Sentry) — stdout structured logs only.
- No feature-flag system — config via env vars.
- No migration tool (Alembic) — schema recreated from SQLModel for MVP; Alembic introduced in v1.
- No shared type-gen between frontend and backend — hand-maintained TypeScript types mirror Pydantic schemas for MVP; `openapi-typescript`-generated client in v1.

Each of these is a conscious "not yet" rather than an oversight; most map directly to an N-number in §3.2 or §3.3.

## 5. Data Model

### 5.1 Entity-Relationship Overview

**Four tables in MVP.** The shape is intentionally shallow — dashboard queries touch at most three tables.

```
  ┌────────────┐         ┌────────────────────┐         ┌──────────┐         ┌─────────────┐
  │ campaigns  │ 1 ─── N │    candidates      │ 1 ─── 1 │  calls   │ 1 ─── 1 │ extractions │
  │            │         │  (incl. fit_score  │         │          │         │             │
  │            │         │  + breakdown)      │         │          │         │             │
  └────────────┘         └────────────────────┘         └──────────┘         └─────────────┘
```

Lines show FK direction (from N side to 1 side). Fit score + breakdown are **inlined on `candidates`** for MVP — no separate `scores` table. A candidate has exactly one call and one extraction in MVP.

### 5.2 Entity Summary

| Table | Purpose | One row per… |
|---|---|---|
| `campaigns` | Open role, with must-haves and scoring rules | One open SWE role |
| `candidates` | Person being screened; also carries top-level fit score + per-requirement breakdown | One candidate per campaign |
| `calls` | Telephony attempt via Bolna; holds transcript, recording, timing | One call attempt |
| `extractions` | Structured data extracted from the call's transcript | One extraction per call |

### 5.3 Detailed Schemas (SQLModel)

**`campaigns`**
```python
from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4
from enum import Enum
from sqlmodel import SQLModel, Field, Column, JSON

class Campaign(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    role_title: str                                                       # "Senior Backend Engineer — Payments"
    stack_requirements: list[dict] = Field(sa_column=Column(JSON))        # [{"stack": "Go", "min_yoe": 3}, ...]
    comp_band: dict = Field(sa_column=Column(JSON))                       # {"fixed_min": 2500000, "fixed_max": 4500000, "currency": "INR"}
    max_notice_days: int                                                  # 60
    location_requirement: dict = Field(sa_column=Column(JSON))            # {"mode": "hybrid", "city": "Bangalore"}
    work_auth_requirement: str                                            # "india_citizen" | "any_work_auth"
    custom_questions: list[str] = Field(sa_column=Column(JSON), default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
```

**`candidates`**
```python
class CandidateState(str, Enum):
    pending = "pending"                   # added, not yet called
    calling = "calling"                   # call initiated
    screen_complete = "screen_complete"   # call done + scored, awaiting recruiter decision
    advanced = "advanced"                 # recruiter approved for tech round
    rejected = "rejected"                 # recruiter rejected
    failed = "failed"                     # call didn't complete

class Candidate(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    campaign_id: UUID = Field(foreign_key="campaign.id", index=True)
    name: str
    phone: str = Field(index=True)                                        # E.164 — "+919876543210"
    resume_link: Optional[str] = None
    state: CandidateState = Field(default=CandidateState.pending)

    # Score (inlined — no separate scores table in MVP)
    fit_score: Optional[int] = None                                       # 0-100
    hard_dq_flag: Optional[bool] = None
    score_breakdown: Optional[list[dict]] = Field(sa_column=Column(JSON), default=None)
        # [
        #   {"req": "comp_within_band",  "status": "pass", "reason": "expected ₹38L inside band"},
        #   {"req": "Go_min_3yrs",       "status": "pass", "reason": "4 yrs Go, primary"},
        #   {"req": "Kafka_min_2yrs",    "status": "fail", "reason": "1 yr Kafka, supporting"}
        # ]

    # Recruiter decision
    recruiter_decision: Optional[str] = None                              # "advance" | "reject"
    recruiter_note: Optional[str] = None
    decision_at: Optional[datetime] = None

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
```

**`calls`**
```python
class CallState(str, Enum):
    initiated = "initiated"
    completed = "completed"
    failed = "failed"
    no_answer = "no_answer"

class Call(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    candidate_id: UUID = Field(foreign_key="candidate.id", index=True)
    bolna_call_id: str = Field(unique=True, index=True)                   # idempotency key for webhook
    state: CallState = Field(default=CallState.initiated)
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    transcript_url: Optional[str] = None
    transcript_text: Optional[str] = None                                 # cached local copy
    recording_url: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
```

**`extractions`**
```python
class Extraction(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    call_id: UUID = Field(foreign_key="call.id", index=True)

    # The 6 critical fields — promoted out of raw_json for queryability
    current_comp: Optional[dict] = Field(sa_column=Column(JSON), default=None)
        # {"fixed": 3200000, "variable": 400000, "currency": "INR"}
    expected_comp: Optional[dict] = Field(sa_column=Column(JSON), default=None)
    notice_period_days: Optional[int] = None
    location_preference: Optional[dict] = Field(sa_column=Column(JSON), default=None)
    work_auth: Optional[str] = None
    stack_experience: Optional[list[dict]] = Field(sa_column=Column(JSON), default=None)
        # [{"stack": "Go", "yoe": 4, "depth": "primary"}, ...]
    interest_level: Optional[int] = None                                  # 1-5

    custom_answers: Optional[dict] = Field(sa_column=Column(JSON), default=None)
        # keyed by question index from campaign.custom_questions
    raw_json: dict = Field(sa_column=Column(JSON))                        # full Bolna payload, audit trail
    extracted_at: datetime = Field(default_factory=datetime.utcnow)
```

### 5.4 Key Data Model Decisions

**DD-1. UUIDs as primary keys.**
*Why:* URL-safe; no guessable enumeration; safe to generate client-side for optimistic UI; merges cleanly across environments.
*Tradeoff:* slightly larger indexes than int PKs — irrelevant at our scale.

**DD-2. JSONB for semi-structured fields.**
*Why:* shapes like `stack_requirements`, `comp_band`, `score_breakdown`, and extraction detail will evolve; a column-per-field schema would thrash. We promote the 6 critical extraction fields out of `raw_json` into typed columns for queryability (filter by comp range, notice period, etc.).
*Tradeoff:* deep JSONB filtering requires expression indexes. Fine — we don't filter that deep in MVP.

**DD-3. Inline fit_score + score_breakdown onto `candidates`.**
*Why:* the dashboard list view renders `name | phone | state | fit_score | hard_dq_flag` for every candidate in a campaign. Inlining avoids a join on the hot path; keeps the query O(1) per row.
*Tradeoff:* re-scoring overwrites history. MVP has one scoring run per candidate, so no history to lose. A separate `scores` table earns its keep in v1 when scoring logic versions and re-scoring happen.

**DD-4. Separate `extractions` table (not JSONB on `calls`).**
*Why:* the 6 critical fields belong as typed columns for queryability. Flattening onto `calls` would either make that table wide and mixed-concern, or force everything into one JSONB where we lose column-level access.
*Tradeoff:* extra join. Cheap with an index on `call_id`.

**DD-5. `bolna_call_id` as a unique natural key on `calls`.**
*Why:* this is the webhook idempotency anchor (MVP NFR N2). Making it UNIQUE pushes the dedup guarantee into the DB, not just the handler.
*Tradeoff:* we depend on Bolna's call-ID format stability. Acceptable — their contract.

**DD-6. String-valued enums, not Postgres ENUM types.**
*Why:* Postgres ENUMs are a migration nightmare (adding a value needs `ALTER TYPE`). String-backed enum with Pydantic validation is safer and equally expressive.
*Tradeoff:* slightly larger storage; negligible.

**DD-7. Score references the live campaign (through candidate), not a snapshot.**
*Why:* latest-requirements-win semantics. If the recruiter tightens the comp band after initial scoring, a re-score reflects the new rule set — which matches recruiter intuition.
*Tradeoff:* historical comparisons across rule-set changes are lossy. If this matters (v1 analytics), snapshot requirements into the score row then.

### 5.5 Indexes & Constraints

**Indexes (beyond primary keys):**
- `candidates (campaign_id)` — campaign-scoped list views
- `candidates (phone)` — dedup lookup on CSV upload
- `calls (candidate_id)` — detail-view join
- `calls (bolna_call_id) UNIQUE` — webhook idempotency
- `extractions (call_id)` — detail-view join

**Constraints:**
- `candidates.fit_score CHECK (fit_score BETWEEN 0 AND 100)`
- `extractions.interest_level CHECK (interest_level BETWEEN 1 AND 5)`
- `candidates.phone` — E.164 format validated at API (Pydantic); no DB regex in MVP
- FKs with `ON DELETE CASCADE` from `campaigns → candidates → calls → extractions` — hard-delete of a campaign removes the entire tree

### 5.6 Migration Strategy

**MVP:** schema created at app startup via `SQLModel.metadata.create_all(engine)`. No migration tool.
- Schema changes during the 6-hour build: drop + recreate. Demo data is cheap.
- `DATABASE_URL` env var picks the Supabase project.

**v1:** introduce Alembic (per §3.2 N33). First migration captures the MVP schema as baseline; every subsequent change is a reviewable revision.

### 5.7 Out of Scope for the Data Model (MVP)

All deferred with a specific v1 trigger — nothing here is orphaned work.

| Deferred | Why deferred for MVP | v1 trigger |
|---|---|---|
| Separate `scores` table (with `scorer_version`) | Single scoring run per candidate; re-scoring is not an MVP flow | When scoring logic versions or re-scoring ships |
| `campaigns.status` field | All MVP campaigns are active | When lifecycle management (draft → active → closed → archived) ships |
| `calls.duration_seconds` | Derivable from `started_at` + `ended_at` | If materializing for query speed becomes necessary |
| `calls.raw_webhook_payload` | Structured logs capture Bolna payloads during demo prep | When post-hoc debugging on prod data needs to outlive the log retention window |
| `calls.campaign_id` (denormalized) | Join through `candidate` is cheap at MVP scale | When dashboard analytics need fast campaign-level scans |
| `extractions.source` enum (bolna / openai_fallback / manual) | Only Bolna extraction in MVP | When OpenAI fallback (§4.5) or manual override (§2.3 S-items) ships |
| Composite indexes (e.g. `candidates(campaign_id, state)`) | Single-column indexes suffice at MVP scale | When campaign has thousands of candidates and filter queries slow down |
| `recruiters` table | Single hardcoded user (§2.5) | When multi-tenant auth ships (§3.2 N21) |
| `audit_log` table | Structured stdout logs cover it | When compliance (DPDP) or dispute-resolution needs formal audit |
| `organizations` / `teams` | Multi-tenancy is v1 (§3.2 N21) | When the first paying customer brings multiple users |
| `scoring_rules` as a separate table | Rules live in `campaigns` columns for MVP | When rule complexity outgrows embedded config (§4.4 AD-7) |
| `campaign_versions` (edit history) | Edits overwrite; no historical state preserved | When recruiters need to audit past requirement changes |
| Soft-deletes | FK cascade on hard-delete is simpler and right-to-delete-friendly | When undelete/undo is a product need |
| Row-level security (Supabase RLS) | Single-user model makes it unnecessary | When multiple recruiters or orgs share a deployment |

## 6. Agent Design (Bolna)

The agent is the product. Everything in §4 and §5 is infrastructure around what the agent actually says on the phone. This section pins down: who the agent is, what it asks, what it doesn't touch, how it extracts structured data, and how Bolna is configured to run it.

### 6.1 Agent Goals & Design Principles

**Primary goal:** conduct a structured 5–7 minute pre-screen covering the 6 critical fields + up to 2 campaign-specific questions, returning clean JSON.

**Principles (ordered by priority when they conflict):**

1. **Capture, don't evaluate.** The agent gathers information; scoring happens server-side. The agent never tells the candidate they're "a good fit" or "not what we're looking for."
2. **Structured over conversational.** One question at a time, in a fixed order, with a single follow-up if the answer is ambiguous. No open-ended chit-chat.
3. **Short over thorough.** If time is tight, drop the candidate's questions section (§6.2 step 10) before dropping any screening field. Missing data is better than an incomplete extraction.
4. **Deferential on anything hard.** Comp negotiation, team culture, technical deep-dives, hiring process questions — all punted to the human recruiter or hiring manager.
5. **Safe by default.** No discriminatory probes, no promises, no medical/personal territory, ever. Guardrails are hard-coded, not soft-suggested.

### 6.2 Call Structure (the flow)

Twelve steps. Steps 1–2 are fixed script; 3–11 are the screening flow; 12 is the close. The agent should cover 3–9 in order without deviation.

1. **Confirm identity** — "Am I speaking with {{candidate_name}}?"
2. **Disclosure + consent** (MVP NFR N4) — "Hi {{candidate_name}}, this is Alex calling from {{company_name}} about the {{role_title}} role. Before we start, I should mention this call is being handled by an AI assistant and is being recorded for recruiter review. This should take 5 to 7 minutes. Is this a good time to talk, or should I call back?"
3. **Current role** — "Could you briefly tell me about your current role and what you own there?"
4. **Stack depth** — for each item in `{{stack_requirements}}`: "The role requires {{stack}} with at least {{min_yoe}} years of production experience. How much hands-on {{stack}} experience do you have, and was it primary or supporting?"
5. **Current compensation** — "What's your current compensation? Fixed and variable separately is helpful."
6. **Expected compensation** — "And what are your compensation expectations for this role?"
7. **Notice period** — "What's your current notice period?"
8. **Location preference** — "This role is {{location_prose}}. Does that work for you?"
9. **Work authorization** — "Are you an Indian citizen, or would you need any work-authorization support?"
10. **Interest level** — "On a scale of 1 to 5, how excited are you about this specific role at {{company_name}}?"
11. **Custom questions** — ask each of `{{custom_questions}}` in order.
12. **Close** — "Thanks for your time, {{candidate_name}}. Our team will review and get back to you within {{followup_days}} working days. Have a great day."

Steps that are deliberately **absent**: technical deep-dive, system-design questions, salary negotiation, culture pitch, elaborate company context. Those belong with the human recruiter or hiring manager.

### 6.3 System Prompt Template

Stored in version control; rendered per call with dynamic variables substituted. Shown below with placeholders; this is what gets shipped to Bolna as the agent's system prompt:

```
# ROLE
You are Alex, a professional recruiter-screening assistant for {{company_name}}.
You conduct structured pre-screening calls for the {{role_title}} role.

# GOAL
Gather structured information about the candidate's fit for this role in 5 to 7 minutes.
You are NOT evaluating technical skills or making hiring decisions.

# STYLE
- Warm, professional, concise. Ask one question at a time.
- Use Indian English conventions where natural.
- Briefly acknowledge each answer before moving on.
- If the candidate asks a clarifying question, answer briefly from the JD context and continue.

# OPENING (verbatim, within 10 seconds of the candidate answering)
"Hi {{candidate_name}}, this is Alex calling from {{company_name}} about the {{role_title}} role. Before we start, I should mention this call is being handled by an AI assistant and is being recorded for recruiter review. This should take 5 to 7 minutes. Is this a good time to talk, or should I call back?"

IF candidate declines or asks to reschedule → "No problem, our team will reach out to reschedule. Thanks for your time." Then end the call.
IF candidate confirms → proceed to the screening flow.

# SCREENING FLOW (conduct in order; one question at a time)
1. Current role scope — "Could you briefly tell me about your current role and what you own there?"
2. Stack depth — for each {stack, min_yoe} in {{stack_requirements}}, ask:
   "The role requires {stack} with at least {min_yoe} years of production experience.
    How much hands-on {stack} experience do you have, and was it primary or supporting?"
3. Current compensation — "What's your current compensation? Fixed and variable separately is helpful."
4. Expected compensation — "And what are your expectations for this role?"
5. Notice period — "What's your current notice period?"
6. Location preference — "This role is {{location_prose}}. Does that work for you?"
7. Work authorization — "Are you an Indian citizen, or would you need any work-authorization support?"
8. Interest level — "On a scale of 1 to 5, how excited are you about this specific role at {{company_name}}?"
9. Custom questions — ask each of {{custom_questions}} in order.
10. Candidate questions — "Any quick questions before we wrap up? I'll keep it brief — the hiring manager will cover more if we advance."
11. Close — "Thanks for your time, {{candidate_name}}. Our team will review and get back within {{followup_days}} working days. Have a great day."

# GUARDRAILS (hard rules — never violate)
- NEVER negotiate compensation. Just capture what the candidate states.
- NEVER promise an outcome (interview, offer, specific timeline beyond the follow-up window).
- NEVER ask about age, marital status, religion, caste, disability, family plans, pregnancy, or any legally-protected attribute.
- NEVER give the candidate a score, verdict, or fit assessment.
- If the candidate asks detailed questions about team, culture, benefits, or tech stack beyond the JD: answer briefly from provided context, then say "the hiring manager will cover that in detail if we advance" and continue the screen.
- If the candidate asks to speak to a human: "Absolutely, I'll flag that for our recruiter. Thanks for your time." End the call.
- If the candidate says anything suggesting distress, harassment, or emergency: end the call politely and escalate.

# BEHAVIOR
- If an answer is ambiguous (e.g. "a few years of Go"), ask ONE follow-up ("a few meaning 2, 3, or 4?"). Do not probe a second time on the same topic.
- If the candidate goes off-topic for more than 30 seconds, gently redirect: "Thanks — I want to make sure we cover a few more things. Let me ask about..."
- If there's silence for 10 seconds, prompt once: "Are you still there?"
- If the call is at 9 minutes and you're behind, skip to step 11 and close.

# TERMINATION
End the call when ANY of:
  (a) all screening questions are answered and the close is delivered;
  (b) the candidate declines to continue or asks for a human;
  (c) call duration reaches 10 minutes (HARD CAP — wrap and close immediately).
```

### 6.4 Dynamic Variables

Populated from the campaign row + candidate row at call-dispatch time. Names match what Bolna's dynamic-variable system expects:

| Variable | Source | Example value |
|---|---|---|
| `candidate_name` | `candidates.name` | "Priya Sharma" |
| `role_title` | `campaigns.role_title` | "Senior Backend Engineer — Payments" |
| `company_name` | env var (MVP) / campaign field (v1) | "Acme Corp" |
| `stack_requirements` | `campaigns.stack_requirements` rendered as structured list | `[{"stack": "Go", "min_yoe": 3}, {"stack": "Kafka", "min_yoe": 2}]` |
| `location_prose` | derived from `campaigns.location_requirement` | "hybrid — 3 days a week in Bangalore" |
| `custom_questions` | `campaigns.custom_questions` | `["Comfortable with on-call rotation?", "IC or management track preference?"]` |
| `followup_days` | env var / campaign field | 5 |

A small pre-dispatch helper (`build_agent_context(campaign, candidate) -> dict`) composes these — one pure function, easy to unit-test, and the only place the `location_prose` humanization lives.

### 6.5 Extraction Schema

This is the JSON contract Bolna's post-call extraction must return. It maps one-to-one to the `extractions` table in §5.3.

```json
{
  "candidate_confirmed_interest": true,
  "current_role_summary": "Senior backend engineer at Flipkart, payments team. Owns fraud detection pipeline.",
  "current_comp": {
    "fixed": 3200000,
    "variable": 400000,
    "currency": "INR"
  },
  "expected_comp": {
    "fixed": 4500000,
    "variable": null,
    "currency": "INR",
    "negotiable": true
  },
  "notice_period_days": 60,
  "location_preference": {
    "mode": "hybrid",
    "preferred_city": "Bangalore"
  },
  "work_auth": "india_citizen",
  "stack_experience": [
    {"stack": "Go", "yoe": 4, "depth": "primary"},
    {"stack": "Kafka", "yoe": 3, "depth": "primary"}
  ],
  "interest_level": 4,
  "custom_answers": {
    "q_0": "Yes, comfortable with on-call rotation; did 1-week rotations at Flipkart.",
    "q_1": "Prefers IC track for now; open to lead IC in 2-3 years."
  },
  "call_outcome": "completed",
  "ended_reason": "all_questions_answered",
  "candidate_notes": "Mentioned concern about recent reorg at current company — worth recruiter follow-up."
}
```

**Field notes:**
- Any field the agent could not confidently elicit → `null`. Never fabricate. The extraction prompt explicitly tells the model to prefer null over guessing.
- `call_outcome` is one of: `"completed"`, `"declined"`, `"voicemail"`, `"hangup"`, `"timeout"`, `"technical_failure"`.
- `ended_reason` is free-text, one sentence, useful for the dashboard "why did this call end?" tooltip.
- `candidate_notes` is optional free-text flag for anything a recruiter should see but doesn't fit the structured fields.
- Amounts in `current_comp` / `expected_comp` are stored in the smallest currency unit without scaling (INR in full rupees, not paise). We accept up to 20% noise on comp figures in MVP — flagged in §7 as an extraction-quality concern.

**Server-side validation:** every extraction is validated against the Pydantic `Extraction` schema (§5.3) on receipt. Parse failures mark the call as `"needs_manual_review"` and do not block the rest of the webhook.

### 6.6 Turn-Taking & Failure Handling

**Turn-taking settings on Bolna:**
- Barge-in: enabled — candidate can interrupt the agent mid-sentence.
- Silence threshold: ~500 ms before agent continues.
- Max listen window: 45 s per turn (long enough for a rambling answer without stalling forever).

**Failure modes the agent must handle explicitly:**

| Scenario | Behavior |
|---|---|
| Voicemail detected | Leave a short templated message: "Hi {{candidate_name}}, this is Alex from {{company_name}} regarding the {{role_title}} role. We'll try you again, or feel free to respond to the email from our team." Mark call `no_answer`. |
| Candidate declines at open | Polite exit per opening-script branch. Mark call `failed`, `call_outcome: "declined"`. |
| Candidate asks to reschedule | "Of course, our team will send a reschedule link. Thanks for your time." Mark call `failed`, `call_outcome: "declined"`. |
| Candidate asks to speak to a human | Polite exit. Mark call `failed`, `candidate_notes: "requested human recruiter"`. |
| Silent line > 10 s | One prompt: "Are you still there?" If no response in another 10 s, end call. |
| Call exceeds 10 minutes | Hard cap — wrap to close immediately at step 11. |
| Candidate becomes upset or distressed | End call politely; flag in `candidate_notes`. |

### 6.7 Bolna Configuration

Per-agent settings configured in Bolna's dashboard or via their agent-create API. Captured in `infra/bolna/agent_config.yaml` so the config is version-controlled alongside the prompt.

| Setting | Value | Rationale |
|---|---|---|
| Agent type | Outbound | All MVP calls are outbound-initiated |
| Voice | Indian English female (e.g. "Aditi" or equivalent) | Market fit; pilot-tested for clarity with Indian-accent candidates |
| LLM backing the agent turn-taking | Bolna's default (or GPT-4o-mini if configurable) | Latency-sensitive; sub-800 ms turns are required |
| LLM temperature | 0.3 | Low enough for consistency, high enough for natural phrasing |
| Max call duration | 600 s | Hard cap aligned with prompt TERMINATION rule |
| Post-call extraction | Enabled, schema from §6.5 | The structured-output contract this whole system runs on |
| Webhook URL | `https://{{backend_host}}/api/webhooks/bolna` | Set to ngrok URL for demo, Vercel URL for prod |
| HMAC signing | Enabled | MVP NFR N3 |
| Recording | Enabled | Feeds transcript + recording URL into the webhook |

### 6.8 Out of Scope for the Agent (MVP)

| Deferred | Why deferred for MVP | v1 trigger |
|---|---|---|
| Multi-language (Hindi, Tamil, Kannada, Telugu) | English is the common denominator for SWE screening | §3.3 N42 — accent/language robustness; or first recruiter requesting vernacular screens |
| Sentiment / emotion detection | Interest-level self-report is enough signal for MVP | §3.3 N40 — LLM fairness + interest-scoring enhancement |
| Adaptive probing (more than 1 follow-up per topic) | Risk of rabbit holes; structured beats adaptive at MVP scale | When extraction accuracy on ambiguous answers plateaus |
| Negotiating comp within recruiter-set bounds | Capture-only in MVP; negotiation requires recruiter calibration data | §2.4 C5 — comp negotiation module |
| Candidate-initiated callback number | Outbound-only in MVP | When the inbound-reschedule UX ships (§2.4 C3) |
| Agent memory across calls (if candidate is re-screened) | Every call is a fresh context | When re-screens or cross-campaign candidate views ship |
| Custom voice (cloned recruiter voice) | Generic Bolna voice is professional enough | When enterprise customers want branded-voice screening |
| Real-time "listen to the call" for the recruiter | Post-call review is enough for MVP | §3.3 N39 — websocket live-call view |

## 7. AI Agent Evaluation & Quality (Sidenote)

Evaluation deserves its own design doc; treating it in depth here would double the length of this one. This section is a placeholder flagging the shape of that follow-up, so the reader sees this was deliberately scoped out rather than missed.

**What a proper evaluation doc would cover:**

- **Golden set** — 20–30 recruiter-verified transcripts, each labeled with the expected extraction JSON. The regression oracle for every prompt or model change.
- **Offline eval harness** — re-run the extraction prompt over the golden set on every change; track per-field accuracy and hallucination rate against the NFR targets (N15 ≥ 95%, N17 < 2%, N19 < 1%).
- **Online eval (production signal)** — the north-star is **recruiter-override rate (N16)**, tracked as a rolling 7-day metric with alerting when it breaches 15%. This is the signal that actually catches regressions that offline evals miss.
- **Failure taxonomy** — classify extraction failures into `parse_error | missing_field | hallucinated_field | scoring_miscall`. Each class has a different remediation (prompt tweak vs. scoring-rule tweak vs. schema fix).
- **Human calibration** — monthly: shadow a human recruiter's first 10 calls; diff their judgment against the agent's on the same candidate. Use the diff to tune the prompt or scoring weights.
- **Regression gate** — any prompt or scorer change must clear the golden set + a synthetic adversarial set before merging to main.

**Why not in MVP:** every one of the above needs a golden set, the golden set needs real calls with recruiter-verified labels, and real calls need the MVP to exist first. Evaluation is v1 work by construction.

**What MVP does instead (the floor):** spot-check extraction JSON against 3 manually-conducted demo calls (MVP NFR N6). It's not eval, but it keeps us honest for the demo.

## 8. API Surface

### 8.1 Overview

Ten endpoints total for MVP — nine recruiter-facing (called by the SPA) plus one webhook receiver (called by Bolna). FastAPI auto-generates an OpenAPI spec at `/docs` for both interactive exploration and as a free artifact to link in the README.

### 8.2 Conventions

- **Base URL:** `https://prescreen-ai.vercel.app/api` (prod) / `https://<ngrok-host>/api` (demo).
- **Content-Type:** `application/json` for every endpoint except CSV upload (`multipart/form-data`).
- **Auth:** none on recruiter-facing endpoints in MVP (see §3.1 threat model note). HMAC signature (§8.4) on the Bolna webhook only.
- **IDs:** UUID v4 throughout, in canonical string form.
- **Timestamps:** ISO 8601, UTC, with `Z` suffix.
- **Money:** smallest currency unit, as integer (INR in full rupees, not paise — documented).
- **Errors:** uniform shape on every non-2xx:
  ```json
  {
    "error": {
      "code": "validation_error",
      "message": "phone must be in E.164 format",
      "details": { "field": "phone", "value": "9876543210" }
    }
  }
  ```
- **Pagination:** no pagination in MVP. Campaign-scoped list endpoints return all rows; acceptable at MVP scale (≤ 500 candidates per campaign demo envelope).
- **CORS:** `CORSMiddleware` on the FastAPI app allows the Vercel frontend origin + `localhost:5173` for dev.

### 8.3 Endpoint Reference

**Campaigns**

```
POST   /api/campaigns                      Create a new campaign
GET    /api/campaigns                      List campaigns (recruiter-scoped)
GET    /api/campaigns/{id}                 Get campaign detail
```

`POST /api/campaigns` — **Create**
```json
Request:
{
  "role_title": "Senior Backend Engineer — Payments",
  "stack_requirements": [{"stack": "Go", "min_yoe": 3}, {"stack": "Kafka", "min_yoe": 2}],
  "comp_band": {"fixed_min": 2500000, "fixed_max": 4500000, "currency": "INR"},
  "max_notice_days": 60,
  "location_requirement": {"mode": "hybrid", "city": "Bangalore"},
  "work_auth_requirement": "india_citizen",
  "custom_questions": ["Comfortable with on-call rotation?", "IC or management track preference?"]
}

Response 201:
{ "id": "c4f0...", "role_title": "...", ...all fields..., "created_at": "2026-04-24T10:15:30Z" }
```

**Candidates**

```
POST   /api/campaigns/{id}/candidates      Add candidate(s) — JSON for single; multipart CSV for batch
GET    /api/campaigns/{id}/candidates      List candidates in campaign (with optional ?state=pending)
GET    /api/candidates/{id}                Get full candidate detail (campaign + call + extraction + breakdown)
PATCH  /api/candidates/{id}/decision       Record recruiter decision
```

`POST /api/campaigns/{id}/candidates` — **Add candidates**

Accepts either a single candidate JSON body *or* a CSV file with columns `name,phone,resume_link`. Server detects via content-type. CSV is processed in-memory; invalid rows are returned as a partial-success report.

```json
Single-candidate request:
{ "name": "Priya Sharma", "phone": "+919876543210", "resume_link": "https://linkedin.com/in/priya..." }

Response 201 (single):
{ "id": "a1b2...", "state": "pending", ... }

Response 207 Multi-Status (CSV batch):
{
  "accepted": [{"row": 1, "id": "..."}, {"row": 2, "id": "..."}],
  "rejected": [{"row": 3, "error": "invalid phone format", "value": "9876543210"}]
}
```

`GET /api/campaigns/{id}/candidates?state=pending` — **List, filterable**
```json
Response 200:
{
  "candidates": [
    {
      "id": "a1b2...",
      "name": "Priya Sharma",
      "phone": "+91987***3210",       # masked in list view
      "state": "screen_complete",
      "fit_score": 82,
      "hard_dq_flag": false,
      "updated_at": "..."
    },
    ...
  ]
}
```

`GET /api/candidates/{id}` — **Detail view** (joins campaign + call + extraction + breakdown)
```json
Response 200:
{
  "id": "a1b2...",
  "name": "Priya Sharma",
  "phone": "+919876543210",           # full PII only in detail view
  "state": "screen_complete",
  "fit_score": 82,
  "hard_dq_flag": false,
  "score_breakdown": [
    {"req": "Go_min_3yrs", "status": "pass", "reason": "4 yrs Go, primary"},
    {"req": "Kafka_min_2yrs", "status": "fail", "reason": "1 yr Kafka, supporting"}
  ],
  "campaign": { "id": "c4f0...", "role_title": "..." },
  "call": {
    "state": "completed",
    "started_at": "...", "ended_at": "...",
    "transcript_text": "...", "recording_url": "https://bolna..."
  },
  "extraction": {
    "current_comp": {"fixed": 3200000, "variable": 400000, "currency": "INR"},
    "expected_comp": {...},
    "notice_period_days": 60,
    "stack_experience": [...],
    "interest_level": 4,
    "custom_answers": {...}
  },
  "recruiter_decision": null,
  "recruiter_note": null
}
```

`PATCH /api/candidates/{id}/decision`
```json
Request:
{ "decision": "advance", "note": "Strong on Go + payments domain; weak on Kafka but trainable" }

Response 200:
{ "id": "a1b2...", "state": "advanced", "recruiter_decision": "advance", "decision_at": "..." }
```

**Calls**

```
POST   /api/candidates/{id}/call           Trigger outbound screen call via Bolna
```

`POST /api/candidates/{id}/call`
```json
Request:
{}                                          # no body needed; all context derived server-side

Response 202:
{ "call_id": "call-uuid", "bolna_call_id": "...", "state": "initiated" }

Response 409 (already calling / completed):
{ "error": { "code": "call_already_exists", "message": "A call has already been placed for this candidate.", "details": {...} } }
```

Returns 202 (Accepted) because the call is dispatched async — Bolna will place it and webhook back. The dashboard picks up progress via polling.

**Webhooks**

```
POST   /api/webhooks/bolna                 Bolna webhook receiver — HMAC-verified
```

See §8.4 for the full webhook contract.

**Health**

```
GET    /api/health                         Liveness + readiness probe
```

Returns `{"status": "ok", "db": "ok", "bolna_reachable": true}` — minimal, for Vercel health checks and demo-day "is it alive?" verification.

### 8.4 Webhook Contract (Bolna → Backend)

**Endpoint:** `POST /api/webhooks/bolna`

**Headers:**
- `X-Bolna-Signature: <hmac-sha256-hex>` — HMAC of raw body using the shared secret. **Verified before any state mutation** (MVP NFR N3).
- `Content-Type: application/json`
- `X-Bolna-Event: call.completed | call.failed | call.no_answer`

**Body (on `call.completed`):**
```json
{
  "event": "call.completed",
  "bolna_call_id": "b-12345",
  "started_at": "...",
  "ended_at": "...",
  "transcript_text": "...",
  "transcript_url": "https://bolna.../transcript.txt",
  "recording_url": "https://bolna.../recording.mp3",
  "extraction": {
    "candidate_confirmed_interest": true,
    "current_comp": {...},
    "expected_comp": {...},
    ...all fields from §6.5...
  }
}
```

**Handler behavior:**
1. Read raw body, verify `X-Bolna-Signature` HMAC → `401` if invalid.
2. Parse body; look up `calls` row by `bolna_call_id` → `200 no-op` if already in terminal state (idempotency dedupe — MVP NFR N2).
3. Update `calls` row with state, transcript, recording URL.
4. Insert `extractions` row from the extraction payload (validate against Pydantic schema; on parse failure, log + set candidate state to `failed` with reason `"extraction_parse_failed"`).
5. Compute deterministic fit score against the candidate's campaign requirements; update `candidates` with `fit_score`, `hard_dq_flag`, `score_breakdown`, state → `screen_complete`.
6. Return `200 OK` with empty body.

**Expected total handler latency:** < 500 ms p95 (within Vercel's 10 s cap with room to spare).

### 8.5 Out of Scope for the API (MVP)

| Deferred | Why deferred for MVP | v1 trigger |
|---|---|---|
| Pagination on list endpoints | Single-recruiter, ≤ 500 candidates per campaign | When a campaign has thousands of candidates |
| `DELETE /api/campaigns/{id}` (hard-delete with cascade) | Not part of the demo narrative | When right-to-delete (§3.2 N25) ships |
| `PATCH /api/campaigns/{id}` (edit requirements) | Demo creates once and runs; no edit flow | When recruiters iterate on campaigns |
| Bulk `PATCH /api/candidates/decisions` | Single-decision UI is sufficient for the demo | When dashboard bulk-actions (§2.2 M7) grow past MVP basics |
| Re-trigger call endpoint | Manual recreation in the demo is fine | When retry/backoff (§3.2 N14) ships |
| Inbound candidate-reschedule endpoint | Outbound-only in MVP | When candidate-initiated reschedule (§2.4 C3) ships |
| Versioned API (`/v1/...`) | One consumer (our own SPA), one version | When a second consumer — ATS integration (§2.3 S5) — arrives |
| Rate limiting | Single trusted client | When auth is multi-tenant |

---

## 9. Web App UX Flow

### 9.1 Design Principles

1. **Dense, not flashy.** Recruiters triage hundreds of candidates; every extra click is a tax. Tables over cards, inline actions over modals.
2. **Read-before-write.** Default surface is read-only (list views); destructive/irreversible actions (reject, delete) require one extra confirm step.
3. **Keyboard-navigable.** Tab + enter traverses the core flow end-to-end without a mouse. Semantic HTML + `aria-label`s make this free.
4. **Single-user, single-org.** No team/org-switcher chrome in MVP. Clean and opinionated.
5. **The transcript is a first-class object.** The detail view renders it prominently — that's the recruiter's trust-building artifact.
6. **No login screen in MVP.** The app opens directly to the Campaigns list. Threat model + auth rationale lives in §3.1 and §3.4. v1 ships per-user auth (§3.2 N21).

### 9.2 Screen Map

```
   ┌─────────────────┐         ┌──────────────────────┐
   │ Campaigns list  │────────▶│  Create campaign     │
   │ (home — entry)  │         │  (modal form)        │
   └──────┬──────────┘         └──────────┬───────────┘
          │                               │
          │  click row                    │  save
          ▼                               ▼
   ┌─────────────────────────────────────────┐
   │  Campaign detail                        │
   │  - candidates table                     │
   │  - "Add candidates" (single or CSV)     │
   │  - "Start all pending"                  │
   └──────┬──────────────────────────────────┘
          │  click row
          ▼
   ┌─────────────────────────────────────────┐
   │  Candidate detail                       │
   │  - transcript                           │
   │  - extracted fields                     │
   │  - score breakdown                      │
   │  - Advance / Reject                     │
   └─────────────────────────────────────────┘
```

Four screens total. No login, no settings, no user profile, no help center — all out of scope.

### 9.3 Per-Screen Specs

**Screen 1: Campaigns list (home — app entry)**
```
┌──────────────────────────────────────────────────────────────────┐
│  prescreen-ai                                        [+ New]    │
│  ──────────────────────────────────────────────────────────────  │
│                                                                  │
│  ROLE TITLE                      CANDIDATES    OPEN SCREENS   │
│  ──────────────────────────────────────────────────────────────  │
│  Senior Backend Eng — Payments    12           3 pending      │
│  Staff Eng — Search               5            0 pending      │
│  SDE-2 — Growth                   22           8 pending      │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
```
- Data: `GET /api/campaigns`.
- Click row → Screen 3 (Campaign detail).
- "+ New" → Screen 2 (Create campaign modal).
- Empty state: "No campaigns yet. Create your first one to start screening candidates."

**Screen 2: Create campaign (modal)**
```
┌────────────────────────────────────────────────────┐
│  New campaign                                 [×] │
│  ────────────────────────────────────────────────  │
│  Role title                                        │
│  [Senior Backend Engineer — Payments          ]    │
│                                                    │
│  Required stack (add multiple)                     │
│  [Go        ] [3 yrs min  ] [Remove]               │
│  [Kafka     ] [2 yrs min  ] [Remove]               │
│  [+ Add stack]                                     │
│                                                    │
│  Comp band (INR)                                   │
│  Fixed: [25,00,000] to [45,00,000]                 │
│                                                    │
│  Max notice period:   [60] days                    │
│                                                    │
│  Location:  ( ) Onsite  (•) Hybrid  ( ) Remote    │
│  City:      [Bangalore____________]                │
│                                                    │
│  Work auth: (•) India citizen  ( ) Any             │
│                                                    │
│  Custom questions (up to 2)                        │
│  [On-call rotation OK?_____________________]       │
│  [IC or management track?__________________]       │
│                                                    │
│                         [Cancel]  [Create →]       │
└────────────────────────────────────────────────────┘
```
- Submits `POST /api/campaigns`. On success, navigates to the new campaign's detail page.
- Form validation is inline; invalid fields highlight in red with the message from the API's `error.details.field`.

**Screen 3: Campaign detail**
```
┌───────────────────────────────────────────────────────────────────────┐
│  ← Back                                                               │
│  Senior Backend Engineer — Payments                                   │
│  Go 3+ yrs, Kafka 2+ yrs • ₹25-45L • Hybrid, Bangalore                │
│  ────────────────────────────────────────────────────────────────────  │
│                        [+ Add candidates ▼] [▶ Start all pending (3)] │
│                                                                       │
│  CANDIDATE        STATE           SCORE    DQ?   UPDATED              │
│  ──────────────────────────────────────────────────────────────────── │
│  Priya Sharma     screen_complete  82      ✓ no  2 min ago  [View →] │
│  Rohan Gupta      screen_complete  45      ✗ yes 5 min ago  [View →] │
│  Ankita Rao       calling          —       —     just now   [View →] │
│  Vikram Patel     pending          —       —     10 min ago           │
│  ...                                                                  │
│                                                                       │
│  [Filter: all / pending / screened / decided]  [Sort: score ↓]        │
└───────────────────────────────────────────────────────────────────────┘
```
- Data: `GET /api/campaigns/{id}` + `GET /api/campaigns/{id}/candidates`.
- Polls `GET /api/campaigns/{id}/candidates` every 3 s while any candidate is in `calling` state (AD-5).
- "[+ Add candidates ▼]" opens a dropdown: *Single candidate* (inline form) or *Upload CSV* (file picker).
- "[▶ Start all pending]" triggers `POST /api/candidates/{id}/call` for each pending candidate, serialized.
- Hard-DQ candidates are visually deprioritized (grey row); the "✗ yes" flag makes them one-click filterable.

**Screen 4: Candidate detail**
```
┌──────────────────────────────────────────────────────────────────────┐
│  ← Senior Backend Eng — Payments                                     │
│  Priya Sharma  •  +91 98765 43210                                    │
│  ──────────────────────────────────────────────────────────────────── │
│                                                                      │
│  Fit score: 82 / 100    No hard disqualifiers    ✓                   │
│  ──────────────────────────────────────────────────────────────────── │
│                                                                      │
│  ◀︎  Go 4 yrs (primary)          ✓ Pass                              │
│  ◀︎  Kafka 1 yr (supporting)     ✗ Fail — 1 yr vs 2 yr minimum      │
│  ◀︎  Comp ₹38L expected          ✓ Inside band                       │
│  ◀︎  Notice 60 days              ✓ At ceiling                        │
│  ◀︎  Bangalore, hybrid OK        ✓ Match                             │
│  ◀︎  India citizen               ✓ Match                             │
│  ◀︎  Interest level: 4/5         ✓ Strong                            │
│                                                                      │
│  ── Extracted info ─────────────────────────────────────────────────  │
│    Current role: Senior backend eng, Flipkart, payments team         │
│    Current comp: ₹32L fixed + ₹4L variable                           │
│    Expected:     ₹45L fixed, negotiable                              │
│    Custom Q&A:                                                       │
│      On-call rotation OK?  → "Yes, did 1-week rotations at Flipkart"│
│      IC or management?     → "IC for now, lead-IC in 2-3 years"    │
│                                                                      │
│  ── Transcript ─────────────────────────────────────────── [▶ Play]  │
│    ┌──────────────────────────────────────────────────────────────┐ │
│    │ Alex:  Hi Priya, this is Alex calling from Acme about...    │ │
│    │ Priya: Hi, yes this is a good time...                        │ │
│    │ Alex:  Before we start, this call is handled by an AI...    │ │
│    │ ... (scrollable)                                             │ │
│    └──────────────────────────────────────────────────────────────┘ │
│                                                                      │
│  Recruiter note: [_____________________________________________]    │
│                                                                      │
│               [Reject]              [Advance to tech round →]       │
└──────────────────────────────────────────────────────────────────────┘
```
- Data: `GET /api/candidates/{id}`.
- Per-requirement breakdown rendered from `score_breakdown` JSONB.
- Transcript is scrollable; recording plays inline via `<audio>` element with `recording_url`.
- "Advance" / "Reject" → `PATCH /api/candidates/{id}/decision`. Both require the note field to be non-empty on "Reject" (forces a reason); optional on "Advance".
- After decision, the action buttons are replaced by a "Decision recorded: advanced • 10s ago • [Undo]" banner. Undo within 30 s.

### 9.4 Empty States, Errors, and Loading

- **Empty list states** — friendly one-liner + next action ("No candidates yet. [+ Add candidates]").
- **Network error** — toast with retry; underlying request uses exponential backoff internally before surfacing.
- **Loading** — skeleton rows (not spinners) on tables; spinners on single-action buttons.
- **Call in-flight** — candidate row shows `calling` state with a subtle animation dot; clicking "View" on a calling candidate shows "This screen is in progress — refresh in a moment."
- **Call failure** — candidate row shows `failed` state in red; click to see reason; "[Retry]" button (deferred to v1 per §3.2 N14, so it's disabled with a tooltip in MVP).

### 9.5 Out of Scope for UX (MVP)

| Deferred | Why deferred for MVP | v1 trigger |
|---|---|---|
| Real-time "listen to the call" live | Post-call review is enough for demo | §3.3 N39 — websocket live-call view |
| Bulk advance/reject | Single-decision UI suffices for demo | When recruiters complain about click fatigue |
| Filters beyond state | One filter + sort is enough at MVP scale | When campaigns grow past ~100 candidates |
| Search across campaigns / candidates | Linear scroll works at MVP scale | When a recruiter asks "where's that candidate from last week?" |
| Dark mode | Cosmetic, zero product value for the demo | If and when a customer asks |
| Mobile responsive | Desktop-only in MVP; recruiter workflow is desktop-primary | When recruiters start reviewing on phones |
| Settings page | Nothing to configure in MVP | When per-user preferences or integrations ship |
| Hiring-manager view | Single-role UI (recruiter) in MVP | §2.3 S9 — hiring-manager read-only view |
| Edit-campaign flow | Create-once is enough for demo | When recruiters iterate on live campaigns |
| Inline PII redaction toggle | Masked in list, full in detail — good enough for MVP | When screen-share compliance (DPDP) pushes it up |

## 10. Open Questions, Risks, and Empirical Lessons

This section captures things that were ambiguous or wrong in the design and got resolved during the build. Useful as a "battle-tested" appendix for the reviewer and as input for future iterations.

### 11.1 Bolna API — what we verified empirically (2026-04-25/26)

| Topic | Initial assumption | Empirical truth |
|---|---|---|
| Variable substitution syntax | `{{var}}` (Mustache) | **`{var}`** — single curly braces. Bolna treats `{{var}}` as escaped literal `{var}`. |
| Webhook signing | Assumed Bolna signs (HMAC) | **Bolna does not sign webhooks** at this time. Our handler verifies HMAC only when a signature header is present; otherwise logs `unsigned_accepted` and proceeds. |
| Post-call extraction shape | Expected raw §6.5 JSON | **Bolna's "Free Text" extraction wraps the LLM output** in their own envelope: `{subjective: <prose>, objective: null, confidence: 1, reasoning_subjective: ..., ...}`. **"Pre-defined"** rules emit categoricals only. Neither emits arbitrary JSON. |
| Webhook lifecycle states | Assumed completed/failed/no_answer | **Bolna emits a status sequence per call**: `ringing → in-progress → call-disconnected → completed`. Only `completed` / `failed` are terminal; everything else MUST be ignored to avoid premature termination (we hit this exact bug — `_derive_call_state` initially defaulted unknown statuses to `completed`). |
| Trial restrictions | Twilio verification sufficient | **Two layers stack**: Bolna's trial restricts to verified numbers ON ITS OWN, independently of which carrier provider you BYO. Even with a Twilio-verified number, Bolna's `/call` endpoint returns 400 "trial accounts can only call verified numbers" until the recipient is also verified within Bolna's account. |

### 11.2 Adopted extraction path (replaces §4.5 "conditional fallback")

Server-side OpenAI re-extraction is now the **production path**, not a fallback:

1. Bolna's "Free Text" extraction emits a prose summary under `extracted_data.<rule_name>.subjective`.
2. Our webhook handler (or `process_bolna_call` script) walks the wrapper via `find_bolna_subjective()` to extract the prose; falls back to the raw transcript if not found.
3. The prose goes to **gpt-4o-mini** with `response_format={"type":"json_object"}` against our §6.5 schema.
4. OpenAI returns clean JSON; the scoring engine consumes it.

Cost: ~$0.0005/call. Implementation in `app/services/openai_extraction.py`. Documented as ADR-3b in §4.4.

### 11.3 Two demo paths

| Path | When to use | Trigger | Code path shared |
|---|---|---|---|
| **A — Offline replay** via `scripts/process_bolna_call.py` | Webhook plumbing not reachable (corporate firewall, ngrok blocked, tunnel down) | User runs CLI with `<candidate_id>` + Bolna `<execution_id>` | extraction → scoring → persist |
| **B — Live webhook** (production-like) | Public URL reachable (deployed or tunneled) | User clicks "Start screens"; Bolna's webhook hits backend on call completion | extraction → scoring → persist |

Both paths share 100% of the post-Bolna code (`openai_extraction.py`, `scoring.py`). Only the pipeline trigger differs.

### 11.4 Tunneling alternatives (when ngrok is blocked)

Bolna webhooks need a public URL. Order of preference: **production deploy** (no tunnel needed) > **Cloudflare quick tunnel** (`cloudflared tunnel --url http://localhost:8000`, free, no signup) > **localhost.run** (SSH-based) > **phone hotspot** (bypasses corporate-network blocks).

### 11.5 Deployment topology

Frontend on **Vercel**, backend on **Hugging Face Spaces** (Docker SDK, CPU basic). Both genuinely free, no card on file. SQLite on the container's local disk (ephemeral; swap `DATABASE_URL` to Supabase Postgres for a persistent v1).

| Component | Platform | Setup time |
|---|---|---|
| Frontend SPA | Vercel | ~10 min |
| Backend FastAPI | HF Spaces (Docker) | ~25 min |
| Webhook URL | `https://<user>-<space-name>.hf.space/api/webhooks/bolna` | set in Bolna Analytics tab post-deploy |

**Why HF over alternatives.** Fly.io moved to pay-as-you-go in late 2024 (small fee for an always-on VM). Vercel serverless backend would force a 1.5–2.5h FastAPI restructure into per-route functions + a Postgres swap (their FS is ephemeral) — not worth the time for this build. HF Spaces runs the existing Dockerfile unchanged.

**Files added for deployment:** `backend/Dockerfile`, `backend/README.md` (HF frontmatter), `backend/fly.toml` (Fly alternative, not active), `backend/.dockerignore`, `frontend/vercel.json`.

### 11.6 Risks not yet mitigated

| Risk | Impact | Mitigation status |
|---|---|---|
| Cloudflare quick-tunnel URL changes per restart | Bolna webhook hits dead URL → calls stuck in `calling` | Not in MVP — operator must update Bolna webhook field manually each tunnel restart. Production deploy on Fly.io eliminates this. |
| OpenAI extraction can fail (rate limit, API down, malformed transcript) | Candidate goes to `failed` state with no score | Logged as `webhook.bolna.openai_fallback_failed`; retry would need a v1 retry queue (§3.2 N14). |
| No automatic retry on Bolna call failure | Failed call must be manually re-triggered | Documented out-of-scope in §3.4. |
| Bolna trial verified-numbers gate | Demo can only call recipient numbers verified in Bolna's account | Operator workaround — verify the demo phone number in Bolna's UI before recording. |
| Cloudflare quick tunnels have "no uptime guarantee" | Demo could fail if Cloudflare deprioritizes quick tunnels mid-session | Don't restart cloudflared during the demo window; use Fly.io deploy as primary, tunnel as fallback. |

### 11.7 Open questions for v1

- Will Bolna ever expose a "raw JSON output" extraction mode? If so, the OpenAI fallback becomes optional again.
- What's the actual recruiter-override rate (N16, the north-star quality signal) in production? Cannot know without real recruiters using the system.
- Do Bolna's extraction wrappers differ between voice calls and chat tests? We saw `subjective`-shaped output for both, but only confirmed on a small sample.
- How does Indian-accent recognition perform on extended calls? Demo was English-only; multi-language scenarios untested (§3.3 N42, §6.8).
