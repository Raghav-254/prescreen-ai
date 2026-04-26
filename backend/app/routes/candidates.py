import csv
import io
from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import ValidationError
from sqlmodel import Session, select

from app.database import get_session
from app.logging import get_logger, mask_phone
from app.models import Call, Campaign, Candidate, CandidateState, Extraction
from app.schemas import (
    CandidateCreate,
    CandidateDetail,
    CandidateListItem,
    DecisionUpdate,
)

router = APIRouter(tags=["candidates"])
log = get_logger("candidates")


def _to_list_item(c: Candidate) -> CandidateListItem:
    return CandidateListItem(
        id=c.id,
        name=c.name,
        phone_masked=mask_phone(c.phone),
        state=c.state,
        fit_score=c.fit_score,
        hard_dq_flag=c.hard_dq_flag,
        updated_at=c.updated_at,
    )


def _get_campaign_or_404(campaign_id: UUID, session: Session) -> Campaign:
    campaign = session.get(Campaign, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="campaign not found")
    return campaign


@router.post(
    "/campaigns/{campaign_id}/candidates",
    status_code=status.HTTP_201_CREATED,
)
async def add_candidate(
    campaign_id: UUID,
    payload: CandidateCreate,
    session: Session = Depends(get_session),
):
    _get_campaign_or_404(campaign_id, session)
    candidate = Candidate(
        campaign_id=campaign_id,
        name=payload.name,
        phone=payload.phone,
        resume_link=payload.resume_link,
    )
    session.add(candidate)
    session.commit()
    session.refresh(candidate)
    log.info(
        "candidate.added",
        campaign_id=str(campaign_id),
        candidate_id=str(candidate.id),
        phone=mask_phone(payload.phone),
        source="single",
    )
    return {"id": str(candidate.id), "state": candidate.state}


@router.post(
    "/campaigns/{campaign_id}/candidates/csv",
    status_code=status.HTTP_201_CREATED,
)
async def add_candidates_csv(
    campaign_id: UUID,
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
):
    _get_campaign_or_404(campaign_id, session)
    text = (await file.read()).decode("utf-8")
    reader = csv.DictReader(io.StringIO(text))
    accepted: list[dict] = []
    rejected: list[dict] = []
    for idx, row in enumerate(reader, start=1):
        try:
            payload = CandidateCreate(
                name=(row.get("name") or "").strip(),
                phone=(row.get("phone") or "").strip(),
                resume_link=(row.get("resume_link") or None),
            )
        except ValidationError as exc:
            rejected.append({"row": idx, "error": exc.errors()[0]["msg"], "value": row})
            continue

        candidate = Candidate(
            campaign_id=campaign_id,
            name=payload.name,
            phone=payload.phone,
            resume_link=payload.resume_link,
        )
        session.add(candidate)
        session.commit()
        session.refresh(candidate)
        accepted.append({"row": idx, "id": str(candidate.id)})
        log.info(
            "candidate.added",
            campaign_id=str(campaign_id),
            candidate_id=str(candidate.id),
            phone=mask_phone(payload.phone),
            source="csv",
        )

    return {"accepted": accepted, "rejected": rejected}


@router.get(
    "/campaigns/{campaign_id}/candidates",
    response_model=list[CandidateListItem],
)
def list_candidates(
    campaign_id: UUID,
    state: Optional[CandidateState] = None,
    session: Session = Depends(get_session),
) -> list[CandidateListItem]:
    stmt = select(Candidate).where(Candidate.campaign_id == campaign_id)
    if state:
        stmt = stmt.where(Candidate.state == state)
    stmt = stmt.order_by(Candidate.fit_score.desc().nullslast(), Candidate.updated_at.desc())
    candidates = session.exec(stmt).all()
    return [_to_list_item(c) for c in candidates]


@router.get("/candidates/{candidate_id}", response_model=CandidateDetail)
def get_candidate(candidate_id: UUID, session: Session = Depends(get_session)) -> CandidateDetail:
    candidate = session.get(Candidate, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="candidate not found")

    campaign = session.get(Campaign, candidate.campaign_id)
    call = session.exec(
        select(Call).where(Call.candidate_id == candidate_id).order_by(Call.created_at.desc())
    ).first()
    extraction = None
    if call:
        extraction = session.exec(
            select(Extraction).where(Extraction.call_id == call.id).order_by(Extraction.extracted_at.desc())
        ).first()

    return CandidateDetail(
        id=candidate.id,
        campaign_id=candidate.campaign_id,
        name=candidate.name,
        phone=candidate.phone,
        resume_link=candidate.resume_link,
        state=candidate.state,
        fit_score=candidate.fit_score,
        hard_dq_flag=candidate.hard_dq_flag,
        score_breakdown=candidate.score_breakdown,
        recruiter_decision=candidate.recruiter_decision,
        recruiter_note=candidate.recruiter_note,
        decision_at=candidate.decision_at,
        created_at=candidate.created_at,
        updated_at=candidate.updated_at,
        campaign={
            "id": str(campaign.id),
            "role_title": campaign.role_title,
        } if campaign else None,
        call={
            "state": call.state,
            "started_at": call.started_at.isoformat() if call.started_at else None,
            "ended_at": call.ended_at.isoformat() if call.ended_at else None,
            "transcript_text": call.transcript_text,
            "transcript_url": call.transcript_url,
            "recording_url": call.recording_url,
        } if call else None,
        extraction={
            "current_comp": extraction.current_comp,
            "expected_comp": extraction.expected_comp,
            "notice_period_days": extraction.notice_period_days,
            "location_preference": extraction.location_preference,
            "work_auth": extraction.work_auth,
            "stack_experience": extraction.stack_experience,
            "interest_level": extraction.interest_level,
            "custom_answers": extraction.custom_answers,
        } if extraction else None,
    )


@router.patch("/candidates/{candidate_id}/decision", response_model=CandidateDetail)
def record_decision(
    candidate_id: UUID,
    payload: DecisionUpdate,
    session: Session = Depends(get_session),
) -> CandidateDetail:
    candidate = session.get(Candidate, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="candidate not found")

    if payload.decision == "reject" and not (payload.note or "").strip():
        raise HTTPException(status_code=400, detail="rejection requires a note")

    candidate.recruiter_decision = payload.decision
    candidate.recruiter_note = payload.note
    candidate.decision_at = datetime.utcnow()
    candidate.state = (
        CandidateState.advanced if payload.decision == "advance" else CandidateState.rejected
    )
    candidate.updated_at = datetime.utcnow()
    session.add(candidate)
    session.commit()
    session.refresh(candidate)

    log.info(
        "candidate.decision",
        candidate_id=str(candidate.id),
        decision=payload.decision,
    )
    return get_candidate(candidate_id, session)
