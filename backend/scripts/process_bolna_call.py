"""Process a Bolna call execution into our scoring pipeline — for chat-test demos.

Bolna's chat / browser tester doesn't always fire webhooks the same way real
PSTN calls do. This script lets you take a finished chat test and pull the
result into our system manually.

Two input modes:
  1. Fetch live from Bolna's API (uses BOLNA_API_KEY from .env):
       python -m scripts.process_bolna_call <candidate_id> --execution-id <id>

  2. Read from a saved JSON file (the call detail blob you copied from Bolna UI):
       python -m scripts.process_bolna_call <candidate_id> --json-file ./call.json

Both modes do the same thing: extract → score → persist → done.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path
from uuid import UUID

import httpx
from sqlmodel import Session, select

from app.config import settings
from app.database import engine, init_db
from app.logging import configure_logging, get_logger
from app.models import Call, CallState, Campaign, Candidate, CandidateState, Extraction
from app.services.openai_extraction import (
    ExtractionFailure,
    extract_screening_data,
    find_bolna_subjective,
)
from app.services.scoring import score_candidate

configure_logging()
log = get_logger("process_bolna_call")


async def fetch_from_bolna(execution_id: str) -> dict:
    if not settings.bolna_api_key:
        raise SystemExit("BOLNA_API_KEY not configured in .env")
    url = f"{settings.bolna_api_base.rstrip('/')}/executions/{execution_id}"
    print(f"GET {url}")
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(url, headers={"Authorization": f"Bearer {settings.bolna_api_key}"})
    if r.status_code != 200:
        raise SystemExit(f"Bolna API returned {r.status_code}: {r.text[:300]}")
    return r.json()


def load_from_file(path: Path) -> dict:
    if not path.exists():
        raise SystemExit(f"file not found: {path}")
    return json.loads(path.read_text())


def process(candidate_id: UUID, bolna_data: dict) -> None:
    init_db()

    execution_id = (
        bolna_data.get("id")
        or bolna_data.get("execution_id")
        or bolna_data.get("bolna_call_id")
    )
    if not execution_id:
        raise SystemExit("could not find execution id in Bolna data (looked for 'id', 'execution_id')")

    with Session(engine) as s:
        candidate = s.get(Candidate, candidate_id)
        if not candidate:
            raise SystemExit(f"candidate {candidate_id} not found in DB")
        campaign = s.get(Campaign, candidate.campaign_id)
        if not campaign:
            raise SystemExit(f"campaign {candidate.campaign_id} not found")

        # Upsert Call row keyed by bolna execution id
        call = s.exec(select(Call).where(Call.bolna_call_id == execution_id)).first()
        if not call:
            call = Call(
                candidate_id=candidate_id,
                bolna_call_id=str(execution_id),
                state=CallState.initiated,
                started_at=datetime.utcnow(),
            )
            s.add(call)

        call.state = CallState.completed
        call.transcript_text = bolna_data.get("transcript")
        telephony = bolna_data.get("telephony_data") or {}
        call.recording_url = telephony.get("recording_url") if isinstance(telephony, dict) else None
        call.ended_at = datetime.utcnow()
        s.add(call)
        s.commit()
        s.refresh(call)
        print(f"call row: {call.id} (bolna={execution_id})")

    # Extract via OpenAI on Bolna's prose summary, falling back to transcript
    source = (
        find_bolna_subjective(bolna_data.get("extracted_data"))
        or bolna_data.get("transcript")
    )
    if not source:
        raise SystemExit("no transcript or subjective summary in Bolna data — nothing to extract")
    print(f"running OpenAI extraction on {len(source)} chars of source...")
    try:
        extraction_data = extract_screening_data(source)
    except ExtractionFailure as exc:
        raise SystemExit(f"OpenAI extraction failed: {exc}") from exc

    print(f"extracted: {json.dumps(extraction_data, indent=2)}")

    with Session(engine) as s:
        candidate = s.get(Candidate, candidate_id)
        campaign = s.get(Campaign, candidate.campaign_id)
        call = s.exec(select(Call).where(Call.bolna_call_id == str(execution_id))).first()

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
        s.add(extraction)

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
        candidate.updated_at = datetime.utcnow()
        s.add(candidate)
        s.commit()

        # Capture display values inside the session, before it closes.
        candidate_name = candidate.name

    print()
    print("=" * 60)
    print(f"DONE — {candidate_name} scored {result['overall_score']}/100")
    print(f"Hard DQ: {result['hard_dq']}")
    print(f"Refresh dashboard: http://localhost:5173/candidates/{candidate_id}")
    print("=" * 60)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("candidate_id", type=UUID, help="UUID of the candidate (copy from dashboard URL)")
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--execution-id", help="Bolna execution_id; fetches via Bolna API")
    src.add_argument("--json-file", type=Path, help="Path to a JSON file with the Bolna call detail blob")
    args = parser.parse_args()

    if args.execution_id:
        bolna_data = asyncio.run(fetch_from_bolna(args.execution_id))
    else:
        bolna_data = load_from_file(args.json_file)

    process(args.candidate_id, bolna_data)


if __name__ == "__main__":
    main()
