---
title: prescreen-ai backend
emoji: 📞
colorFrom: indigo
colorTo: blue
sdk: docker
app_port: 8000
pinned: false
license: mit
---

# prescreen-ai backend

FastAPI + SQLModel backend for the prescreen-ai recruiter screening product.

This Space hosts the API + webhook receiver. The frontend lives separately on Vercel, and the voice agent lives on Bolna. See the project's top-level README and `design_doc.md` for full architecture.

## Endpoints

- `GET /api/health` — liveness check
- `POST /api/campaigns` / `GET /api/campaigns/{id}` — campaign CRUD
- `POST /api/campaigns/{id}/candidates` — add candidate (single)
- `POST /api/campaigns/{id}/candidates/csv` — bulk upload
- `GET /api/candidates/{id}` — candidate detail (joined with campaign + call + extraction)
- `POST /api/candidates/{id}/call` — trigger an outbound Bolna call
- `PATCH /api/candidates/{id}/decision` — record advance/reject
- `POST /api/webhooks/bolna` — Bolna webhook receiver (HMAC-verified when signed)

OpenAPI docs: `/docs`.

## Required Space secrets

Set these in **Settings → Repository secrets** on the Space:

- `OPENAI_API_KEY` — for the post-call extraction fallback (gpt-4o-mini)
- `BOLNA_API_KEY` — for outbound call dispatch
- `BOLNA_AGENT_ID` — UUID of your Bolna agent
- `CORS_ORIGINS` — comma-separated frontend origins (e.g. `https://prescreen-ai.vercel.app`)

Optional:
- `BOLNA_WEBHOOK_SECRET` — leave blank; Bolna does not currently sign webhooks

## Known limitation: ephemeral storage

Hugging Face Spaces' free tier has **ephemeral disk** — SQLite data is wiped on rebuild/restart. For demo purposes this is acceptable (data is cheap to recreate via the dashboard). For production, swap `DATABASE_URL` to a Supabase Postgres connection string.
