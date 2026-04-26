"""Bolna webhook receiver.

Aligned to Bolna's documented webhook shape (see `docs/bolna_webhook_shape.md` notes):
  - Top-level `id`         — the execution id (our `bolna_call_id`)
  - Top-level `status`     — "completed" | "failed" | "in-progress" | "queued"
  - Top-level `transcript` — plain-text conversation
  - Top-level `extracted_data`  — structured data defined by the agent's extraction prompt
  - Top-level `answered_by_voice_mail` (bool) — no-answer signal
  - Nested `telephony_data.recording_url`

Design references:
  §3.1 N2  — idempotency via execution id
  §3.1 N3  — HMAC signature verification (optional — Bolna does not document a signing scheme,
             so we verify only when a signature header is present; otherwise log + accept)
  §4.3     — end-to-end call flow (webhook handler steps)
  §6.5     — extraction JSON shape (we configure this via the agent's extraction prompt)
  §8.4     — webhook contract
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlmodel import Session, select

from app.config import settings
from app.database import get_session
from app.logging import get_logger
from app.models import Call, CallState, Campaign, Candidate, CandidateState, Extraction
from app.services.openai_extraction import (
    ExtractionFailure,
    extract_screening_data,
    find_bolna_subjective,
)
from app.services.scoring import score_candidate
from app.utils.hmac_verify import verify_signature

router = APIRouter(prefix="/webhooks", tags=["webhooks"])
log = get_logger("webhooks")


def _coerce_call_id(payload: dict[str, Any]) -> str | None:
    # Bolna sends `id` (the execution id) as the top-level call identifier.
    # Fallbacks cover older/variant payload shapes.
    return (
        payload.get("id")
        or payload.get("execution_id")
        or payload.get("bolna_call_id")
        or payload.get("call_id")
        or (payload.get("data") or {}).get("id")
    )


_JSON_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL)


def _try_parse_json_string(s: Any) -> dict | None:
    """Best-effort parse of an LLM-emitted JSON string. Strips markdown fences."""
    if not isinstance(s, str):
        return None
    text = s.strip()
    fenced = _JSON_FENCE_RE.match(text)
    if fenced:
        text = fenced.group(1).strip()
    if not text.startswith("{"):
        return None
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def _looks_like_extraction(d: dict) -> bool:
    return any(k in d for k in ("current_comp", "expected_comp", "stack_experience"))


def _coerce_extraction(payload: dict[str, Any]) -> dict[str, Any]:
    """Pull the extraction object out of the payload.

    Handles three shapes:
      1. Path B (per-field flat): `extracted_data` is a dict whose keys directly
         match the expected schema (current_comp, expected_comp, ...).
      2. Path A (single-rule JSON string): `extracted_data` has a single key like
         `screening_data` whose value is a JSON string emitted by the LLM. Strips
         markdown fences if present.
      3. Edge case: extraction is at the top level of the payload itself.
    """
    containers: list[dict] = []
    for key in ("extracted_data", "extraction", "structured_output"):
        if isinstance(payload.get(key), dict):
            containers.append(payload[key])
    data = payload.get("data")
    if isinstance(data, dict):
        for key in ("extracted_data", "extraction", "structured_output"):
            if isinstance(data.get(key), dict):
                containers.append(data[key])

    for cand in containers:
        # Path B: nested object with expected keys
        if _looks_like_extraction(cand):
            return cand
        # Path A: any value that parses as a JSON object with expected keys
        for v in cand.values():
            parsed = _try_parse_json_string(v)
            if parsed and _looks_like_extraction(parsed):
                return parsed

    # Fallback: extraction at the top level
    if _looks_like_extraction(payload):
        return payload
    return {}


def _coerce_recording_url(payload: dict[str, Any]) -> str | None:
    telephony = payload.get("telephony_data") or {}
    return (
        telephony.get("recording_url")
        or payload.get("recording_url")
        or payload.get("recording")
    )


def _coerce_transcript(payload: dict[str, Any]) -> str | None:
    return payload.get("transcript") or payload.get("transcript_text")


def _derive_call_state(payload: dict[str, Any]) -> CallState:
    """Map Bolna's terminal-state signals to our CallState enum.

    Bolna emits MANY status values during a single call lifecycle:
      ringing → in-progress → call-disconnected → completed
    Only `completed`, `failed`, and `no-answer`/voice-mail are terminal.
    Anything else (including unknown statuses) MUST be treated as non-terminal
    so we don't prematurely mark the call as done and drop the real terminal
    webhook as `already_terminal`.
    """
    if payload.get("answered_by_voice_mail") is True:
        return CallState.no_answer
    status_value = (payload.get("status") or "").lower()

    if status_value == "completed":
        return CallState.completed
    if status_value == "failed":
        return CallState.failed
    if status_value in {"no-answer", "no_answer"}:
        return CallState.no_answer

    # Everything else — ringing, in-progress, call-disconnected, queued,
    # scheduled, or unrecognized — is non-terminal. Wait for the terminal
    # webhook before mutating call state.
    return CallState.initiated


@router.post("/bolna", status_code=status.HTTP_200_OK)
async def bolna_webhook(
    request: Request,
    x_bolna_signature: str | None = Header(default=None, alias="X-Bolna-Signature"),
    session: Session = Depends(get_session),
) -> dict:
    raw_body = await request.body()

    # HMAC verification is optional — Bolna does not currently document a signing scheme.
    # If a signature header is present, we verify it (supports self-hosted / future signed variants);
    # if absent, we log a warning and accept. See design_doc §3.1 N3.
    if x_bolna_signature is not None:
        if not verify_signature(raw_body, x_bolna_signature, settings.bolna_webhook_secret):
            log.warning("webhook.bolna.signature_invalid")
            raise HTTPException(status_code=401, detail="invalid signature")
    else:
        log.warning("webhook.bolna.unsigned_accepted")

    try:
        payload = await request.json()
    except Exception:  # pragma: no cover — malformed JSON
        raise HTTPException(status_code=400, detail="invalid JSON body")

    bolna_call_id = _coerce_call_id(payload)
    if not bolna_call_id:
        log.warning("webhook.bolna.missing_execution_id", payload_keys=list(payload.keys()))
        raise HTTPException(status_code=400, detail="missing execution id in payload")

    log.info(
        "webhook.bolna.received",
        bolna_call_id=bolna_call_id,
        bolna_status=payload.get("status"),
        voicemail=payload.get("answered_by_voice_mail"),
    )

    call = session.exec(select(Call).where(Call.bolna_call_id == bolna_call_id)).first()
    if not call:
        log.warning("webhook.bolna.unknown_execution_id", bolna_call_id=bolna_call_id)
        raise HTTPException(status_code=404, detail="call not found")

    # Derive target state; if Bolna is reporting a non-terminal state (queued/in-progress),
    # don't flip our row to terminal.
    target_state = _derive_call_state(payload)
    if target_state == CallState.initiated:
        log.info(
            "webhook.bolna.non_terminal_ignored",
            bolna_call_id=bolna_call_id,
            status=payload.get("status"),
        )
        return {"status": "noop", "reason": "non_terminal"}

    # Idempotency dedupe — if already terminal, no-op.
    if call.state in (CallState.completed, CallState.failed, CallState.no_answer):
        log.info("webhook.bolna.already_terminal", bolna_call_id=bolna_call_id, state=call.state)
        return {"status": "noop", "reason": "already_terminal"}

    # Update call row
    now = datetime.utcnow()
    call.ended_at = now
    call.transcript_text = _coerce_transcript(payload)
    call.transcript_url = payload.get("transcript_url")
    call.recording_url = _coerce_recording_url(payload)
    call.state = target_state

    call.updated_at = now
    session.add(call)

    # Parse + persist extraction (best-effort — don't block on parse failures)
    candidate = session.get(Candidate, call.candidate_id)
    if not candidate:
        session.commit()
        log.error("webhook.bolna.candidate_missing", call_id=str(call.id))
        return {"status": "ok", "warning": "candidate row missing"}

    extraction_data = _coerce_extraction(payload)

    # If Bolna's wrapped output didn't yield our schema, fall back to OpenAI on
    # either the `subjective` prose summary or the full transcript. This is the
    # MVP extraction path — Bolna's Free Text rules emit prose, not our JSON.
    if call.state == CallState.completed and not extraction_data:
        source_text = (
            find_bolna_subjective(payload.get("extracted_data"))
            or call.transcript_text
            or payload.get("transcript")
        )
        if source_text:
            try:
                extraction_data = extract_screening_data(source_text)
                log.info(
                    "webhook.bolna.openai_fallback_success",
                    bolna_call_id=bolna_call_id,
                    source="subjective" if find_bolna_subjective(payload.get("extracted_data")) else "transcript",
                )
            except ExtractionFailure as exc:
                log.error(
                    "webhook.bolna.openai_fallback_failed",
                    bolna_call_id=bolna_call_id,
                    error=str(exc),
                )

    if call.state == CallState.completed and extraction_data:
        try:
            extraction = Extraction(
                call_id=call.id,
                current_comp=extraction_data.get("current_comp"),
                expected_comp=extraction_data.get("expected_comp"),
                notice_period_days=extraction_data.get("notice_period_days"),
                location_preference=extraction_data.get("location_preference"),
                work_auth=extraction_data.get("work_auth"),
                stack_experience=extraction_data.get("stack_experience"),
                interest_level=extraction_data.get("interest_level"),
                custom_answers=extraction_data.get("custom_answers"),
                raw_json=extraction_data,
            )
            session.add(extraction)

            # Score against live campaign requirements
            campaign = session.get(Campaign, candidate.campaign_id)
            if campaign:
                requirements = {
                    "stack_requirements": campaign.stack_requirements,
                    "comp_band": campaign.comp_band,
                    "max_notice_days": campaign.max_notice_days,
                    "location_requirement": campaign.location_requirement,
                    "work_auth_requirement": campaign.work_auth_requirement,
                }
                result = score_candidate(extraction_data, requirements)
                candidate.fit_score = result["overall_score"]
                candidate.hard_dq_flag = result["hard_dq"]
                candidate.score_breakdown = result["breakdown"]

            candidate.state = CandidateState.screen_complete
        except Exception as exc:  # pragma: no cover — defensive
            log.error("webhook.bolna.extraction_failure", error=str(exc))
            candidate.state = CandidateState.failed
    else:
        # call failed or no_answer
        candidate.state = CandidateState.failed

    candidate.updated_at = now
    session.add(candidate)
    session.commit()

    log.info(
        "webhook.bolna.processed",
        bolna_call_id=bolna_call_id,
        call_state=call.state,
        candidate_state=candidate.state,
        fit_score=candidate.fit_score,
        hard_dq=candidate.hard_dq_flag,
    )
    return {"status": "ok"}
